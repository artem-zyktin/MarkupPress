from os import getenv

from flask import Flask, Response, make_response, render_template, request
from werkzeug.exceptions import HTTPException
from weasyprint import HTML
from weasyprint.urls import URLFetcher

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024


@app.errorhandler(HTTPException)
def http_error(error):
    return {'error': error.description}, error.code


@app.get('/')
def index():
    response = make_response(render_template(
        'index.html',
        max_bytes=app.config['MAX_CONTENT_LENGTH'],
        public_api_url=getenv('PDF_PUBLIC_API_URL'),
    ))
    response.headers['Content-Security-Policy'] = (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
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

    fetcher = URLFetcher(allowed_protocols=('data',))
    pdf = HTML(string=source, url_fetcher=fetcher).write_pdf()
    return Response(pdf, mimetype='application/pdf', headers={'Cache-Control': 'no-store'})
