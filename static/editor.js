const example = `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Sample document</title>
<style>
  @page { size: A4; margin: 22mm; }
  body { font: 12pt/1.55 "DejaVu Sans", sans-serif; color: #222125; }
  h1 { font-size: 28pt; line-height: 1.1; }
  hr { border: 0; border-top: 2pt solid #a23d28; }
</style>
<h1>Sample document</h1>
<hr>
<p>This PDF was created from HTML.</p>
<p>Edit the text and styles to make your own document.</p>
</html>
`;

const form = document.querySelector('#editor');
const source = document.querySelector('#source');
const size = document.querySelector('#source-size');
const exampleButton = document.querySelector('#load-example');
const fileButton = document.querySelector('#choose-file');
const fileInput = document.querySelector('#file');
const generate = document.querySelector('#generate');
const status = document.querySelector('#status');
const preview = document.querySelector('#preview');
const placeholder = document.querySelector('#placeholder');
const previewMessage = document.querySelector('#preview-message');
const pdfActions = document.querySelector('#pdf-actions');
const openPdf = document.querySelector('#open-pdf');
const download = document.querySelector('#download');
const apiExample = document.querySelector('#api-example');
const apiCommand = document.querySelector('#api-command');
const copyApiCommand = document.querySelector('#copy-api-command');
const apiStatus = document.querySelector('#api-status');
const maxBytes = Number(form.dataset.maxBytes);
const encoder = new TextEncoder();
const decoder = new TextDecoder('utf-8', { fatal: true });
const sizeFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 1 });
const limitLabel = sizeFormat.format(maxBytes / 1048576) + ' MiB';

let pdfUrl;
let downloadName = 'document.pdf';

function showStatus(message, error = false) {
  status.textContent = message;
  status.toggleAttribute('data-error', error);
}

function setBusy(busy) {
  source.readOnly = busy;
  exampleButton.disabled = busy;
  fileButton.disabled = busy;
  generate.disabled = busy;
}

function sourceChanged() {
  size.textContent = sizeFormat.format(encoder.encode(source.value).length) + ' B / ' + limitLabel;
  showStatus('');

  if (pdfUrl) {
    preview.hidden = true;
    preview.removeAttribute('src');
    openPdf.removeAttribute('href');
    download.removeAttribute('href');
    URL.revokeObjectURL(pdfUrl);
    pdfUrl = undefined;
    pdfActions.hidden = true;
    placeholder.hidden = false;
  }
}

function useSource(html, filename = 'document.pdf') {
  source.value = html;
  downloadName = filename;
  sourceChanged();
}

source.addEventListener('input', sourceChanged);
exampleButton.addEventListener('click', () => {
  useSource(example);
  source.focus();
});
fileButton.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  fileInput.value = '';
  if (!file) return;

  if (file.size > maxBytes) {
    showStatus('Choose a file no larger than ' + limitLabel + '.', true);
    return;
  }

  setBusy(true);
  try {
    const bytes = await file.arrayBuffer();
    const filename = file.name.replace(/\.html?$/i, '') || 'document';
    try {
      useSource(decoder.decode(bytes), filename + '.pdf');
    } catch {
      showStatus('Save the HTML file as UTF-8 and open it again.', true);
    }
  } catch {
    showStatus('Could not read the file.', true);
  } finally {
    setBusy(false);
  }
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (generate.disabled) return;

  const html = source.value;
  if (!html.trim()) {
    showStatus('Paste HTML or open a file.', true);
    source.focus();
    return;
  }
  if (encoder.encode(html).length > maxBytes) {
    showStatus('The HTML exceeds ' + limitLabel + '.', true);
    return;
  }

  setBusy(true);
  previewMessage.textContent = 'Creating PDF…';
  showStatus('Creating PDF…');
  try {
    const response = await fetch(form.dataset.renderUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'text/html; charset=utf-8' },
      body: html,
    });
    if (response.status === 400) {
      const issue = await response.json().catch(() => null);
      showStatus(issue?.error || 'Could not read the document. Check the HTML and try again.', true);
      return;
    }
    if (response.status === 413) {
      showStatus('The HTML exceeds ' + limitLabel + '.', true);
      return;
    }
    if (response.status === 422) {
      showStatus('The layout is too wide to fit automatically. Set the page size with @page.', true);
      return;
    }
    if (response.status === 429) {
      const wait = Number(response.headers.get('Retry-After'));
      showStatus(Number.isInteger(wait) && wait > 0
        ? 'Service busy. Try again in ' + wait + ' seconds.'
        : 'Service busy. Try again in a few seconds.', true);
      return;
    }
    if (!response.ok || response.headers.get('Content-Type')?.split(';')[0] !== 'application/pdf') {
      showStatus('Could not create the PDF. Check the HTML and try again.', true);
      return;
    }

    const nextUrl = URL.createObjectURL(await response.blob());
    if (pdfUrl) URL.revokeObjectURL(pdfUrl);
    pdfUrl = nextUrl;
    preview.src = pdfUrl + '#navpanes=0';
    openPdf.href = pdfUrl;
    download.href = pdfUrl;
    download.download = downloadName;
    preview.hidden = false;
    pdfActions.hidden = false;
    placeholder.hidden = true;
    showStatus('PDF ready.');
  } catch {
    showStatus('Could not download the PDF. Check your connection and try again.', true);
  } finally {
    previewMessage.textContent = 'Your PDF will appear here.';
    setBusy(false);
  }
});

useSource(example);

const renderUrl = new URL(form.dataset.renderUrl, window.location.href).href.replaceAll("'", "%27");
apiCommand.textContent = `curl -fsS -X POST '${renderUrl}' -H "Content-Type: text/html; charset=utf-8" --data-binary "@document.html" -o "document.pdf"`;
apiExample.hidden = false;
copyApiCommand.hidden = false;

document.querySelector('#show-api').addEventListener('click', () => {
  document.querySelector('#api').open = true;
});
copyApiCommand.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(apiCommand.textContent);
    apiStatus.textContent = 'Command copied.';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(apiCommand);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    apiStatus.textContent = 'Command selected. Copy it manually.';
  }
});
