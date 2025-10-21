import argparse
import concurrent.futures
import http.client
import time
from collections import Counter


def do_request(host, port, path, timeout, use_range):
    try:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        headers = {"Range": "bytes=0-0"} if use_range else {}
        conn.request("GET", path, headers=headers)
        resp = conn.getresponse()
        resp.read(1024)
        status = resp.status
        conn.close()
        return status
    except Exception:
        return -1


def run_spam(host, port, path, n, c, timeout, use_range):
    start = time.perf_counter()
    statuses = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=c) as pool:
        futures = [pool.submit(do_request, host, port, path, timeout, use_range) for _ in range(n)]
        for f in concurrent.futures.as_completed(futures):
            statuses.append(f.result())
    duration = time.perf_counter() - start
    return statuses, duration


def run_paced(host, port, path, n, rps, timeout, use_range):
    start = time.perf_counter()
    statuses = []
    delay = 1.0 / rps
    for i in range(n):
        t0 = time.perf_counter()
        statuses.append(do_request(host, port, path, timeout, use_range))
        elapsed = time.perf_counter() - t0
        if elapsed < delay:
            time.sleep(delay - elapsed)
    duration = time.perf_counter() - start
    return statuses, duration


def summarize(mode, host, port, path, statuses, duration):
    ok = sum(1 for s in statuses if 200 <= s < 300)
    fail = len(statuses) - ok
    counter = Counter(statuses)
    success_rps = ok / duration if duration > 0 else 0.0

    print(f"\nMode: {mode}")
    print(f"Target: http://{host}:{port}{path}")
    print(f"Requests: {len(statuses)} (ok={ok}, fail={fail})")
    print(f"Status counts: {dict(sorted(counter.items()))}")
    print(f"Duration: {duration:.2f}s")
    print(f"Successful throughput: {success_rps:.2f} req/s")
    print(f"SUMMARY mode='{mode}' url='http://{host}:{port}{path}' "
          f"n={len(statuses)} ok={ok} fail={fail} statuses={dict(sorted(counter.items()))} "
          f"duration_s={duration:.2f} success_rps={success_rps:.2f}")


def main():
    p = argparse.ArgumentParser(description="Concurrent benchmark tool for lab servers.")
    p.add_argument("host", help="Server host, e.g. 127.0.0.1")
    p.add_argument("port", type=int, help="Server port")
    p.add_argument("path", help="Path to request, e.g. / or /big100.pdf")
    p.add_argument("-n", "--requests", type=int, default=10, help="Total requests (default: 10)")
    p.add_argument("-c", "--concurrency", type=int, default=10, help="Concurrent threads (default: 10)")
    p.add_argument("--rps", type=float, default=0.0, help="Limit to requests per second (paced mode)")
    p.add_argument("--timeout", type=float, default=5.0, help="Per-request timeout (default: 5)")
    p.add_argument("--no-range", action="store_true", help="Disable Range header, download full body")
    args = p.parse_args()

    use_range = not args.no_range

    if args.rps > 0:
        mode = f"paced @ {args.rps:.2f} r/s"
        statuses, duration = run_paced(args.host, args.port, args.path, args.requests, args.rps, args.timeout, use_range)
    else:
        mode = f"spam with -c {args.concurrency}"
        statuses, duration = run_spam(args.host, args.port, args.path, args.requests, args.concurrency, args.timeout, use_range)

    summarize(mode, args.host, args.port, args.path, statuses, duration)


if __name__ == "__main__":
    main()
