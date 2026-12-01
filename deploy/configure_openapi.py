import json
from os import getenv
from pathlib import Path
from urllib.parse import urlsplit


spec = json.loads(Path('openapi.json').read_text(encoding='utf-8'))
if public_api_url := getenv('PDF_PUBLIC_API_URL'):
    endpoint = urlsplit(public_api_url)
    if endpoint.scheme not in ('http', 'https') or not endpoint.hostname or endpoint.username is not None:
        raise SystemExit('PDF_PUBLIC_API_URL must be an absolute HTTP(S) URL without credentials.')
    spec['servers'] = [{
        'url': f'{endpoint.scheme}://{endpoint.netloc}',
        'description': 'This MarkupPress deployment',
    }]

print(json.dumps(spec, indent=2, ensure_ascii=False))
