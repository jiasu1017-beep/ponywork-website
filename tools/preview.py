"""Preview generated pages with GitHub Pages project URLs and a real HTTP 404."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from urllib.parse import urlsplit

from build import BASE, PAGES, ROOT

PREFIX = urlsplit(BASE).path
PUBLIC = {name + ".html" for name in PAGES} | {
    "styles.css", "site.js", "release-count.js", "feedback.js", "sitemap.xml", "robots.txt",
}
PUBLIC.update(p.relative_to(ROOT).as_posix() for p in (ROOT / "images/optimized").iterdir() if p.is_file())


class Preview(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_page(head=True)

    def do_GET(self):
        self.send_page(head=False)

    def send_page(self, head):
        path = urlsplit(self.path).path
        name = path.removeprefix(PREFIX) if path.startswith(PREFIX) else path.removeprefix("/")
        name = name or "index.html"
        code = 200 if name in PUBLIC else 404
        target = ROOT / (name if code == 200 else "404.html")
        body = target.read_bytes()
        self.send_response(code)
        self.send_header("Content-Type", guess_type(target.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8743)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Preview) as server:
        print(f"http://127.0.0.1:{args.port}{PREFIX}", flush=True)
        server.serve_forever()
