from os import getenv
from urllib.parse import urlsplit

from flask import Flask, Response, abort, make_response, render_template, request, url_for
from werkzeug.exceptions import HTTPException
from rendering import LayoutError, UnsafeXmlError, render_pdf

editor_enabled = getenv('PDF_EDITOR_ENABLED', '1') == '1'
app = Flask(__name__, static_folder='static' if editor_enabled else None)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024


@app.errorhandler(HTTPException)
def http_error(error):
    return {'error': error.description}, error.code


@app.get('/')
@app.get('/pdf-render')
def index():
    if not editor_enabled:
        abort(404)

    public_api_url = getenv('PDF_PUBLIC_API_URL')
    public = request.path == '/pdf-render'
    render_url = url_for('render')
    render_path = render_url
    connect_sources = "'self'"
    if public:
        if not public_api_url:
            abort(404)
        public_endpoint = urlsplit(public_api_url)
        render_url = public_api_url
        render_path = public_endpoint.path
        connect_sources += f' {public_endpoint.scheme}://{public_endpoint.netloc}'

    response = make_response(render_template(
        'index.html',
        max_bytes=app.config['MAX_CONTENT_LENGTH'],
        public=public,
        public_api_url=public_api_url,
        render_url=render_url,
        render_path=render_path,
    ))
    response.headers['Content-Security-Policy'] = (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
        f"connect-src {connect_sources}; "
        "frame-src blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )
    return response


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/render')
def render():
    if request.mimetype != 'text/html':
        return {'error': 'Expected Content-Type: text/html with UTF-8 encoding.'}, 415

    try:
        source = request.get_data().decode('utf-8-sig')
    except UnicodeDecodeError:
        return {'error': 'HTML must be encoded as UTF-8.'}, 400

    if not source.strip():
        return {'error': 'HTML must not be empty.'}, 400

    try:
        pdf = render_pdf(source)
    except UnsafeXmlError as error:
        return {'error': str(error)}, 400
    except LayoutError as error:
        return {'error': str(error)}, 422
    return Response(pdf, mimetype='application/pdf', headers={'Cache-Control': 'no-store'})
