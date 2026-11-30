# MarkupPress

Convert HTML to PDF from the [web editor](https://zyktin.com/pdf-render) or through the public HTTP API.

## Web editor

Paste HTML, upload a UTF-8 HTML file, or start with the built-in example. Select **Create PDF** to preview and download it. The editor and API clients share the public rate limit.

## Public API

Send raw UTF-8 HTML to `POST https://zyktin.com/api/pdf-render` with `Content-Type: text/html; charset=utf-8`. The service returns the PDF in the response body.

~~~sh
curl -fsS -X POST 'https://zyktin.com/api/pdf-render' \
  -H 'Content-Type: text/html; charset=utf-8' \
  --data-binary @document.html \
  -o document.pdf
~~~

You can put CSS in a `<style>` element and set print options with `@page`. Embed images and fonts as `data:` URLs. The renderer accepts embedded assets and blocks network and filesystem resource loading. The Docker image includes DejaVu fonts with Cyrillic coverage.

| Status | Meaning |
| --- | --- |
| `200` | PDF in the response body with media type `application/pdf` |
| `400` | Empty HTML or invalid UTF-8 |
| `405` | The endpoint requires `POST` |
| `413` | The request body exceeds 5 MiB |
| `415` | The request must use the `text/html` media type |
| `422` | The content is too wide to fit automatically |
| `429` | The public rate or concurrency limit was reached |

The public service accepts up to 10 requests per minute across all clients, with at least six seconds between admitted requests and one active render at a time. After a `429` response, wait for the interval in `Retry-After` before retrying. The rendering timeout is 10 seconds. On the public deployment, each render worker has a 384 MiB address-space limit.

Print rules in the submitted CSS control page size, margins, and breaks. If the document has no `@page` rule and content would extend beyond the sheet, the renderer fits the layout to the page width while preserving pagination.

## Run locally

Install Docker with Compose and run the following commands from the project directory.

~~~sh
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8001/health
~~~

Open `http://127.0.0.1:8000/` for the local editor. Send test render requests to `POST http://127.0.0.1:8000/render`. A service on the same Docker network can call `http://pdf-render:8000/render`.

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

When upgrading from a deployment with a separate `api-gateway` service, add `--remove-orphans` to the first Compose run to release port `8001`.

The Caddy configuration is in [deploy/Caddyfile.api](deploy/Caddyfile.api). Define the `pdf-editor` snippet before importing it in the site's Caddy block.

## License

The software is licensed under the [BSD 3-Clause License](LICENSE). See [NOTICE](NOTICE) for generated documents.
