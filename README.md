# PDF Render

Convert HTML to PDF from the [web editor](https://zyktin.com/pdf-render) or through the public HTTP API.

## Web editor

Paste HTML, upload a UTF-8 HTML file, or start with the built-in example. Select **Create PDF** to preview and download it. The editor and API clients share the public rate limit.

## Public API

Send raw UTF-8 HTML to `POST https://pdf.zyktin.com/api/render` with `Content-Type: text/html; charset=utf-8`. The service returns the PDF in the response body.

~~~sh
curl -fsS -X POST 'https://pdf.zyktin.com/api/render' \
  -A 'MyApp/1.0' \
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
| `429` | The public rate or concurrency limit was reached |

The public service accepts up to 10 requests per minute across all clients, with at least six seconds between admitted requests and one active render at a time. After a `429` response, wait for the interval in `Retry-After` before retrying. The rendering timeout is 10 seconds. On the public deployment, each render worker has a 384 MiB address-space limit.

Set a descriptive `User-Agent` header when integrating from a script or HTTP library. The edge may reject default clients such as `Python-urllib`.

## Run locally

Install Docker with Compose and run the following commands from the project directory.

~~~sh
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8000/health
~~~

Open `http://127.0.0.1:8000/` for the local editor. Send test render requests to `POST http://127.0.0.1:8000/render`. A service on the same Docker network can call `http://pdf-render:8000/render`.

## Public deployment

~~~sh
docker compose -f compose.yaml -f compose.public.yaml up -d --build --wait
~~~

The public API uses a Cloudflare-proxied DNS record. Caddy routes the API to the Nginx gateway on loopback. Nginx enforces rate, concurrency, and upload limits before forwarding requests to the renderer. Caddy also routes the editor on the main site, and the browser sends render requests to the public API.

The Caddy configuration is in [deploy/Caddyfile.api](deploy/Caddyfile.api). Define the `pdf-editor` snippet before importing it in the editor site's Caddy block. The API host uses `/config/pdf-api-cloudflare.caddy` for its allowed source addresses and allows browser requests from `https://zyktin.com`. [Cloudflare network ranges](https://www.cloudflare.com/ips/)

## License

The software is licensed under the [BSD 3-Clause License](LICENSE). See [NOTICE](NOTICE) for generated documents.
