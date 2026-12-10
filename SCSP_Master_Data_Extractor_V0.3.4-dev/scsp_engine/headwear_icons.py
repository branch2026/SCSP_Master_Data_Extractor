"""Additive headwear proxy icon mapping. Adapted from patchouliwxy wardrobe_headwear.py v0.1.8.
Input: freshly generated wardrobe + matching index. No network or cache IO.
"""
from collections import Counter, defaultdict
from .codec import real_name

FIELDS=('icon','icon_hash','icon_basis','icon_source_hair_id','icon_status')

def enrich_headwear_icons(wardrobe,index):
    """Choose the first valid linked hairstyle icon in master record order.

    No runtime or independent headwear image is asserted. Invalid icon
    candidates remain unresolved, without changing model associations.
    """
    if any(not index.get(k) or wardrobe.get(k)!=index.get(k) for k in ('resource_version','game_version')):
        raise ValueError('version mismatch')
    by_id={}; names=defaultdict(list)
    for e in index['entries']:
        if e['id'] in by_id:raise ValueError('duplicate index ID')
        by_id[e['id']]=e
        if e['type']=='png':names[e['name'].rsplit('/',1)[-1].lower()].append(e)
    records={}
    for r in wardrobe['records']:
        key=(r['group'],str(r['id']),r['character'])
        if key in records:raise ValueError('duplicate wardrobe identity')
        records[key]=r
    stats=Counter(dict.fromkeys(('mapped','unmapped','multiple_valid_sources','multiple_distinct_icons','set_headwear_slots','unmapped_set_slots','representative_differs_from_set_hair','set_specific_icon_available'),0)); details=[]; valid_by_head={}
    for r in wardrobe['records']:
        if r.get('derived_from')!='hairstyle_headwear':continue
        owner=r['character']; resource=r['resource']; key=(r['group'],str(r['id']),owner)
        if r['group']!='accessory' or r['id']!=f'headwear-{owner}-{resource}':raise ValueError('invalid derived identity')
        candidates=[]; reasons=Counter()
        for hair_id in dict.fromkeys(r['source_hair_ids']):
            h=records.get(('hair',str(hair_id),owner))
            if not h or resource not in h.get('linked_resources',[]) or r['id'] not in h.get('headwear_refs',[]):
                reasons['invalid_link']+=1;continue
            if type(h['id']) is not int: reasons['invalid_hair_id']+=1;continue
            if not h.get('icon') or not h.get('icon_hash'):reasons['missing_hair_icon']+=1;continue
            e=by_id.get(h['icon']); expected=f"product_icon_25_{h['id']:07d}.png"
            if not e or e['type']!='png' or e['name'].rsplit('/',1)[-1].lower()!=expected or len(names[expected])!=1 or e.get('file')!=h['icon_hash']:
                reasons['index_conflict']+=1;continue
            try:
                valid_key = real_name(e)==e['file']
            except (KeyError,TypeError,ValueError,OverflowError):
                valid_key = False
            if not valid_key:
                reasons['invalid_index_file_key']+=1;continue
            candidates.append((h['id'],h['icon'],h['icon_hash']))
        for k in FIELDS:r.pop(k,None)
        if candidates:
            hair_id,icon,key_file=candidates[0]
            r.update(icon=icon,icon_hash=key_file,icon_basis='linked hairstyle thumbnail',icon_source_hair_id=hair_id,icon_status='same_version_proxy_candidate')
            stats['mapped']+=1
            stats['multiple_valid_sources']+=len(candidates)>1
            stats['multiple_distinct_icons']+=len({x[1] for x in candidates})>1
        else:
            r.update(icon='',icon_hash='',icon_basis='',icon_source_hair_id=None,icon_status='unresolved');stats['unmapped']+=1
        valid_by_head[key]=candidates
        details.append(dict(id=r['id'],character=owner,resource=resource,selected=r.get('icon_source_hair_id'),valid_sources=[c[0] for c in candidates],reasons=dict(reasons)))
    for s in wardrobe.get('sets',[]):
        owner=s['character']; hair_id=str(s['hair_id'])
        for p in s['parts']:
            k=(p['group'],str(p['id']),owner)
            if k not in valid_by_head:continue
            stats['set_headwear_slots']+=1
            candidates=valid_by_head[k]
            if not candidates:stats['unmapped_set_slots']+=1
            elif str(candidates[0][0])!=hair_id:
                stats['representative_differs_from_set_hair']+=1
                if any(str(c[0])==hair_id for c in candidates):stats['set_specific_icon_available']+=1
    return {'counts':dict(stats),'details':details}
