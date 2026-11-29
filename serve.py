#!/usr/bin/env python3
"""Local KCIA website preview with a same-origin read-only directory proxy."""
import argparse
import json
import shutil
import subprocess
import tempfile
import ssl
import urllib.request
import urllib.error
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PUBLIC = Path(__file__).resolve().parent / 'public'
UPSTREAM = 'https://signal.kcia.tech/api/rooms'
LIMIT = 256 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

OPENER = urllib.request.build_opener(NoRedirect())

def urllib_directory():
    req = urllib.request.Request(UPSTREAM, headers={'Accept': 'application/json', 'User-Agent': 'KCIA-WAN-Client/1.0', 'Accept-Encoding': 'identity'})
    with OPENER.open(req, timeout=6) as response:
        if response.status != 200:
            raise ValueError(f'upstream HTTP {response.status}')
        raw = response.read(LIMIT + 1)
    return validate(raw)

def validate(raw):
    if len(raw) > LIMIT:
        raise ValueError('upstream response too large')
    result = json.loads(raw)
    if not isinstance(result, dict) or not isinstance(result.get('rooms'), list) or len(result['rooms']) > 256:
        raise ValueError('invalid directory JSON')
    return raw

def directory():
    # Prefer the platform curl (macOS system trust store). Fixed HTTPS URL,
    # verified TLS, no redirects, credentials or user-supplied arguments.
    curl = shutil.which('curl')
    if not curl:
        return urllib_directory()
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen([curl, '-q', '--silent', '--show-error', '--fail',
                               '--max-time', '6', '--connect-timeout', '4',
                               '--max-filesize', str(LIMIT), '--proto', '=https',
                               '--header', 'Accept: application/json', UPSTREAM],
                              stdout=subprocess.PIPE, stderr=errors) as proc:
            try:
                raw = proc.stdout.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise ValueError('upstream response too large')
                code = proc.wait(timeout=7)
                if code:
                    errors.seek(0)
                    detail = errors.read(512).decode('utf-8', 'replace')
                    # Error details stay in local logs; only a safe category goes to the browser.
                    raise RuntimeError(f'curl exit {code}: {detail.strip()}')
                return validate(raw)
            finally:
                if proc.poll() is None: proc.kill()

def error_reason(exc):
    if isinstance(exc, urllib.error.HTTPError): return f'upstream HTTP {exc.code}'
    if isinstance(exc, urllib.error.URLError):
        if isinstance(exc.reason, ssl.SSLError): return 'upstream TLS certificate error'
        return 'upstream DNS/TLS/connect error'
    if isinstance(exc, RuntimeError) and str(exc).startswith('curl exit '):
        return str(exc).split(':', 1)[0]
    if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)): return 'upstream timeout'
    if isinstance(exc, ValueError): return 'invalid upstream directory response'
    return 'upstream connection or response failed'

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)
    def list_directory(self, path):
        self.send_error(404)
    def do_GET(self):
        if urlsplit(self.path).path != '/api/rooms':
            return super().do_GET()
        try:
            raw = directory(); status = 200
        except Exception as exc:
            self.log_error('directory upstream: %s', exc)
            reason = error_reason(exc)
            raw = json.dumps({'error': reason}).encode(); status = 502
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-KCIA-Directory-Proxy', 'local-v5')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'KCIA website: http://127.0.0.1:{args.port}/', flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
