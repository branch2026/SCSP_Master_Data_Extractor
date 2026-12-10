import unittest
from common.table_view import sort_rows, search_key
from common.report_view import format_report

class CommonTests(unittest.TestCase):
    def test_numeric_sort(self):
        rows=[{'id':10},{'id':2},{'id':None},{'id':1}]
        self.assertEqual([r['id'] for r in sort_rows(rows,'id')],[1,2,10,None])
        self.assertEqual([r['id'] for r in sort_rows(rows,'id',True)],[10,2,1,None])
    def test_text_sort(self):
        self.assertEqual([r['v'] for r in sort_rows([{'v':'b'},{'v':'A'}],'v')],['A','b'])
    def test_nbsp_search(self):
        self.assertEqual(search_key("Ambitious\u00a0Eve"),search_key("ambitious eve"))
    def test_partial_report(self):
        text=format_report({'status':'WARNING_PARTIAL','runway_error':'unsupported','localized_songs':192})
        self.assertIn('WARNING_PARTIAL',text);self.assertIn('unsupported',text);self.assertIn('未解析',text)
