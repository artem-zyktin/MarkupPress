# MarkupPress

Convert HTML to PDF through a web editor or an HTTP API.

## Web editor

Paste HTML, upload a UTF-8 HTML file, or start with the built-in example. Select **Create PDF** to preview and download it. The editor and API clients share the public rate limit.

## Public API

Send raw UTF-8 HTML to `POST /api/pdf-render` with `Content-Type: text/html; charset=utf-8`. The service returns the PDF in the response body.

The [OpenAPI specification](openapi.json) describes the request, response, and errors for client generation. Fetch it with `GET /api/pdf-render/openapi.json`. The render endpoint links to the specification with a `Link` header and `rel="service-desc"` on PDF responses and on `405 Method Not Allowed` responses. When generating a client from the repository file, set the base URL to your gateway.

~~~sh
curl -fsS -X POST 'http://127.0.0.1:8001/api/pdf-render' \
  -H 'Content-Type: text/html; charset=utf-8' \
  --data-binary @document.html \
  -o document.pdf
~~~

You can put CSS in a `<style>` element and set print options with `@page`. Embed images and fonts as `data:` URLs. The Docker image includes DejaVu fonts with Cyrillic coverage.

| Status | Meaning |
| --- | --- |
| `200` | PDF in the response body with media type `application/pdf` |
| `400` | Empty HTML, invalid UTF-8, or an embedded XML resource with a DTD |
| `405` | The endpoint requires `POST` |
| `413` | The request body exceeds 5 MiB |
| `415` | The request must use the `text/html` media type |
| `422` | The content is too wide to fit automatically |
| `429` | The public rate or concurrency limit was reached |

Print rules in the submitted CSS control page size, margins, and breaks. If the document has no `@page` rule and content would extend beyond the sheet, the renderer fits the layout to the page width while preserving pagination.

## Security

- **Request validation.** The API accepts only `POST` with UTF-8 HTML sent as `text/html`. Nginx and the app enforce a 5 MiB request body limit.
- **Rate and concurrency limits.** The gateway allows up to 10 requests per minute across all clients, with at least six seconds between admitted requests and one active render at a time. A `429` response includes `Retry-After` in seconds.
- **Resource loading.** The renderer accepts embedded resources through `data:` URLs. It blocks requests for network resources and local files.
- **XML entity protection.** Embedded XML, including SVG images, is checked for a DTD before the renderer parses it. Requests with a DTD in an embedded resource receive `400`. This prevents DTD-based entity expansion (Billion Laughs) and external entity resolution (XXE) through these resources. The standard HTML doctype remains supported.
- **Resource limits.** Gunicorn sets a 10-second worker timeout. The default Compose configuration limits each render worker to 384 MiB of address space, and caps the container at two CPUs and 96 processes or threads in total. The application and gateway run under an unprivileged account.
- **Browser and cache controls.** The editor uses a Content Security Policy to restrict scripts, styles, images, and network connections. PDF responses use `Cache-Control: no-store`.

## Run locally

Install Docker with Compose and run the following commands from the project directory.

~~~sh
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8001/health
~~~

Open `http://127.0.0.1:8001/pdf-render` for the editor through the gateway or `http://127.0.0.1:8000/` for the direct local editor. Send test render requests to `POST http://127.0.0.1:8000/render`. A service on the same Docker network can call `http://pdf-render:8000/render`.

## API-only deployment

To disable the editor and its static assets, set `PDF_EDITOR_ENABLED=0` in the Compose environment.

~~~sh
PDF_EDITOR_ENABLED=0 docker compose up --build -d --wait
curl -fsS -H 'Content-Type: text/html; charset=utf-8' --data-binary '<h1>PDF test</h1>' -o test.pdf http://127.0.0.1:8001/api/pdf-render
~~~

In PowerShell, set `$env:PDF_EDITOR_ENABLED = '0'` before running the Compose command. To keep the setting between shells, add `PDF_EDITOR_ENABLED=0` to the `.env` file beside `compose.yaml`.

The gateway continues to enforce API limits. Set `PDF_EDITOR_ENABLED=1` and run the Compose command again to enable the editor.

## Public deployment

The Compose command above starts one container with the renderer and the Nginx gateway. Caddy routes the editor and API paths on the same site to the gateway on loopback. Nginx enforces rate, concurrency, and upload limits before forwarding render requests.

To show your deployment URL in the served OpenAPI document and the editor's API notes, set `PDF_PUBLIC_API_URL` in a local `.env` file. Set `PDF_AUTHOR_URL` to show an author link in the footer.

~~~dotenv
PDF_PUBLIC_API_URL=https://example.com/api/pdf-render
PDF_AUTHOR_URL=https://example.com/
~~~

When upgrading from a deployment with a separate `api-gateway` service, add `--remove-orphans` to the first Compose run to release port `8001`.

The Caddy configuration is in [deploy/Caddyfile.api](deploy/Caddyfile.api). Define the `pdf-editor` snippet before importing it in the site's Caddy block.

## License

The software is licensed under the [BSD 3-Clause License](LICENSE). See [NOTICE](NOTICE) for generated documents.
