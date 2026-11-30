import base64
import logging
import unittest
from unittest.mock import patch
from urllib.parse import quote_from_bytes

from app import app


SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20"/></svg>'
DTD_ERROR = 'Embedded XML resources must not contain a DTD.'


def svg_image(svg, encoding='utf-8'):
    data = base64.b64encode(svg.encode(encoding)).decode('ascii')
    return f'<img src="data:image/svg+xml;base64,{data}">'


class XmlPolicyTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def render(self, source):
        return self.client.post('/render', data=source, content_type='text/html; charset=utf-8')

    def assert_dtd_rejected(self, html):
        response = self.render(html)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json, {'error': DTD_ERROR})

    def test_html_doctype_and_svg_comments_are_allowed(self):
        svg = SVG.replace('<rect', '<!-- <!DOCTYPE svg> --><rect')
        response = self.render('<!doctype html><p>Fish &amp; chips</p>' + svg_image(svg))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/pdf')

    def test_dtd_is_rejected_with_generic_mime_type(self):
        data = quote_from_bytes(('<!DOCTYPE svg>' + SVG).encode(), safe='')
        self.assert_dtd_rejected(f'<img src="data:application/octet-stream,{data}">')

    def test_utf16_dtd_is_rejected(self):
        svg = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE svg>' + SVG
        self.assert_dtd_rejected(svg_image(svg, 'utf-16'))

    def test_dtd_in_a_nested_svg_is_rejected(self):
        data = base64.b64encode(('<!DOCTYPE svg>' + SVG).encode()).decode('ascii')
        image = f'<image href="data:image/svg+xml;base64,{data}" width="20" height="20"/>'
        nested = SVG.replace('<rect width="20" height="20"/>', image)
        with patch.object(logging.getLogger('weasyprint'), 'disabled', True):
            self.assert_dtd_rejected(svg_image(nested))


if __name__ == '__main__':
    unittest.main()
