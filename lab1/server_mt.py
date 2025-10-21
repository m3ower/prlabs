import os, sys, socket, mimetypes, time
from urllib.parse import unquote, quote
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from collections import defaultdict, deque

HOST = '0.0.0.0'
PORT = 8000
MAX_CONN_QUEUE = 128
POOL_SIZE = int(os.getenv("POOL_SIZE", "16"))
SIMULATE_WORK_S = float(os.getenv("SIMULATE_WORK_S", "0"))
NAIVE_COUNTER = os.getenv("NAIVE_COUNTER", "0") == "1"
RATE_LIMIT_RPS = float(os.getenv("RATE_LIMIT_RPS", "5"))
RL_WINDOW_S = 1.0

class RateLimiter:
    def __init__(self, rps, window_s=1.0):
        self.max_reqs = rps
        self.window = window_s
        self._buckets = defaultdict(deque)
        self._lock = Lock()

    def allow(self, ip) -> bool:
        now = time.time()
        with self._lock:
            dq = self._buckets[ip]
            # drop old
            while dq and dq[0] <= now - self.window:
                dq.popleft()
            if len(dq) < self.max_reqs:
                dq.append(now)
                return True
            return False

class HTTPServerMT:
    def __init__(self, directory, host=HOST, port=PORT):
        self.directory = os.path.abspath(directory)
        self.host = host
        self.port = port
        self.server_socket = None
        self.pool = ThreadPoolExecutor(max_workers=POOL_SIZE)
        self._hits = defaultdict(int)
        self._hits_lock = Lock()
        self.ratelimiter = RateLimiter(RATE_LIMIT_RPS, RL_WINDOW_S)

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(MAX_CONN_QUEUE)
        print(f"[MT] Server started on {self.host}:{self.port}, pool={POOL_SIZE}, simulate={SIMULATE_WORK_S}s")

        try:
            while True:
                client_socket, addr = self.server_socket.accept()
                self.pool.submit(self._serve_connection, client_socket, addr)
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            try:
                self.pool.shutdown(wait=True)
            finally:
                self.server_socket.close()


    def _serve_connection(self, client_socket: socket.socket, addr):
        try:
            client_ip, client_port = addr
            req = client_socket.recv(4096).decode('utf-8', errors='ignore')
            if not req:
                return

            line0 = req.split('\n', 1)[0].strip()
            parts = line0.split()
            if len(parts) < 2:
                self._send(client_socket, 400, b"Bad Request")
                return

            method, path = parts[0], unquote(parts[1])
            if method != "GET":
                self._send(client_socket, 405, b"Method Not Allowed")
                return

            if not self.ratelimiter.allow(client_ip):
                self._send(client_socket, 429, b"Too Many Requests")
                return

            if SIMULATE_WORK_S > 0:
                time.sleep(SIMULATE_WORK_S)

            self._inc_hit(path)

            self._serve_path(client_socket, path)
        except Exception as e:
            try:
                self._send(client_socket, 500, f"Internal Server Error: {e}".encode())
            except Exception:
                pass
        finally:
            try:
                client_socket.close()
            except Exception:
                pass


    def _inc_hit(self, path):
        if NAIVE_COUNTER:
            old = self._hits[path]
            time.sleep(0.005)
            self._hits[path] = old + 1
        else:
            with self._hits_lock:
                self._hits[path] += 1

    def _get_hits(self, path):
        if NAIVE_COUNTER:
            return self._hits[path]
        else:
            with self._hits_lock:
                return self._hits[path]

    def _serve_path(self, client_socket, path):
        if path == '/':
            path = ''
        full_path = os.path.normpath(os.path.join(self.directory, path.lstrip('/')))
        if not full_path.startswith(self.directory):
            self._send(client_socket, 403, b"Forbidden")
            return
        if not os.path.exists(full_path):
            self._send(client_socket, 404, b"<h1>404 Not Found</h1>", "text/html")
            return
        if os.path.isdir(full_path):
            self._serve_directory(client_socket, full_path, path)
        else:
            self._serve_file(client_socket, full_path)

    def _serve_file(self, client_socket, file_path):
        mime_type, _ = mimetypes.guess_type(file_path)
        if mime_type not in ['text/html', 'image/png', 'application/pdf']:
            self._send(client_socket, 415, b"Unsupported Media Type")
            return
        with open(file_path, 'rb') as f:
            body = f.read()
        self._send(client_socket, 200, body, mime_type)

    def _serve_directory(self, client_socket, dir_path, url_path):
        items = sorted(os.listdir(dir_path))
        rows = []
        # Parent link
        if url_path:
            parent = '/'.join(url_path.rstrip('/').split('/')[:-1])
            rows.append(f'<tr><td class="dir"><a href="/{parent}">..</a></td><td></td></tr>')

        for item in items:
            item_path = os.path.join(dir_path, item)
            encoded = quote(item)
            url_item = f"{url_path.rstrip('/')}/{encoded}"
            if os.path.isdir(item_path):
                hit_path = url_item + '/'
                hits = self._get_hits(unquote(hit_path))
                rows.append(f'<tr><td class="dir"><a href="{hit_path}">{item}/</a></td><td>{hits}</td></tr>')
            else:
                hits = self._get_hits(unquote(url_item))
                rows.append(f'<tr><td class="file"><a href="{url_item}">{item}</a></td><td>{hits}</td></tr>')

        html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>Directory listing for {url_path or '/'}</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 20px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ccc; padding: 6px 10px; text-align: left; }}
.dir a {{ font-weight: bold; }}
</style></head>
<body>
<h1>Directory listing for {url_path or '/'}</h1>
<table>
  <tr><th>File / Directory</th><th>Hits</th></tr>
  {''.join(rows)}
</table>
</body></html>"""
        self._send(client_socket, 200, html.encode(), "text/html")

    def _send(self, client_socket, status_code, body, content_type='text/plain'):
        status_messages = {
            200:'OK',400:'Bad Request',403:'Forbidden',404:'Not Found',
            405:'Method Not Allowed',415:'Unsupported Media Type',429:'Too Many Requests',
            500:'Internal Server Error'
        }
        status_message = status_messages.get(status_code, 'Unknown')
        headers = [
            f"HTTP/1.1 {status_code} {status_message}",
            f"Content-Type: {content_type}",
            f"Content-Length: {len(body)}",
            "Server: SimpleHTTPServerMT/2.0",
            f"Date: {datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')}",
            "Connection: close",
            "\r\n"
        ]
        client_socket.sendall(("\r\n".join(headers)).encode('utf-8') + body)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python server_mt.py <directory>")
        sys.exit(1)
    content_dir = sys.argv[1]
    if not os.path.isdir(content_dir):
        print("Invalid directory")
        sys.exit(1)
    HTTPServerMT(content_dir).start()
