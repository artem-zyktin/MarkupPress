#!/bin/bash
set -euo pipefail

export PDF_EDITOR_ENABLED="${PDF_EDITOR_ENABLED:-1}"
case "$PDF_EDITOR_ENABLED" in
    0|1) ;;
    *) echo 'PDF_EDITOR_ENABLED must be 0 or 1' >&2; exit 1 ;;
esac

install -d -m 700 /tmp/markuppress-nginx
printf 'set $pdf_editor_enabled %s;\n' "$PDF_EDITOR_ENABLED" > /tmp/markuppress-nginx/editor-mode.conf

python deploy/configure_openapi.py > /tmp/markuppress-nginx/openapi.json

gunicorn --config gunicorn.conf.py app:app &
renderer_pid=$!
(
    ulimit -v 98304
    exec nginx -e stderr -c /app/deploy/nginx.conf -g 'daemon off;'
) &
gateway_pid=$!

stop() {
    kill -QUIT "$gateway_pid" 2>/dev/null || true
    kill -TERM "$renderer_pid" 2>/dev/null || true
    wait "$gateway_pid" "$renderer_pid" 2>/dev/null || true
}

trap stop EXIT
trap 'exit 0' TERM INT QUIT
wait -n "$renderer_pid" "$gateway_pid"
exit 1
