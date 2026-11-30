from math import ceil, isfinite
from xml.parsers import expat

from weasyprint import CSS, HTML
from weasyprint.css import find_stylesheets
from weasyprint.css.counters import CounterStyle
from weasyprint.text.fonts import FontConfiguration
from weasyprint.urls import FatalURLFetchingError, URLFetcher, URLFetcherResponse


class LayoutError(Exception):
    pass


class UnsafeXmlError(ValueError):
    pass


class _ForbiddenDtd(FatalURLFetchingError):
    pass


class _XmlRootReached(Exception):
    pass


_XML_DTD_MESSAGE = 'Embedded XML resources must not contain a DTD.'


def _reject_dtd(*_):
    raise _ForbiddenDtd


def _stop_at_xml_root(*_):
    raise _XmlRootReached


class _RenderURLFetcher(URLFetcher):
    def __init__(self):
        super().__init__(allowed_protocols=('data',))
        self.blocked_dtd = False

    def fetch(self, url, headers=None):
        response = super().fetch(url, headers)
        try:
            data = response.read()
        finally:
            response.close()

        # WeasyPrint can try XML parsing even for images with a different MIME
        # type. Check the decoded bytes before the renderer can consume them.
        parser = expat.ParserCreate()
        parser.StartDoctypeDeclHandler = _reject_dtd
        parser.StartElementHandler = _stop_at_xml_root
        try:
            parser.Parse(data, True)
        except _ForbiddenDtd:
            self.blocked_dtd = True
            raise
        except (_XmlRootReached, expat.ExpatError):
            # XML declarations precede the root. Non-XML assets can be passed
            # through once the parser has ruled out a well-formed prolog.
            pass
        return URLFetcherResponse(response.url, data, response.headers, response.status)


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
    fetcher = _RenderURLFetcher()
    try:
        pdf = _render_pdf(HTML(string=source, url_fetcher=fetcher))
    except _ForbiddenDtd:
        raise UnsafeXmlError(_XML_DTD_MESSAGE) from None

    # Drawing an SVG can catch errors from images nested inside that SVG.
    if fetcher.blocked_dtd:
        raise UnsafeXmlError(_XML_DTD_MESSAGE)
    return pdf


def _render_pdf(html):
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
