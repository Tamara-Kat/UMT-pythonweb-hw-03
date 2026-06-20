import json
import pathlib
import urllib.parse
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from jinja2 import Environment, FileSystemLoader

env = Environment(loader=FileSystemLoader('.'))

class HttpHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        pr_url = urllib.parse.urlparse(self.path)
        path = pr_url.path

        if path == '/' or path == '/index.html':
            self.send_html_file('index.html')
        elif path == '/message' or path == '/message.html':
            self.send_html_file('message.html')
        elif path == '/read':
            self.render_read_page()
        elif path in ['/style.css', '/logo.png']:
            self.send_static_file(path.lstrip('/'))
        else:
            self.send_html_file('error.html', 404)

    def do_POST(self):
        if self.path == '/message':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            parsed_data = urllib.parse.parse_qs(post_data.decode('utf-8'))
            username = parsed_data.get('username', [''])[0]
            message = parsed_data.get('message', [''])[0]
            
            self.save_to_json(username, message)
            
            self.send_response(302)
            self.send_header('Location', '/read')
            self.end_headers()

    def send_html_file(self, filename, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        file_path = pathlib.Path(filename)
        if file_path.exists():
            with open(file_path, 'rb') as fd:
                self.wfile.write(fd.read())
        else:
            self.wfile.write(b"<h1>File Not Found</h1>")

    def send_static_file(self, filename):
        file_path = pathlib.Path(filename)
        if file_path.exists():
            self.send_response(200)
            if filename.endswith('.css'):
                self.send_header('Content-type', 'text/css')
            elif filename.endswith('.png'):
                self.send_header('Content-type', 'image/png')
            self.end_headers()
            with open(file_path, 'rb') as fd:
                self.wfile.write(fd.read())
        else:
            self.send_html_file('error.html', 404)

    def render_read_page(self):
        json_file = pathlib.Path('storage/data.json')
        messages_data = {}
        if json_file.exists() and json_file.stat().st_size > 0:
            with open(json_file, 'r', encoding='utf-8') as fd:
                try:
                    messages_data = json.load(fd)
                except json.JSONDecodeError:
                    pass
        try:
            template = env.get_template('read.html')
            html_content = template.render(messages=messages_data)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html_content.encode('utf-8'))
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Помилка шаблону: {e}".encode('utf-8'))

    def save_to_json(self, username, message):
        storage_dir = pathlib.Path('storage')
        storage_dir.mkdir(exist_ok=True)
        json_file = storage_dir / 'data.json'
        data = {}
        if json_file.exists() and json_file.stat().st_size > 0:
            with open(json_file, 'r', encoding='utf-8') as fd:
                try:
                    data = json.load(fd)
                except json.JSONDecodeError:
                    pass
        timestamp = str(datetime.now())
        data[timestamp] = {"username": username, "message": message}
        with open(json_file, 'w', encoding='utf-8') as fd:
            json.dump(data, fd, ensure_ascii=False, indent=2)

def run(port=3000):
    server_address = ('', port)
    http = HTTPServer(server_address, HttpHandler)
    print(f"Сервер запущено! Відкрий у браузері: http://localhost:{port}")
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        http.server_close()

if __name__ == '__main__':
    run()