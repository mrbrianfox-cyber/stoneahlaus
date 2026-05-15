"""
AHL Funding Non-QM Underwriting Engine
Pure-Python web server — no Flask required.
Uses only Python standard library + pdfplumber/reportlab/lxml (already installed).
"""

import os, sys, json, uuid, shutil, mimetypes, io, traceback
from http.server import HTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs
from email.parser import BytesParser
from email import policy as email_policy
import threading

# ── runtime dirs ─────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
UPLOAD_ROOT  = os.path.join(BASE_DIR, 'uploads')
OUTPUT_ROOT  = os.path.join(BASE_DIR, 'outputs')
STATIC_DIR   = os.path.join(BASE_DIR, 'static')
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

os.makedirs(UPLOAD_ROOT, exist_ok=True)
os.makedirs(OUTPUT_ROOT, exist_ok=True)

# ── config ────────────────────────────────────────────────────────────────────
UW_PASSWORD  = os.environ.get('UW_PASSWORD', 'AHLfunding2024!')
SECRET       = os.environ.get('SECRET_KEY', 'ahl-secret-key-dev')
PORT         = int(os.environ.get('PORT', 5050))
ALLOWED_EXT  = {'.pdf', '.xml', '.docx', '.xlsx', '.xls', '.txt'}

# simple in-memory session store  { token: { 'authenticated': True } }
_sessions = {}


# ── import local modules ──────────────────────────────────────────────────────
sys.path.insert(0, BASE_DIR)
from extractor         import extract_all
from underwriter       import underwrite
from approval_generator import generate_approval


# ── session helpers ───────────────────────────────────────────────────────────
def _get_session(handler):
    raw = handler.headers.get('Cookie', '')
    c   = SimpleCookie()
    c.load(raw)
    tok = c.get('ahl_sess')
    if tok:
        return _sessions.get(tok.value, {})
    return {}

def _set_session(handler, data: dict):
    tok = str(uuid.uuid4())
    _sessions[tok] = data
    handler.send_header('Set-Cookie', f'ahl_sess={tok}; Path=/; HttpOnly; SameSite=Lax')
    return tok

def _is_authed(handler):
    return _get_session(handler).get('authenticated', False)


# ── multipart form-data parser ────────────────────────────────────────────────
def _parse_multipart(handler):
    """
    Returns (fields: dict, files: list of (name, filename, bytes))
    Works by wrapping the raw body in a fake email message and parsing it.
    """
    ctype  = handler.headers.get('Content-Type', '')
    length = int(handler.headers.get('Content-Length', 0))
    body   = handler.rfile.read(length)

    # Build a fake email so Python's email parser can handle multipart
    raw  = b'Content-Type: ' + ctype.encode() + b'\r\n\r\n' + body
    msg  = BytesParser(policy=email_policy.default).parsebytes(raw)

    fields = {}
    files  = []

    if msg.is_multipart():
        for part in msg.iter_parts():
            cd = part.get('Content-Disposition', '')
            name = None
            filename = None
            for token in cd.split(';'):
                token = token.strip()
                if token.startswith('name='):
                    name = token[5:].strip('"')
                elif token.startswith('filename='):
                    filename = token[9:].strip('"')
            if filename:
                files.append((name, filename, part.get_payload(decode=True)))
            elif name:
                fields[name] = part.get_payload(decode=True).decode('utf-8', errors='replace')

    return fields, files


