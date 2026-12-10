"""Real-data verification, after independent CLI/GUI extraction. No historical JSON used in generation."""
import hashlib,json,sys,struct
from pathlib import Path
from scsp_engine.codec import decode_asset
from scsp_engine.master_parser import parse_all,read_schema,reencode_check
from scsp_engine.pipeline import extract

def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def hashfile(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(index_path,master_path,locale_path,old_index,one,two,report_path):
    one,two=Path(one),Path(two); index=load(index_path); e=next(x for x in index['entries'] if x['id']=='root/raw/masterdata.bytes'); b=decode_asset(e,Path(master_path).read_bytes()); schema=read_schema(); t=load(one/'master-tables.json'); c=load(one/'character-data.json'); w=load(one/'wardrobe-data.json'); v=load(one/'viewer-catalog-candidates.json'); cov=load(one/'coverage.json')
    names=['master-tables.json','master-schema.json','character-data.json','wardrobe-data.json','coverage.json','unresolved.json','export-manifest.json','viewer-catalog-candidates.json','song-names.json','song-identities.json','runway_mapping.json','runway_mapping.csv','localize-tables.json']
    checks={'deterministic_outputs':{n:hashfile(one/n)==hashfile(two/n) for n in names},'roundtrip_sha256_matches':reencode_check(b,schema,t)==hashlib.sha256(b).hexdigest(),'continuous_coverage':cov['consumed_bytes']==len(b)==4016657 and len(t)==183 and sum(x['count'] for x in t.values())==106258,'versions_match':c['resource_version']==w['resource_version']==v['resourceVersion']==index['resource_version'],'no_runtime_ready_claim':v['runtimeReady'] is False,'same_version_candidates':True}
    by={x['id']:x for x in index['entries']}; refs={(x['group'],str(x['id']),x['character']):x for x in w['records']}; checks['same_version_candidates']=all(all(by[m['id']][k]==m[k] for k in ('name','size','type','file')) for x in w['records'] for m in x['models']);checks['all_parts_resolved_to_records']=all((x['group'],str(x['id']),s['character']) in refs for s in w['sets'] for x in s['parts']);checks['all_sample_counts']=len(v['samples'])==len(w['sets'])==3260 and len(w['records'])==13127 and len(c['profiles'])==42
    checks['four_sample_legacy_base_and_index_candidates']={str(s['id']):all(bool(refs[(x['group'],str(x['id']),s['character'])]['models']) and (x['group']!='hair' or any(m['name'].endswith('_00000.prefab') for m in refs[(x['group'],str(x['id']),s['character'])]['models'])) for x in s['parts']) for s in w['sets'] if s['id'] in (1001,1002,2001,3001)}
    checks['negative']={}
    for n,mut in [('truncated',b[:-1]),('root_header',b'\x00'+b[1:]),('record_header',b[:5]+b'\xff'+b[6:]),('trailing',b+b'\0')]:
        try:parse_all(mut,schema);checks['negative'][n]=False
        except (ValueError,UnicodeError,struct.error,IndexError):checks['negative'][n]=True
    wrong=Path(report_path).parent/'wrong-version-output'
    try:extract(old_index,master_path,locale_path,wrong,log=lambda _:None);checks['negative']['wrong_version']=False
    except ValueError:checks['negative']['wrong_version']=not wrong.exists()
    checks['unresolved_preserved']=len(load(one/'unresolved.json'))==141 and cov['model_candidates']['accessory']['unresolved']==140
    def passed(x):return all(passed(y) for y in x.values()) if isinstance(x,dict) else x is True
    report={'passed':passed(checks),'checks':checks,'scope':'real 20006550, two independent extraction runs, old index negative control; no Unity/Windows runtime or CDN live validation'}
    Path(report_path).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main(*sys.argv[1:]))
