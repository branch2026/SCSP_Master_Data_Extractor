import argparse,copy,json,zipfile,hashlib,sys
from collections import Counter,defaultdict
from pathlib import Path
from scsp_engine.headwear_icons import enrich_headwear_icons,FIELDS

def load(p):return json.loads(Path(p).read_bytes())
def analyze(w,i):
    old=copy.deepcopy(w);heads=[r for r in w['records'] if r.get('derived_from')=='hairstyle_headwear']
    original={r['id']:(r.get('icon'),r.get('icon_hash')) for r in heads}
    # Legacy files are evidence only: remove old inherited fields to simulate V0.3.3 gap.
    for r in heads:
        for k in FIELDS:r.pop(k,None)
    before=copy.deepcopy(w)
    result=enrich_headwear_icons(w,i)
    assert enrich_headwear_icons(w,i)==result
    for a,b in zip(before['records'],w['records']):
        assert a=={k:v for k,v in b.items() if k not in FIELDS} if b.get('derived_from')=='hairstyle_headwear' else a==b
    assert before['sets']==w['sets'] and before['counts']==w['counts']
    counts=result['counts'];counts.update(headwear=len(heads),records=len(w['records']),sets=len(w['sets']),index=len(i['entries']),original_proxy_matches=sum((r.get('icon'),r.get('icon_hash'))==original[r['id']] for r in heads),affected_sets=sum(any(str(p['id']).startswith('headwear-') for p in s['parts']) for s in w['sets']))
    return dict(resource_version=w['resource_version'],counts=counts,details=result['details'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--old-index',required=True);p.add_argument('--old-wardrobe',required=True);p.add_argument('--distribution',required=True);p.add_argument('--master-source',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    out=[]
    w=load(a.old_wardrobe);i=load(a.old_index);out.append(analyze(w,i));del w,i
    with zipfile.ZipFile(a.distribution) as z:
        w=json.loads(z.read('SCSPDownloader/wardrobe-data.json'));i=json.loads(z.read('SCSPDownloader/official-current-index.json'));out.append(analyze(w,i))
    # 20006600 evidence is from archived prior decoded-master research, not fresh raw decoding.
    with zipfile.ZipFile(a.master_source) as z:
        import io
        n=next(x for x in z.namelist() if x.endswith('/SCSP_Master_Data_Research_V0.3.3-dev.zip'))
        with zipfile.ZipFile(io.BytesIO(z.read(n))) as r:
            h=json.loads(r.read(next(x for x in r.namelist() if x.endswith('/hair-variant-evidence.json'))))['hair'];s=json.loads(r.read(next(x for x in r.namelist() if x.endswith('/summary.json'))))
    refs=defaultdict(list)
    for hair in h:
        for rid in dict.fromkeys(filter(None,hair['hair_accessory_resource_ids'])):refs[(f"{hair['character']:02d}",rid)].append(hair['id'])
    legacy_refs={(r['character'],r['resource']):r['source_hair_ids'] for r in w['records'] if r.get('derived_from')=='hairstyle_headwear'}
    evidence=dict(resource_version=s['resource_version'],hair_records=len(h),derived_headwear=len(refs),hair_headwear_links=sum(map(len,refs.values())),shared_headwear=sum(len(x)>1 for x in refs.values()),comparison_version=w['resource_version'],same_identity_count=len(refs.keys()&legacy_refs.keys()),same_source_hair_sets=sum(set(v)==set(legacy_refs.get(k,[])) for k,v in refs.items()),note='Archived 20006600 relationship evidence; comparison to 20006650 is cross-version only, not a same-version icon validation.')
    data={'legacy_simulation':out,'archived_evidence':evidence,'limits':'No raw masterdata.bytes or full 20006600 index; no Windows cache images. Historical JSON is test material only.'}
    Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'legacy_simulation':[{'resource_version':r['resource_version'],'counts':r['counts']} for r in out],'archived_evidence':evidence},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
