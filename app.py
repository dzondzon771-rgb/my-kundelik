"""Local launcher. Only explicitly public assets are served."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import mimetypes
import sys
import webbrowser
from build import render

ROOT = Path(__file__).resolve().parent
PUBLIC = set("""index.html manifest.json icon-192.png icon-512.png sw.js
brython.js brython_stdlib.js client.py diary.py journal.py workbooks.py dashboard.py firebase.js
head-dashboard.css head-dashboard.js ai-assistant.css ai-assistant.js report-excel.js""".split())


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        name = urlsplit(self.path).path[1:] or 'index.html'
        if name not in PUBLIC:
            self.send_error(404)
            return
        body = render().encode('utf-8') if name == 'index.html' else (ROOT / name).read_bytes()
        mime = {'.py': 'text/plain', '.js': 'text/javascript'}.get(
            Path(name).suffix, mimetypes.guess_type(name)[0])
        self.send_response(200)
        self.send_header('Content-Type', mime + ('; charset=utf-8' if mime.startswith('text/') else ''))
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 5072), Handler)
    except OSError:
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    with server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(url, flush=True)
        if '--open' in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
