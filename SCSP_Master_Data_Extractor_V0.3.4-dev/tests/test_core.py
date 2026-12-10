import unittest,struct,tempfile,json
from pathlib import Path
from scsp_engine.songs import read_text_tables,song_records
from scsp_engine.codec import decode_asset
from scsp_engine.runway import build_runway
from common.io_utils import write_json

def i(n):return struct.pack('<i',n)
def text(s):return i(-1) if s is None else i(len(s.encode('utf-16-le'))//2)+s.encode('utf-16-le')
def record(rid,g,sid,a,u,flag):
    a=a.encode('ascii');return bytes([6])+struct.pack('<iiiii',rid,g,sid,~len(a),len(a))+a+struct.pack('<iB',u,flag)
class Core(unittest.TestCase):
    def test_locale(self):
        data=i(1)+text('sample')+i(2)+i(1)+text('日本語😀')+i(2)+text(None)
        self.assertEqual(read_text_tables(data),{'sample':{1:'日本語😀',2:None}})
        with self.assertRaises(ValueError):read_text_tables(data+b'\x00')
        with self.assertRaises((ValueError,struct.error)):read_text_tables(data[:-1])
    def test_duplicate(self):
        with self.assertRaises(ValueError):read_text_tables(i(1)+text('x')+i(2)+i(1)+text('x')+i(1)+text('y'))
    def test_song(self):
        code=b'123_Test';data=b'\x17'+struct.pack('<iii',123,~len(code),len(code))+code
        self.assertEqual(song_records(data),{'123_test':123});self.assertEqual(song_records(data[1:]),{})
    def test_codec(self):
        self.assertEqual(decode_asset({'resource_type':0},b'x'),b'x');self.assertEqual(decode_asset({'resource_type':1},b'1234x'),b'x')
        with self.assertRaises(ValueError):decode_asset({'resource_type':1},b'x')
        with self.assertRaises(ValueError):decode_asset({'resource_type':999},b'x')
    def fixture(self):
        codes=['bgm_shinyrunway2025.acb','music_jacket_shinyrunway.png','123_test_runway.acb','music_jacket_123.png']
        index=dict(game_version='synthetic',resource_version='synthetic',entries=[dict(name=n,file='f'+str(j),size=1) for j,n in enumerate(codes)])
        tables={'mlRunway_BgmName':{1:'Runway',2:''},'mlMusic_Name':{123:'Test'}}; data=record(1,899,0,'bgm_ShinyRunway2025',1,1)+record(2,899,123,'123_Test_runway',2,0)
        return index,tables,data,{'123_test':123}
    def test_runway_offset(self):
        idx,t,d,ids=self.fixture();a=build_runway(idx,t,d,ids);b=build_runway(idx,t,b'x'*17+d+b'trailer',ids)
        self.assertEqual(a['records'],b['records']);self.assertEqual(b['record_offset'],17);self.assertEqual(b['record_end'],17+len(d))
    def test_runway_ambiguous_truncated(self):
        idx,t,d,ids=self.fixture()
        for data in (d+d,d[:-1]):
            with self.assertRaises(ValueError):build_runway(idx,t,data,ids)
        idx['entries'].append(idx['entries'][0])
        with self.assertRaises(ValueError):build_runway(idx,t,d,ids)
    def test_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.json';write_json(p,{'x':'日'});self.assertEqual(json.loads(p.read_text()),{'x':'日'})
if __name__=='__main__':unittest.main()
