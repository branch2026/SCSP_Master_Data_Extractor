"""Versioned candidate catalogue, NOT V0.1.0 runtime-ready bundle evidence."""

def candidate_catalog(characters,wardrobe,index):
    version=index['resource_version']
    if characters['resource_version']!=version or wardrobe['resource_version']!=version:raise ValueError('Viewer 数据版本冲突')
    by_id={}
    for e in index['entries']:
        if e['id'] in by_id:raise ValueError('重复索引 ID: '+e['id'])
        by_id[e['id']]=e
    refs={}
    for r in wardrobe['records']:
        key=(r['group'],str(r['id']),r['character'])
        if key in refs:raise ValueError('重复装扮 ID')
        refs[key]=r
    profiles={p['code']:p for p in characters['profiles']}
    def verify_model(m):
        e=by_id.get(m['id'])
        if not e or any(e[k]!=m[k] for k in ('name','file','size','type')):raise ValueError('模型与同版索引不符: '+m['id'])
        return m
    samples=[]
    for s in wardrobe['sets']:
        c=s['character']; profile=profiles[c]; parts=[]
        parts.append({'role':'head','models':[verify_model(m) for m in profile['head_models']],'status':profile['head_status']})
        for part in s['parts']:
            r=refs[(part['group'],str(part['id']),c)]
            parts.append({'role':part['group'],'wardrobeId':part['id'],'resourceNumber':r['resource'],'models':[verify_model(m) for m in r['models']],'preferredModels':r.get('preferred_models',r['models']),'status':r['mapping_status'],'assetKind':r['asset_kind'],'source':r.get('source',r.get('sources'))})
            if 'identity' in r: parts[-1]['identity']=r['identity']
            for key in ('localized_name','localized_name_source','semantic_class','semantic_evidence','costume_tags','is_wearable_live_raw'):
                if key in r: parts[-1][key]=r[key]
            if 'hair_models' in r:
                parts[-1]['hairModels']={'candidates':[verify_model(m) for m in r['hair_models']['candidates']],'official_default':None}
        samples.append({'characterId':c,'characterName':profile['name'],'outfitId':s['id'],'parts':parts,'status':'index_candidates_only','ownership_match':s['ownership_match']})
        if 'identity' in s: samples[-1]['identity']=s['identity']
        if 'associations' in s: samples[-1]['associations']=s['associations']
        if 'song_ids' in s: samples[-1]['song_ids']=s['song_ids']
    return {'schemaVersion':'viewer-catalog-candidates-v1','gameVersion':index['game_version'],'resourceVersion':version,'runtimeReady':False,'samples':samples,'notes':'No bundle cache availability, UnityFS offset, ready status or runtime compatibility inferred. Hair variants retained; appearance carriers require separate runtime binding.'}
