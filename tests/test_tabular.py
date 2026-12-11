import unittest
from pathlib import Path

from mdviewer.renderer import can_view_path, render_document


class TablePreviewTests(unittest.TestCase):
    def test_csv_quotes_and_multiline_fields_stay_literal(self):
        source = '\ufeffName,Notes,Value\r\n"Last, First","line 1\r\nline ""2""",001\r\n'
        source += 'Second,<img src=x onerror=alert(1)>,=SUM(A1)\r\n'
        doc = render_document(source, Path('records.CSV'), 'dark')
        self.assertIn('<thead><tr><th scope="col">Name</th>', doc.html)
        self.assertIn('<td>Last, First</td><td>line 1\r\nline &quot;2&quot;</td><td>001</td>', doc.html)
        self.assertIn('<td>&lt;img src=x onerror=alert(1)&gt;</td><td>=SUM(A1)</td>', doc.html)
        self.assertNotIn('<img src=x', doc.html)
        self.assertIn('data-theme="dark"', doc.html)
        self.assertEqual(doc.info, {'Type': 'CSV', 'Rows': '2', 'Columns': '3'})
        self.assertEqual(doc.headings, [])

    def test_tsv_preserves_blanks_and_extra_columns(self):
        doc = render_document('Key\tNote\nfirst\t"a\tb"\tExtra\n\nsecond\t\nshort\n', Path('records.tsv'))
        self.assertIn('<th scope="col">Note</th><th scope="col"></th>', doc.html)
        self.assertIn('<td>first</td><td>a\tb</td><td>Extra</td>', doc.html)
        self.assertIn('<tr><td>second</td><td></td></tr><tr><td>short</td></tr>', doc.html)
        self.assertEqual(doc.info, {'Type': 'TSV', 'Rows': '3', 'Columns': '3'})
        self.assertTrue(can_view_path(Path('records.CSV')))
        self.assertTrue(can_view_path(Path('records.TSV')))

    def test_empty_and_header_only_files(self):
        empty = render_document('\n', Path('empty.csv'))
        self.assertIn('No records to display.', empty.html)
        self.assertEqual(empty.info, {'Type': 'CSV', 'Rows': '0', 'Columns': '0'})
        header_only = render_document('ID,Name', Path('header.csv'))
        self.assertIn('<tbody></tbody>', header_only.html)
        self.assertEqual(header_only.info, {'Type': 'CSV', 'Rows': '0', 'Columns': '2'})

    def test_malformed_input_reports_its_line(self):
        with self.assertRaisesRegex(ValueError, 'Cannot read CSV near line 2'):
            render_document('Name,Note\nentry,"unclosed', Path('broken.csv'))
