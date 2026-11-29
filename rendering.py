from math import ceil, isfinite

from weasyprint import CSS, HTML
from weasyprint.css import find_stylesheets
from weasyprint.css.counters import CounterStyle
from weasyprint.text.fonts import FontConfiguration
from weasyprint.urls import URLFetcher


class LayoutError(Exception):
    pass


def _right_edge(root):
    right = 0
    boxes = [root]
    while boxes:
        box = boxes.pop()
        right = max(right, box.border_box_x() + box.border_width())
        if box.style['overflow'] not in ('hidden', 'scroll', 'auto'):
            boxes.extend(box.all_children())
    return right


def _has_author_page_rules(html, font_config):
    # Reuse the pinned renderer's parsing, including the print media filter
    # and stylesheets imported through the restricted URL fetcher.
    rules = []
    for _ in find_stylesheets(
        html.wrapper_element, html.media_type, html.url_fetcher, html.base_url,
        font_config, CounterStyle(), {}, rules, [],
    ):
        if rules:
            return True
    return False


def render_pdf(source):
    fetcher = URLFetcher(allowed_protocols=('data',))
    html = HTML(string=source, url_fetcher=fetcher)
    font_config = FontConfiguration()
    cache = {}
    document = html.render(font_config=font_config, cache=cache)

    # Preserve ordinary pagination and author-selected paper settings.
    # The box tree is internal to the WeasyPrint version pinned in requirements.
    measurements = [
        (page, _right_edge(page._page_box.children[0]))
        for page in document.pages if page._page_box.children
    ]
    if not any(right > page.width + 1 for page, right in measurements):
        return document.write_pdf()
    if _has_author_page_rules(html, font_config):
        return document.write_pdf()

    paper = document.pages[0]
    paper_width, paper_height = paper.width, paper.height
    width = max(
        right - page._page_box.content_box_x() for page, right in measurements
    )
    # Widen the layout before paginating, then scale the entire PDF back to its
    # original paper dimensions. Recheck width because flex items can reflow.
    for _ in range(3):
        if not isfinite(width) or width > paper_width * 8:
            break
        width = ceil(width)
        height = width * paper_height / paper_width
        page_size = CSS(string=f'@page {{ size: {width}px {height}px; margin: 0; }}')
        document = html.render(
            stylesheets=[page_size], font_config=font_config, cache=cache,
        )
        measured_width = max(
            _right_edge(page._page_box.children[0])
            for page in document.pages if page._page_box.children
        )
        if measured_width <= width + 1:
            return document.write_pdf(zoom=paper_width / width)
        width = measured_width

    raise LayoutError('The document is too wide to fit. Specify a page size with @page.')
