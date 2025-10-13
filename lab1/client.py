#!/usr/bin/env python3
import socket
import sys
import os


class HTTPClient:
    def __init__(self, host, port, path, save_dir):
        self.host = host
        self.port = int(port)
        self.path = path if path.startswith('/') else '/' + path
        self.save_dir = save_dir

    def request(self):
        """Send HTTP GET request"""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect((self.host, self.port))

            request = f"GET {self.path} HTTP/1.1\r\n"
            request += f"Host: {self.host}\r\n"
            request += "Connection: close\r\n"
            request += "\r\n"

            client_socket.sendall(request.encode('utf-8'))

            response = b""
            while True:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                response += chunk

            client_socket.close()

            self.handle_response(response)

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def handle_response(self, response):
        """Parse and handle HTTP response"""
        try:
            header_end = response.find(b'\r\n\r\n')
            if header_end == -1:
                print("Invalid HTTP response")
                return

            headers = response[:header_end].decode('utf-8', errors='ignore')
            body = response[header_end + 4:]

            header_lines = headers.split('\r\n')
            status_line = header_lines[0]

            print(f"Status: {status_line}")

            status_code = int(status_line.split()[1])

            if status_code != 200:
                print(f"Error: Server returned status code {status_code}")
                if body:
                    print(body.decode('utf-8', errors='ignore'))
                return

            content_type = None
            for line in header_lines[1:]:
                if line.lower().startswith('content-type:'):
                    content_type = line.split(':', 1)[1].strip().lower()
                    break

            print(f"Content-Type: {content_type}")

            if content_type and ('text/html' in content_type):
                print("\n--- HTML Content ---")
                print(body.decode('utf-8', errors='ignore'))

            elif content_type and ('image/png' in content_type):
                filename = os.path.basename(self.path) or 'image.png'
                filepath = os.path.join(self.save_dir, filename)

                os.makedirs(self.save_dir, exist_ok=True)
                with open(filepath, 'wb') as f:
                    f.write(body)

                print(f"\nImage saved to: {filepath}")
                print(f"File size: {len(body)} bytes")

            elif content_type and ('application/pdf' in content_type):
                filename = os.path.basename(self.path) or 'document.pdf'
                filepath = os.path.join(self.save_dir, filename)

                os.makedirs(self.save_dir, exist_ok=True)
                with open(filepath, 'wb') as f:
                    f.write(body)

                print(f"\nPDF saved to: {filepath}")
                print(f"File size: {len(body)} bytes")
            else:
                print("\nUnknown content type, displaying as text:")
                print(body.decode('utf-8', errors='ignore'))

        except Exception as e:
            print(f"Error handling response: {e}")


if __name__ == '__main__':
    if len(sys.argv) != 5:
        print("Usage: python client.py server_host server_port url_path directory")
        print("Example: python client.py localhost 8000 /index.html downloads")
        sys.exit(1)

    host = sys.argv[1]
    port = sys.argv[2]
    path = sys.argv[3]
    save_dir = sys.argv[4]

    client = HTTPClient(host, port, path, save_dir)
    client.request()