import socket
import os
import sys
import mimetypes
import time
from urllib.parse import unquote
from datetime import datetime

SIMULATE_WORK_S = float(os.getenv("SIMULATE_WORK_S", "0"))


class HTTPServer:
    def __init__(self, directory, host='0.0.0.0', port=8000):
        self.directory = os.path.abspath(directory)
        self.host = host
        self.port = port
        self.server_socket = None

    def start(self):
        """Start the HTTP server"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)

        print(f"Server started on {self.host}:{self.port}")
        print(f"Serving directory: {self.directory}")
        print(f"Simulate work delay: {SIMULATE_WORK_S}s")

        while True:
            try:
                client_socket, addr = self.server_socket.accept()
                print(f"\nConnection from {addr}")
                self.handle_request(client_socket)
            except KeyboardInterrupt:
                print("\nShutting down server...")
                break
            except Exception as e:
                print(f"Error: {e}")
            finally:
                if client_socket:
                    client_socket.close()

        self.server_socket.close()

    def handle_request(self, client_socket):
        """Handle incoming HTTP request"""
        try:
            request = client_socket.recv(4096).decode('utf-8')

            if not request:
                return

            lines = request.split('\n')
            request_line = lines[0].strip()
            print(f"Request: {request_line}")

            parts = request_line.split()
            if len(parts) < 2:
                self.send_response(client_socket, 400, b"Bad Request")
                return

            method = parts[0]
            path = unquote(parts[1])

            if method != 'GET':
                self.send_response(client_socket, 405, b"Method Not Allowed")
                return

            if SIMULATE_WORK_S > 0:
                time.sleep(SIMULATE_WORK_S)

            self.serve_path(client_socket, path)

        except Exception as e:
            print(f"Error handling request: {e}")
            self.send_response(client_socket, 500, b"Internal Server Error")

    def serve_path(self, client_socket, path):
        """Serve file or directory"""
        if path == '/':
            path = ''

        full_path = os.path.normpath(os.path.join(self.directory, path.lstrip('/')))

        if not full_path.startswith(self.directory):
            self.send_response(client_socket, 403, b"Forbidden")
            return

        if not os.path.exists(full_path):
            self.send_response(client_socket, 404, b"<h1>404 Not Found</h1><p>The requested file was not found.</p>",
                               'text/html')
            return

        if os.path.isdir(full_path):
            self.serve_directory(client_socket, full_path, path)
        else:
            self.serve_file(client_socket, full_path)

    def serve_file(self, client_socket, file_path):
        """Serve a file"""
        try:
            mime_type, _ = mimetypes.guess_type(file_path)

            if mime_type not in ['text/html', 'image/png', 'application/pdf']:
                self.send_response(client_socket, 415, b"Unsupported Media Type")
                return

            with open(file_path, 'rb') as f:
                content = f.read()

            self.send_response(client_socket, 200, content, mime_type)
            print(f"Served file: {file_path}")

        except Exception as e:
            print(f"Error serving file: {e}")
            self.send_response(client_socket, 500, b"Internal Server Error")

    def serve_directory(self, client_socket, dir_path, url_path):
        """Serve directory listing"""
        try:
            items = os.listdir(dir_path)
            items.sort()

            html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Directory listing for {url_path or '/'}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        ul {{ list-style: none; padding: 0; }}
        li {{ padding: 8px; border-bottom: 1px solid #eee; }}
        a {{ text-decoration: none; color: #0066cc; }}
        a:hover {{ text-decoration: underline; }}
        .dir {{ font-weight: bold; }}
        .file {{ color: #666; }}
    </style>
</head>
<body>
    <h1>Directory listing for {url_path or '/'}</h1>
    <hr>
    <ul>
"""

            if url_path:
                parent = '/'.join(url_path.rstrip('/').split('/')[:-1])
                html += f'        <li class="dir"><a href="/{parent}">📁 Parent Directory</a></li>\n'

            from urllib.parse import quote

            for item in items:
                item_path = os.path.join(dir_path, item)
                encoded_item = quote(item)
                url_item = f"{url_path.rstrip('/')}/{encoded_item}"

                if os.path.isdir(item_path):
                    html += f'        <li class="dir"><a href="{url_item}/">📁 {item}/</a></li>\n'
                else:
                    html += f'        <li class="file"><a href="{url_item}">📄 {item}</a></li>\n'

            html += """    </ul>
    <hr>
</body>
</html>"""

            self.send_response(client_socket, 200, html.encode('utf-8'), 'text/html')
            print(f"Served directory: {dir_path}")

        except Exception as e:
            print(f"Error serving directory: {e}")
            self.send_response(client_socket, 500, b"Internal Server Error")

    def send_response(self, client_socket, status_code, body, content_type='text/html'):
        """Send HTTP response"""
        status_messages = {
            200: 'OK',
            400: 'Bad Request',
            403: 'Forbidden',
            404: 'Not Found',
            405: 'Method Not Allowed',
            415: 'Unsupported Media Type',
            500: 'Internal Server Error'
        }

        status_message = status_messages.get(status_code, 'Unknown')

        response = f"HTTP/1.1 {status_code} {status_message}\r\n"
        response += f"Content-Type: {content_type}\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += f"Server: SimpleHTTPServer/1.0\r\n"
        response += f"Date: {datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')}\r\n"
        response += "Connection: close\r\n"
        response += "\r\n"

        client_socket.sendall(response.encode('utf-8') + body)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python server.py <directory>")
        sys.exit(1)

    directory = sys.argv[1]

    if not os.path.isdir(directory):
        print(f"Error: {directory} is not a valid directory")
        sys.exit(1)

    server = HTTPServer(directory)
    server.start()