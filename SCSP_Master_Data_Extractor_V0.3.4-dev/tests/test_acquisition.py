import hashlib, io, json, struct, tempfile, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch
import lz4.frame
from scsp_engine.codec import crypt, real_name
from scsp_engine.acquisition import acquire, load_plan, NAMES, CDN, fetch

class Response(io.BytesIO):
    def getcode(self):return 200
    def read(self,n=-1):raise AssertionError('must prefer read1')
    def read1(self,n=-1):return super().read(n)
class FakeTransport:
    def __init__(self,data):self.data=data;self.urls=[];self.closed=False
    def open(self,url,timeout=20):self.urls.append(url);return Response(self.data[url.rsplit('/',1)[-1]])
    def close(self):self.closed=True
class BrokenResponse(Response):
    def read1(self,n=-1):
        if self.tell():raise FileNotFoundError(2,'No such file or directory')
        return super().read1(5)
class ReadOnlyResponse:
    def __init__(self,data):self.buffer=io.BytesIO(data)
    def getcode(self):return 200
    def read(self,n):return self.buffer.read(n)
    def __enter__(self):return self
    def __exit__(self,*args):self.buffer.close()

class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.index=self.root/'index.json';self.dest=self.root/'result';self.data={};self.entries=[]
        for i,n in enumerate(NAMES):
            compressed=lz4.frame.compress(('data '+n).encode());e=dict(id='root/raw/'+n,name=n,resource_type=66,size=len(compressed),checksum=i+1,seed=i+10,label_crc=i+2);e['file']=real_name(e);raw=crypt(compressed,struct.pack('>QQQ',e['seed'],e['label_crc'],e['size']));e['sha256']=hashlib.sha256(raw).hexdigest();self.entries.append(e);self.data[e['file']]=raw
        self.save()
    def save(self):self.index.write_text(json.dumps(dict(schema=1,game_version='test',resource_version='test',entries=self.entries)))
    def run_acq(self,t=None,**kw):
        return acquire(self.index,self.dest,log=lambda _:None,transport_factory=lambda _:t or FakeTransport(self.data),**kw)
    def download(self,e,t,log=lambda _:None,progress=lambda *v:None,sleep=lambda _:None):return fetch(e,t,progress,log,sleep=sleep)
    def clean(self):self.assertFalse(list(self.root.glob('.scsp-acq-*')));self.assertFalse(list(self.root.rglob('*.part')))
    def test_cdn_mock(self):
        t=FakeTransport(self.data);events=[];r=self.run_acq(t,progress=lambda *v:events.append(v));self.assertEqual(t.urls,[f'{CDN}/{e["file"][:2]}/{e["file"]}' for e in self.entries]);self.assertTrue(t.closed);self.assertEqual(len(r['files']),2);self.assertEqual(r['status'],'PASS_RAW_ACQUISITION');self.assertEqual(r['index_sha256'],hashlib.sha256(self.index.read_bytes()).hexdigest());self.assertTrue(all((self.dest/e['name']).read_bytes()==self.data[e['file']] for e in self.entries));self.assertEqual(events[-1][0],sum(e['size'] for e in self.entries));self.assertTrue(any(v[-1]>0 for v in events));self.clean()
    def test_memory_only_before_publish(self):
        events=[]
        def cb(*v):
            self.assertFalse(self.dest.exists())
            self.assertEqual(list(self.root.iterdir()),[self.index])
            events.append(v)
        self.run_acq(progress=cb)
        self.assertTrue(events)
        self.clean()
    def test_duplicate(self):
        self.entries.append(self.entries[0]);self.save();self.assertRaises(ValueError,load_plan,self.index)
    def test_wrong_key(self):
        self.entries[0]['file']='A'*26;self.save();self.assertRaises(ValueError,load_plan,self.index)
    def test_wrong_hash(self):
        self.entries[1]['sha256']='0'*64;self.save();self.assertRaises(ValueError,self.run_acq);self.assertFalse(self.dest.exists());self.clean()
    def test_corrupt_same_size_no_hash(self):
        e=self.entries[1];e.pop('sha256');self.save();self.data[e['file']]=b'\0'*e['size'];self.assertRaises(Exception,self.run_acq);self.assertFalse(self.dest.exists());self.clean()
    def test_existing_no_overwrite(self):
        self.dest.mkdir();p=self.dest/NAMES[0];p.write_bytes(b'keep');t=FakeTransport(self.data);self.assertRaises(ValueError,self.run_acq,t);self.assertEqual(p.read_bytes(),b'keep');self.assertFalse(t.urls);self.clean()
    def test_game_overlap(self):
        with patch('scsp_engine.acquisition.GAME_ROOT',self.root/'game'):
            self.dest=self.root/'game'/'new';self.assertRaises(ValueError,self.run_acq)
    def test_cdn_oversize(self):
        e=self.entries[0];t=FakeTransport({e['file']:b'x'*(e['size']+1)});self.assertRaises(ValueError,self.download,e,t);self.clean()
    def test_retry_and_403(self):
        e=self.entries[0];t=FakeTransport(self.data);logs=[]
        with patch.object(t,'open',side_effect=[urllib.error.HTTPError('x',503,'busy',{},None),Response(self.data[e['file']])]) as op:
            p,r=self.download(e,t,log=logs.append);self.assertEqual(p,self.data[e['file']]);self.assertEqual(op.call_count,2);self.assertTrue(any('HTTP 503' in x for x in logs));self.clean()
        with patch.object(t,'open',side_effect=urllib.error.HTTPError('x',403,'denied',{},None)) as op:
            self.assertRaises(ValueError,self.download,e,t);self.assertEqual(op.call_count,1);self.clean()
    def test_ssl_style_file_not_found_retry(self):
        e=self.entries[0];raw=self.data[e['file']];t=FakeTransport(self.data);logs=[];events=[]
        with patch.object(t,'open',side_effect=[BrokenResponse(raw),Response(raw)]) as op:
            p,r=self.download(e,t,log=logs.append,progress=lambda *v:events.append(v));self.assertEqual(p,raw);self.assertEqual(op.call_count,2);self.assertTrue(t.closed);self.assertTrue(any('FileNotFoundError' in x and '5/' in x for x in logs));self.assertIn((0,0,'重试等待'),events);self.clean()
    def test_short_body_retry(self):
        e=self.entries[0];raw=self.data[e['file']];t=FakeTransport(self.data)
        with patch.object(t,'open',side_effect=[Response(raw[:-1]),Response(raw)]) as op:
            p,_=self.download(e,t);self.assertEqual(p,raw);self.assertEqual(op.call_count,2);self.clean()
    def test_read_fallback(self):
        e=self.entries[0];raw=self.data[e['file']];t=FakeTransport(self.data)
        with patch.object(t,'open',return_value=ReadOnlyResponse(raw)):
            p,_=self.download(e,t);self.assertEqual(p,raw);self.clean()
    def test_retry_after_long_wait(self):
        e=self.entries[0];t=FakeTransport(self.data)
        with patch.object(t,'open',side_effect=urllib.error.HTTPError('x',429,'busy',{'Retry-After':'120'},None)) as op:
            self.assertRaises(ValueError,self.download,e,t);self.assertEqual(op.call_count,1);self.clean()
    def test_second_failure_no_publish(self):
        a,b=self.entries;t=FakeTransport(self.data);events=[]
        with patch.object(t,'open',side_effect=[Response(self.data[a['file']]),urllib.error.HTTPError('x',403,'denied',{},None)]):
            self.assertRaises(ValueError,self.run_acq,t,progress=lambda *v:events.append(v))
        self.assertFalse(self.dest.exists());self.assertTrue(t.closed);self.assertEqual(events[-1][3],'获取失败');self.clean()
    def test_three_network_failures(self):
        e=self.entries[0];t=FakeTransport(self.data);logs=[];raw=self.data[e['file']]
        with patch.object(t,'open',side_effect=[BrokenResponse(raw) for _ in range(3)]) as op:
            self.assertRaises(FileNotFoundError,self.download,e,t,log=logs.append);self.assertEqual(op.call_count,3);self.assertEqual(sum('FileNotFoundError' in s for s in logs),3);self.clean()
    def test_index_changed_no_publish(self):
        t=FakeTransport(self.data)
        def cb(*v):
            if v[2]==NAMES[1] and v[3]=='校验通过（待保存）':self.index.write_text('{}')
        self.assertRaises(ValueError,self.run_acq,t,progress=cb);self.assertFalse(self.dest.exists());self.clean()
