"""Optional interoperability test against an unpacked unmodified LRE V0.3.2 source tree.
Run from Master root: python validation/headwear_downstream.py /path/to/LRE
Requires Pillow; no dependency added to production Master app.
"""
import sys,unittest,tempfile,json,sqlite3,hashlib,io
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
source=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(root),str(root/'tests'),str(source/'source')]
from test_headwear_icons import fixture,head,V
from scsp_engine.wardrobe_contract import add_wardrobe_evidence
from scsp_engine.viewer_export import candidate_catalog
from scsp_lre.catalog_db import build
from scsp_lre.integration import cover_info
from scsp_lre.outfit import set_cover
from scsp_lre.set_preview import compose
from PIL import Image
class Downstream(unittest.TestCase):
    def setUp(self):self.i,self.c,self.w,self.r=fixture()
    def test_downstream_real_contract_and_cover(self):
        _,_,old,_=fixture(legacy=True);add_wardrobe_evidence(old,index=self.i);add_wardrobe_evidence(self.w,index=self.i)
        self.assertEqual(candidate_catalog(self.c,old,self.i),candidate_catalog(self.c,self.w,self.i))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);ip=p/'index.json';ip.write_text(json.dumps(self.i));m=dict(schemaVersion='v030-1',gameVersion='2.20.0',resourceVersion=V,index_sha256=hashlib.sha256(ip.read_bytes()).hexdigest(),schema_compatibility={'result':'PASS'},wardrobe_association_schema=self.w['association_schema'])
            for n,w in [('old',old),('new',self.w)]:
                dr=p/n;dr.mkdir()
                for name,obj in [('character-data',self.c),('wardrobe-data',w),('export-manifest',m)]: (dr/(name+'.json')).write_text(json.dumps(obj),encoding='utf-8')
                build(ip,dr,p/(n+'.db'))
            results=[]
            for n in ('old','new'):
                with closing(sqlite3.connect(p/(n+'.db'))) as db:
                    e,info=cover_info(db,'wardrobe',head(self.w));self.assertEqual(bool(e),n=='new')
                    s=self.w['sets'][0];e,info=cover_info(db,'set',s);desc,_=set_cover(db,s,e,info);results.append(desc);self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
            self.assertEqual(sum(e is None for e in results[0]['parts']),1);self.assertEqual(sum(e is None for e in results[1]['parts']),0)
            class Cache:
                def get(self,root,e):
                    b=io.BytesIO();Image.new('RGBA',(28,28),'#e4b658').save(b,format='PNG');return b.getvalue()
            self.assertNotEqual(compose(None,results[0],Cache()).tobytes(),compose(None,results[1],Cache()).tobytes())
if __name__=='__main__':unittest.main(verbosity=2)
