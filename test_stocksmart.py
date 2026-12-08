import unittest, tempfile, csv
from pathlib import Path
from stocksmart import Store
class Tests(unittest.TestCase):
    def setUp(self):
        self.s=Store(':memory:'); self.s.seed()
    def tearDown(self): self.s.db.close()
    def test_sale(self):
        self.s.move('P101','Sale',4); self.assertEqual(self.s.products()[0][2],20); self.assertEqual(len(self.s.history()),1)
    def test_shipment_clears_alert(self):
        self.s.move('P102','Shipment',45); self.assertNotIn('P102',[r[0] for r in self.s.reorders()])
    def test_insufficient_stock(self):
        before=self.s.products(); self.assertRaises(ValueError,self.s.move,'P102','Sale',6); self.assertEqual(before,self.s.products()); self.assertEqual(self.s.history(),[])
    def test_invalid_target(self): self.assertRaises(ValueError,self.s.save,'X','Item',1,100,10,5)
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'report.csv'; self.s.export(p)
            with p.open() as f: rows=list(csv.DictReader(f))
            self.assertEqual(rows[1]['Recommended order'],'45')
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.db'; s=Store(p); s.seed(); s.move('P101','Sale',4); s.db.close(); s=Store(p); s.seed(); self.assertEqual(s.products()[0][2],20); s.db.close()
if __name__=='__main__': unittest.main()
