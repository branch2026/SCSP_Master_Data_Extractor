"""Cross-resource real-data regression. Inputs: old handoff dir, new index, new raw files, fresh work dir.
Root mutation is a negative control, not a real game sample. No history JSON used as production input.
"""
import hashlib,json,sys,struct,zipfile
from pathlib import Path
from unittest.mock import patch
from scsp_engine import pipeline
from scsp_engine.codec import decode_asset
from scsp_engine.master_parser import parse_all,read_schema,reencode_check

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(base,idx,master,locale,work):
    base,work=Path(base),Path(work);work.mkdir(parents=True,exist_ok=False)
    oldidx=base/'01_原始游戏数据/scsp-index.json'
    with zipfile.ZipFile(base/'01_原始游戏数据/master-raw.zip') as z:
        for n in ('masterdata.bytes','localizetext.bytes'):(work/n).write_bytes(z.read(n))
    _,_,_,old=pipeline.extract(oldidx,work/'masterdata.bytes',work/'localizetext.bytes',work/'old')
    _,_,_,new=pipeline.extract(idx,master,locale,work/'new')
    _,_,_,again=pipeline.extract(idx,master,locale,work/'repeat',log=lambda _:None)
    names=['master-tables.json','master-schema.json','character-data.json','wardrobe-data.json','viewer-catalog-candidates.json','coverage.json','unresolved.json','export-manifest.json','song-names.json','song-identities.json','runway_mapping.json','runway_mapping.csv','localize-tables.json']
    checks={'old_sample':old['master_status']=='PASS_STRUCTURAL_SAMPLE' and old['master_records']==106258,'new_sample':new['master_status']=='PASS_STRUCTURAL_SAMPLE' and new['master_records']==106708 and new['master_bytes']==4033403,'repeat':all(sha(work/'new'/n)==sha(work/'repeat'/n) for n in names)}
    for p,idxp,mp,r in [(work/'old',oldidx,work/'masterdata.bytes',old),(work/'new',idx,master,new)]:
        index=load(idxp);e=next(x for x in index['entries'] if x['id']=='root/raw/masterdata.bytes');b=decode_asset(e,Path(mp).read_bytes());t=load(p/'master-tables.json');c=load(p/'character-data.json');w=load(p/'wardrobe-data.json');v=load(p/'viewer-catalog-candidates.json');cv=load(p/'coverage.json'); checks[p.name+'_roundtrip']=reencode_check(b,read_schema(),t)==hashlib.sha256(b).hexdigest() and cv['consumed_bytes']==len(b) and len(t)==183
        checks[p.name+'_versions']=c['resource_version']==w['resource_version']==v['resourceVersion']==index['resource_version'] and v['runtimeReady'] is False
        by={x['id']:x for x in index['entries']};checks[p.name+'_models']=all(all(by[m['id']][k]==m[k] for k in ('name','size','type','file')) for row in w['records'] for m in row['models'])
        checks[p.name+'_set_owners']=all(s['ownership_match'] for s in w['sets'])
        if p.name=='new':
            for key,mut in [('truncated',b[:-1]),('root_header',b'\x00'+b[1:]),('record_header',b[:5]+b'\xff'+b[6:]),('trailing',b+b'\0')]:
                try:parse_all(mut,read_schema());checks[key]=False
                except (ValueError,struct.error,IndexError):checks[key]=True
    def mutate(entry,raw):
        b=decode_asset(entry,raw);return b'\x00'+b[1:] if entry['id']=='root/raw/masterdata.bytes' else b
    with patch('scsp_engine.pipeline.decode_asset',side_effect=mutate):
        _,_,_,fallback=pipeline.extract(idx,master,locale,work/'fallback',log=lambda _:None)
    checks['fallback']=fallback['master_status']=='SCHEMA_VALIDATION_FAILED' and fallback['status']=='PASS_LIMITED_SCOPE' and bool(fallback.get('master_error')) and not any((work/'fallback'/n).exists() for n in pipeline.MASTER_OUTPUTS) and (work/'fallback'/'song-names.json').exists()
    try:pipeline.extract(oldidx,master,locale,work/'mixed',log=lambda _:None);checks['mixed_rejected']=False
    except ValueError:checks['mixed_rejected']=not (work/'mixed').exists()
    result={'passed':all(checks.values()),'checks':checks,'old_report':old,'new_report':new,'fallback_error':fallback.get('master_error')}
    (work/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(checks);return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main(*sys.argv[1:]))
