"""20006600 end-to-end regression against Windows V0.3.1 output; historical JSON is comparison only."""
import json,hashlib,zipfile,sys,csv,io
from pathlib import Path
from collections import Counter,defaultdict
from scsp_engine.pipeline import extract
from scsp_engine.wardrobe_contract import add_wardrobe_evidence

def main(index,master,locale,baseline,out):
    out=Path(out);_,_,_,r=extract(index,master,locale,out)
    load=lambda n:json.loads((out/n).read_text(encoding='utf-8-sig'))
    w=load('wardrobe-data.json');v=load('viewer-catalog-candidates.json');t=load('master-tables.json');ix=json.loads(Path(index).read_text(encoding='utf-8-sig'));by={e['id']:e for e in ix['entries']}
    key=lambda x:(x['group'],str(x['id']),x['character'])
    refs={key(x):x for x in w['records']};sets={(s['character'],s['id']):s for s in w['sets']};mt={x['values']['Id']:x['values'] for x in t['CostumeSets']['rows']};ht={x['values']['Id']:x['values'] for x in t['Hairstyles']['rows']}
    checks={};checks['structure']=r['master_status']=='PASS_STRUCTURAL_SAMPLE' and r['master_records']==106708 and r['master_tables']==183
    checks['unique_full_identity']=len(refs)==len(w['records']) and len(sets)==len(w['sets']) and all(key(x)==key(x['identity']) for x in w['records']) and all(key(s['identity'])==('costume_set',str(s['id']),s['character']) for s in w['sets'])
    ids=defaultdict(set)
    for g,i,c in refs:
        if i.isascii() and i.isdecimal():ids[i].add(g)
    checks['collision_count']=sum(len(g)>1 for g in ids.values())==r['wardrobe_associations']['cross_group_numeric_ids']
    slots=Counter();derived=0
    for s in w['sets']:
        a=s['associations']; c=s['character']; raw=mt[s['id']]['MstAccessoryIdList']; assert [x['id'] for x in a['explicit_accessory_slots']]==raw and [x['slot_index'] for x in a['explicit_accessory_slots']]==list(range(len(raw)))
        for x in a['explicit_accessory_slots']:
            slots[x['status']]+=1;assert x['status']=='empty' if x['id']==0 else key(x['identity'])==('accessory',str(x['id']),c) and key(x['identity']) in refs
        assert [x['resource_id'] for x in a['hairstyle_derived_headwear']]==list(dict.fromkeys(filter(None,ht[s['hair_id']]['HairAccessoryResourceIdListForClient'])))
        for x in a['hairstyle_derived_headwear']:
            d=refs[key(x['identity'])];assert d['character']==c and d['resource']==x['resource_id'] and s['hair_id'] in d['source_hair_ids'];derived+=1
    checks['all_explicit_slots']=dict(slots)==r['wardrobe_associations']['explicit_slots'];checks['all_derived_memberships']=derived==r['wardrobe_associations']['derived_headwear_memberships']['matched_same_character']
    hair=[x for x in w['records'] if x['group']=='hair'];checks['hair_candidates_same_index']=all(x['hair_models']['official_default'] is None and len({(m['id'],m['file']) for m in x['hair_models']['candidates']})==len(x['hair_models']['candidates']) and all(all(m[k]==by[m['id']][k] for k in ('name','size','type','file')) for m in x['hair_models']['candidates']) for x in hair)
    checks['viewer_candidates']=not v['runtimeReady'] and len(v['samples'])==len(sets) and all(s['associations']==sets[s['characterId'],s['outfitId']]['associations'] for s in v['samples'])
    with zipfile.ZipFile(baseline) as z:
        old=lambda n:json.loads(z.read(n).decode('utf-8-sig'))
        unchanged=['master-tables.json','master-schema.json','character-data.json','localize-tables.json','song-names.json','song-identities.json','runway_mapping.json','unresolved.json']
        checks['unchanged_8_json']=all(load(n)==old(n) for n in unchanged)
        checks['unchanged_runway_csv']= list(csv.reader(io.StringIO((out/'runway_mapping.csv').read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(z.read('runway_mapping.csv').decode('utf-8-sig'),newline='')))
        ow=old('wardrobe-data.json'); checks['all_legacy_wardrobe_fields']=all(w[k]==x for k,x in ow.items() if k not in ('sets','records')) and len(ow['records'])==len(w['records']) and len(ow['sets'])==len(w['sets']) and all(all(new[k]==val for k,val in oldr.items()) for arr in ('records','sets') for oldr,new in zip(ow[arr],w[arr]))
        ov=old('viewer-catalog-candidates.json');checks['all_legacy_viewer_fields']=all(v[k]==x for k,x in ov.items() if k!='samples') and len(ov['samples'])==len(v['samples']) and all(all(new[k]==val for k,val in oldr.items() if k!='parts') and len(oldr['parts'])==len(new['parts']) and all(all(np[k]==val for k,val in op.items()) for op,np in zip(oldr['parts'],new['parts'])) for oldr,new in zip(ov['samples'],v['samples']))
    sample=[]
    for c,i,res,raw,head in [('01',1001,128,[0,0,0],12800),('01',1002,259,[],25900),('02',2001,129,[0,0,0],12900),('03',3001,130,[3001,0,0],13000)]:
        s=sets[c,i];a=s['associations'];d=refs[key(a['dress']['identity'])];ok=d['resource']==res and s['accessory_ids']==raw and [x['resource_id'] for x in a['hairstyle_derived_headwear']]==[head];sample.append({'character':c,'outfit':i,'pass':ok})
    checks['four_samples']=all(s['pass'] for s in sample)
    try:add_wardrobe_evidence(w,index={'resource_version':'other'});checks['mixed_version_rejected']=False
    except ValueError:checks['mixed_version_rejected']=True
    result={'checks':checks,'passed':all(checks.values()),'samples':sample,'association_counts':r['wardrobe_associations'],'input_sha256':{str(Path(x).name):hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in (index,master,locale)},'scope':'20006600 raw to export; no Unity or Windows execution of this version'}
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main(*sys.argv[1:]))
