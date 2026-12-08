"""Local server for the gallery (module scripts don't run from file://).

Run: python serve.py   then open http://localhost:8765
"""
import functools, http.server, sys, webbrowser
from pathlib import Path

PORT = 8765

class Handler(http.server.SimpleHTTPRequestHandler):
    # Windows' registry sometimes maps .js to text/plain, which breaks ES modules
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.js': 'text/javascript', '.mjs': 'text/javascript', '.cjs': 'text/javascript',
                      '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm',
                      '.svg': 'image/svg+xml', '.webp': 'image/webp', '.avif': 'image/avif',
                      '.woff2': 'font/woff2', '.woff': 'font/woff', '.glb': 'model/gltf-binary',
                      '.gltf': 'model/gltf+json', '.zip': 'application/zip'}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')  # revalidate: files change when tools re-run
        super().end_headers()

    def log_message(self, *args):
        pass

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    handler = functools.partial(Handler, directory=str(root))
    with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), handler) as srv:
        url = f'http://localhost:{PORT}/'
        print(f'Galerie sur {url}  (Ctrl+C pour arreter)')
        if '--no-browser' not in sys.argv:
            webbrowser.open(url)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
