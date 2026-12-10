"""Compare genuine V0.3.3 run with V0.3.2 Windows output and the original unit research ZIP."""
import argparse,csv,json,zipfile,hashlib
from pathlib import Path
from collections import Counter

def load(p,n):return json.loads((p/n).read_bytes())
def subset(old,new):
    if isinstance(old,dict):return isinstance(new,dict) and all(k in new and subset(v,new[k]) for k,v in old.items())
    if isinstance(old,list):return isinstance(new,list) and len(old)==len(new) and all(subset(a,b) for a,b in zip(old,new))
    return old==new

def verify(old,new,bundle):
    assert len(list(new.iterdir()))==15
    for n in ('master-tables.json','master-schema.json','localize-tables.json','song-names.json','song-identities.json','runway_mapping.json'):
        assert load(old,n)==load(new,n),n
    with (old/'runway_mapping.csv').open(encoding='utf-8-sig',newline='') as a,(new/'runway_mapping.csv').open(encoding='utf-8-sig',newline='') as b:assert list(csv.reader(a))==list(csv.reader(b))
    for n in ('wardrobe-data.json','viewer-catalog-candidates.json','unresolved.json'):assert subset(load(old,n),load(new,n)),n
    c=load(new,'character-data.json'); orig=load(old,'character-data.json'); assert subset({k:v for k,v in orig.items() if k not in ('formations','formations_status')},c)
    w=load(new,'wardrobe-data.json'); t=load(new,'localize-tables.json'); r=load(new,'extraction-report.json'); v=load(new,'viewer-catalog-candidates.json'); assert not v['runtimeReady']
    names=Counter();lens=0
    for a in w['records']:
        if 'localized_name' in a:
            s=a['localized_name_source'];assert t[s['table']][str(s['id'])]==a['localized_name'];names[a['group']]+=1
        if a.get('semantic_class')=='contact_lens_item':assert 'カラコン(' in a['localized_name'] and a['mapping_status']=='unresolved';lens+=1
    assert names=={'dress':3393,'hair':4059,'accessory':3461} and lens==140
    assert len(load(new,'unresolved.json'))==141
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None
        report=next(n for n in z.namelist() if n.endswith('/unit-research-report.json'));prefix=report.removesuffix('unit-research-report.json'); ur=json.loads(z.read(report))
        for x in ur['records']:
            raw=z.read(prefix+'raw/'+x['file']);dec=z.read(prefix+'decoded/'+x['name']);assert hashlib.sha256(raw).hexdigest()==x['raw_sha256'] and hashlib.sha256(dec).hexdigest()==x['decoded_sha256'];m=json.loads(dec)['unitIdolData']
            if x['scope']=='song':
                f=c['formations'][x['name'].removesuffix('_unit.json')]; assert f['source']==x['id'] and f['source_sha256']==x['decoded_sha256']; assert [y['raw_member'] for y in f['members']]==m and [y['position'] for y in f['members']]==list(range(1,len(m)+1));assert not f['runtime_verified']
            else: assert c['npc_unit_evidence'][x['name']]['unitIdolData']==m==[]
    a=r['formation_evidence'];assert len(c['formations'])==119 and a['counts']=={'members':402,'dress_unique':402,'hair_multiple':364,'set_unique':392,'hair_models_unique':402,'set_accessories_exact_order':181,'accessory_unique':769,'set_accessories_same_multiset':177,'set_accessories_different':34,'accessory_none':25,'set_none':10,'hair_unique':38,'unmatched_accessory_index_hit':1};assert a['position_example_comparison']=={'same_multiset_different_order':32}
    assert r['master_tables']==183 and r['master_records']==106708 and r['status']=='PASS_STRUCTURAL_SAMPLE'
    print('PASS 15 files, old core JSON/CSV equal, old wardrobe/catalog/profile/unresolved fields preserved; 10913 names, 140 lens semantics, 119 configurations/402 raw members, 3 NPC empty arrays, counts, candidate-only scope.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--old',required=True,type=Path);p.add_argument('--new',required=True,type=Path);p.add_argument('--bundle',required=True,type=Path);a=p.parse_args();verify(a.old,a.new,a.bundle)