# ── HTTP handler ──────────────────────────────────────────────────────────────
class UWHandler(BaseHTTPRequestHandler):

    # ── routing ───────────────────────────────────────────────────────────────
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ('/', '/index.html'):
            if not _is_authed(self):
                self._redirect('/login')
                return
            self._serve_template('index.html')
        elif path in ('/login', '/login.html'):
            self._serve_template('login.html')
        elif path.startswith('/static/'):
            self._serve_static(path[8:])
        elif path.startswith('/download/'):
            if not _is_authed(self): self._json_error('Not authenticated', 401); return
            self._handle_download(path[10:])
        else:
            self._not_found()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == '/login':
            self._handle_login()
        elif path == '/logout':
            self._handle_logout()
        elif path == '/upload':
            if not _is_authed(self): self._json_error('Not authenticated', 401); return
            self._handle_upload()
        elif path == '/underwrite':
            if not _is_authed(self): self._json_error('Not authenticated', 401); return
            self._handle_underwrite()
        elif path == '/conditions':
            if not _is_authed(self): self._json_error('Not authenticated', 401); return
            self._handle_conditions()
        else:
            self._not_found()

    # ── auth ──────────────────────────────────────────────────────────────────
    def _handle_login(self):
        body = self._read_json()
        pw   = body.get('password', '')
        if pw == UW_PASSWORD:
            self._begin_response(200, 'application/json')
            _set_session(self, {'authenticated': True})
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True}).encode())
        else:
            self._json_error('Invalid password', 401)

    def _handle_logout(self):
        self._begin_response(200, 'application/json')
        self.send_header('Set-Cookie', 'ahl_sess=; Path=/; Max-Age=0')
        self.end_headers()
        self.wfile.write(json.dumps({'ok': True}).encode())

    # ── upload & extract ──────────────────────────────────────────────────────
    def _handle_upload(self):
        try:
            fields, files = _parse_multipart(self)
        except Exception as e:
            self._json_error(f'Parse error: {e}'); return

        if not files:
            self._json_error('No files received'); return

        session_id = str(uuid.uuid4())
        upload_dir = os.path.join(UPLOAD_ROOT, session_id)
        os.makedirs(upload_dir, exist_ok=True)

        saved = []
        for (fname_field, filename, data) in files:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in ALLOWED_EXT:
                self._json_error(f'File type {ext} not allowed'); return
            safe = _safe_filename(filename)
            dest = os.path.join(upload_dir, safe)
            with open(dest, 'wb') as f:
                f.write(data)
            saved.append(dest)

        if not saved:
            self._json_error('No valid files saved'); return

        try:
            extracted = extract_all(saved)
        except Exception as e:
            self._json_error(f'Extraction error: {e}'); return

        # store session id in server-side session
        sess = _get_session(self)
        sess['upload_session_id'] = session_id
        tok  = str(uuid.uuid4())
        _sessions[tok] = sess

        self._begin_response(200, 'application/json')
        self.send_header('Set-Cookie', f'ahl_sess={tok}; Path=/; HttpOnly; SameSite=Lax')
        self.end_headers()
        self.wfile.write(json.dumps({'ok': True, 'session_id': session_id, 'data': extracted}).encode())

    # ── conditions preview ────────────────────────────────────────────────────
    def _handle_conditions(self):
        body = self._read_json()
        loan_data = body.get('data', {})
        if not loan_data:
            self._json_error('No loan data'); return
        try:
            conditions = underwrite(loan_data)
        except Exception as e:
            self._json_error(f'Underwriting error: {e}'); return
        self._json_ok({'conditions': conditions})

    # ── generate approval ─────────────────────────────────────────────────────
    def _handle_underwrite(self):
        body = self._read_json()
        loan_data  = body.get('data', {})
        session_id = body.get('session_id') or str(uuid.uuid4())

        if not loan_data:
            self._json_error('No loan data'); return

        try:
            conditions = underwrite(loan_data)
        except Exception as e:
            self._json_error(f'Underwriting error: {e}'); return

        output_dir = os.path.join(OUTPUT_ROOT, session_id)
        os.makedirs(output_dir, exist_ok=True)

        try:
            result = generate_approval(loan_data, conditions, output_dir)
        except Exception as e:
            traceback.print_exc()
            self._json_error(f'Document generation error: {e}'); return

        docx_name = os.path.basename(result.get('docx', ''))
        pdf_name  = os.path.basename(result.get('pdf',  ''))
        s = loan_data

        self._json_ok({
            'session_id':    session_id,
            'filename_base': result.get('filename_base', 'Approval'),
            'docx_url':  f'/download/{session_id}/{docx_name}' if docx_name else None,
            'pdf_url':   f'/download/{session_id}/{pdf_name}'  if pdf_name  else None,
            'conditions': conditions,
            'summary': {
                'borrower':    s.get('borrower_name', ''),
                'property':    s.get('subject_property_address', ''),
                'loan_amount': s.get('loan_amount', ''),
                'program':     s.get('program', ''),
                'ptd_total':   len(conditions.get('ptd', [])),
                'ptd_open':    len([c for c in conditions.get('ptd', []) if c.get('is_open')]),
                'ptc_total':   len(conditions.get('ptc', [])),
                'ptf_total':   len(conditions.get('ptf', [])),
            }
        })

    # ── download ──────────────────────────────────────────────────────────────
    def _handle_download(self, rest):
        parts = rest.strip('/').split('/', 1)
        if len(parts) != 2:
            self._not_found(); return
        sid, fname = parts
        safe_sid   = _safe_filename(sid)
        safe_fname = _safe_filename(fname)
        path = os.path.join(OUTPUT_ROOT, safe_sid, safe_fname)
        if not os.path.exists(path):
            self._not_found(); return
        mime = ('application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                if path.endswith('.docx') else 'application/pdf')
        size = os.path.getsize(path)
        self._begin_response(200, mime)
        self.send_header('Content-Disposition', f'attachment; filename="{safe_fname}"')
        self.send_header('Content-Length', str(size))
        self.end_headers()
        with open(path, 'rb') as f:
            shutil.copyfileobj(f, self.wfile)

    # ── static files ──────────────────────────────────────────────────────────
    def _serve_static(self, filename):
        safe = _safe_filename(filename)
        path = os.path.join(STATIC_DIR, safe)
        if not os.path.exists(path):
            self._not_found(); return
        mime, _ = mimetypes.guess_type(path)
        mime = mime or 'application/octet-stream'
        size = os.path.getsize(path)
        self._begin_response(200, mime)
        self.send_header('Content-Length', str(size))
        self.end_headers()
        with open(path, 'rb') as f:
            shutil.copyfileobj(f, self.wfile)

    # ── templates ─────────────────────────────────────────────────────────────
    def _serve_template(self, name):
        path = os.path.join(TEMPLATE_DIR, name)
        if not os.path.exists(path):
            self._not_found(); return
        with open(path, 'rb') as f:
            data = f.read()
        self._begin_response(200, 'text/html')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ── helpers ───────────────────────────────────────────────────────────────
    def _read_json(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = self.rfile.read(length)
        try:
            return json.loads(body)
        except Exception:
            return {}

    def _begin_response(self, code, ctype):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-cache')

    def _redirect(self, location):
        self.send_response(302)
        self.send_header('Location', location)
        self.end_headers()

    def _json_ok(self, data: dict):
        payload = json.dumps({'ok': True, **data}).encode()
        self._begin_response(200, 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _json_error(self, msg, code=400):
        payload = json.dumps({'ok': False, 'error': msg}).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _not_found(self):
        self._json_error('Not found', 404)

    def log_message(self, fmt, *args):
        # suppress default access log noise; still print errors
        pass


# ── filename sanitizer ────────────────────────────────────────────────────────
def _safe_filename(name):
    import re
    name = os.path.basename(name)
    name = re.sub(r'[^\w\.\-]', '_', name)
    return name or 'file'


# ── entry point ───────────────────────────────────────────────────────────────
def run(open_browser=True):
    server = HTTPServer(('127.0.0.1', PORT), UWHandler)
    url    = f'http://127.0.0.1:{PORT}'
    print(f'\n✅ AHL Underwriting Engine running at: {url}')
    print(f'   Password: {UW_PASSWORD}')
    print('   Press Ctrl+C to stop.\n')

    if open_browser:
        import webbrowser
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nServer stopped.')
        server.server_close()


if __name__ == '__main__':
    run()
