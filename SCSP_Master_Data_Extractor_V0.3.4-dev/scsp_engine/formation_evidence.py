"""V0.3.3 data-only enrichment. No runtime selection or arbitrary mix-wear inference.
Unit input is optional, same-index, independently decoded raw entries from Unit_Research ZIP.
"""
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import hashlib, json, re, zipfile
from .codec import decode_asset, real_name

LENS_IDS = {8100200,8100300,8100400,8100500,8100600}
NPC_NAMES = {f's20_29300100_{i:02d}_unit.json' for i in (1,2,3)}

def sha(data): return hashlib.sha256(data).hexdigest()
def rows(tables, key): return [r['values'] for r in tables[key]['rows']]
def ref(e): return {k:e[k] for k in ('id','name','file','size','type')}

def enrich_data(characters, wardrobe, master, locale):
    """Only add fields to legacy objects; legacy subtype remains historical hint."""
    categories={g:(t,l) for g,t,l in [('dress','Costumes','mlItem_ItemName024'),('hair','Hairstyles','mlItem_ItemName025'),('accessory','Accessories','mlItem_ItemName026')]}
    maps={g:{r['Id']:r for r in rows(master,t)} for g,(t,l) in categories.items()}
    tags={r['Id']:r for r in rows(master,'CostumeTags')}; tagcats={r['Id']:r for r in rows(master,'CostumeTagCategories')}
    counts=Counter(); lens=0
    for record in wardrobe['records']:
        g=record['group']; i=record['id']; row=maps[g].get(i)
        if row is None: continue # derived headwear has no independent product ID
        if row['MstCharacterInfoId']!=record['character_id']: raise ValueError('装扮名称归属冲突')
        table=categories[g][1]; localized=locale.get(table,{})
        name=localized.get(str(i),localized.get(i))
        if isinstance(name,str):
            record['localized_name']=name;record['localized_name_source']={'table':table,'id':i};counts[g]+=1
        if g=='accessory' and row['ResourceId'] in LENS_IDS and isinstance(name,str) and 'カラコン(' in name:
            record['semantic_class']='contact_lens_item'
            record['semantic_evidence']={'source_table':table,'id':i,'localized_name':name,'runtime_binding':'unknown','legacy_subtype_is_not_semantic_class':True}
            lens+=1
        if g=='dress':
            record['costume_tags']=[{'id':n,'name':tags[n]['Name'],'category_id':tags[n]['CategoryId'],'category_name':tagcats[tags[n]['CategoryId']]['Name']} for n in row['TagIdList'] if n in tags and tags[n]['CategoryId'] in tagcats]
            record['is_wearable_live_raw']=row['IsWearableLive']
    sets={r['Id']:r for r in rows(master,'CostumeSets')}
    for s in wardrobe['sets']: s['song_ids']=sets[s['id']]['MstSongIdList'][:]
    replacements={}
    for g,t,a,b in [('dress','CostumeDifferents','MstOriginalCostumeId','MstCostumeId'),('hair','HairstyleDifferents','MstOriginalHairstyleId','MstHairstyleId'),('accessory','AccessoryDifferents','MstOriginalAccessoryId','MstAccessoryId')]:
        replacements[g]=[{'source_id':r[a],'target_id':r[b],'character_id':maps[g][r[a]]['MstCharacterInfoId'],'source_costume_type':maps[g][r[a]]['CostumeType'],'target_costume_type':maps[g][r[b]]['CostumeType']} for r in rows(master,t)]
    wardrobe['constraint_evidence']={'replacements':replacements,'costume_tags':list(tags.values()),'tag_categories':list(tagcats.values()),'scope':'declared data; not official arbitrary compatibility or transitive permission'}
    characters['song_position_evidence']={k:rows(master,k) for k in ('SongPositionExamples','SongPartsCharacters','SongOverrideOnStageIdolCounts','SongOverwriteInfos')}
    characters['song_position_evidence']['scope']='master data declarations; not unit array or physical position'
    for p in characters['profiles']:
        if p['id']==93:
            p['role_evidence']={'idol_record_present':bool(p['idol_record']),'support_card_ids':[r['Id'] for r in rows(master,'SupportCharacters') if r.get('MstCharacterId')==93],'ordinary_wardrobe_records':sum(r['character_id']==93 for r in wardrobe['records']),'runtime_model_status':'unknown'}
    return {'localized_names':dict(counts),'contact_lens_items':lens,'replacement_edges':sum(map(len,replacements.values())),'song_specific_sets':sum(bool(s['song_ids']) for s in wardrobe['sets']),'costume_tags':len(tags)}

def load_bundle(path,index,index_hash,master):
    """Re-read original raw files, not trusted decoded JSON or report formations.
    Validate report version, index identity, sizes, local hashes and exact decoded bytes.
    Partial valid bundles are accepted and reported, damaged or mismatched bundles rejected.
    No archive extraction or network use.
    """
    byid={e['id']:e for e in index['entries']}; targets={}; no_target=[]
    for s in rows(master,'Songs'):
        code=s['MvScene'].lower(); id='root/raw/'+code+'_unit.json'; e=byid.get(id)
        if e and e['resource_type']==65:targets[id]=(s['Id'],code,e)
        else:no_target.append({'song_id':s['Id'],'code':code,'is_2d':s['Is2D'],'status':'no_exact_indexed_unit_target'})
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or len(names)>4096 or sum(i.file_size for i in infos)>32*1024*1024:raise ValueError('ZIP 重复名称或超出研究文件大小限制')
        if any('\\' in n or PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts for n in names):raise ValueError('ZIP 路径不安全')
        reports=[n for n in names if PurePosixPath(n).name=='unit-research-report.json']
        if len(reports)!=1:raise ValueError('ZIP 缺少唯一 unit-research-report.json')
        prefix=reports[0].removesuffix('unit-research-report.json'); report=json.loads(z.read(reports[0]))
        if report['index_sha256']!=index_hash or any(report[k]!=index[k] for k in ('resource_version','game_version')):raise ValueError('编队 ZIP 与当前资源索引版本或 SHA-256 不一致')
        seen=set(); formations={}; npc={}; source_entries=[]
        for row in report['records']:
            rid=row['id']
            if rid in seen:raise ValueError('重复编队资源 ID')
            seen.add(rid)
            e=byid.get(rid); is_song=rid in targets
            if not e or e['resource_type']!=65 or not re.fullmatch(r'[A-Z2-7]{26}',e['file']) or not re.fullmatch(r'[a-z0-9_]+_unit\.json',e['name']) or rid!='root/raw/'+e['name'] or e['file']!=row['file'] or real_name(e)!=e['file']:raise ValueError('编队资源与索引不符: '+rid)
            if is_song:
                sid,code,_=targets[rid]
                if row['scope']!='song' or row['song_id']!=sid:raise ValueError('歌曲 ID 与主数据不符: '+rid)
            elif e['name'] not in NPC_NAMES or row['scope']!='npc_research_only' or row['song_id'] is not None:raise ValueError('非研究目标: '+rid)
            if row.get('status')!='PASS_PAYLOAD':continue
            raw=z.read(prefix+'raw/'+e['file']); decoded=decode_asset(e,raw)
            if len(raw)!=e['size'] or len(raw)!=row['raw_bytes'] or sha(raw)!=row['raw_sha256'] or len(decoded)!=row['decoded_bytes'] or sha(decoded)!=row['decoded_sha256'] or decoded!=z.read(prefix+'decoded/'+e['name']):raise ValueError('原始/解码字节验证失败: '+rid)
            doc=json.loads(decoded.decode('utf-8-sig')); members=doc.get('unitIdolData') if isinstance(doc,dict) else None
            if not isinstance(members,list):raise ValueError('不支持的 unitIdolData 结构: '+rid)
            source={'source':rid,'source_sha256':sha(decoded),'raw_sha256':sha(raw),'index_file':e['file'],'raw_size':len(raw),'decoded_size':len(decoded)}
            source_entries.append(source)
            if not is_song:npc[e['name']]={**source,'unitIdolData':members,'scope':'NPC research only; empty does not prove no model'};continue
            if not members:raise ValueError('歌曲成员数组为空: '+rid)
            for m in members:
                if not isinstance(m,dict) or any(type(m.get(k)) is not int or m[k]<0 for k in ('chara_id','cloth_id','hair_id')) or not isinstance(m.get('accessory_ids'),list) or any(type(a) is not int or a<0 for a in m['accessory_ids']):raise ValueError('不支持的成员字段: '+rid)
            formations[code]={**source,'song_id':sid,'raw_members':members}
        if report.get('payloads_passed')!=len(source_entries):raise ValueError('报告资源计数不一致')
        if not formations and not npc:raise ValueError('ZIP 无通过验证的资源')
    return formations,npc,{'song_identities':len(rows(master,'Songs')),'songs_without_exact_target':no_target,'matched_song_targets':len(targets),'verified_song_payloads':len(formations),'verified_npc_payloads':len(npc),'missing_song_targets':[x[1] for k,x in targets.items() if x[1] not in formations],'index_sha256':index_hash,'bundle_sha256':sha(Path(path).read_bytes()),'scope':'same index identifier, size, local SHA-256 and independent decoded bytes; not authoritative signature'}

def build_formations(bundle,index,index_hash,master,characters,wardrobe):
    payloads,npc,validation=load_bundle(bundle,index,index_hash,master)
    by=defaultdict(list); identities={}; sets=defaultdict(list); dress_sets=defaultdict(list); names=defaultdict(list); ar={r['Id']:r for r in rows(master,'AccessoryResources')}
    for e in index['entries']:names[e['name']].append(e)
    for r in wardrobe['records']:
        by[r['group'],r['character_id'],r['resource']].append(r);identities[r['group'],r['character_id'],r['id']]=r
    for s in wardrobe['sets']:
        c=int(s['character']); d=identities['dress',c,s['dress_id']]; h=identities['hair',c,s['hair_id']]
        sets[c,d['resource'],h['resource']].append(s);dress_sets[c,d['resource']].append(s)
    examples={r['MstSongId']:r['MstCharacterIdList'] for r in rows(master,'SongPositionExamples')}
    stats=Counter(); dist=Counter(); unmatched=Counter(); positions=Counter(); formations={}
    def kind(xs):return 'unique' if len(xs)==1 else 'multiple' if xs else 'none'
    for code,f in payloads.items():
        mm=[]; dist[len(f['raw_members'])]+=1
        for pos,m in enumerate(f['raw_members'],1):
            c=m['chara_id']; d=m['cloth_id']; h=m['hair_id']; char=characters['characters'].get(f'{c:02d}')
            if char is None:raise ValueError('编队人物不存在: '+str(c))
            ds=by['dress',c,d];hs=by['hair',c,h];ss=sets[c,d,h]; stats['members']+=1
            for label,xs in [('dress',ds),('hair',hs),('set',ss)]:stats[label+'_'+kind(xs)]+=1
            item={'position':pos,'character_id':c,'name':char,'cloth_id':d,'hair_id':h,'accessory_ids':m['accessory_ids'][:],'raw_member':m,'dress_identity_candidates':[r['identity'] for r in ds],'hair_identity_candidates':[r['identity'] for r in hs],'declared_set_candidates':[s['identity'] for s in ss],'dress_only_set_candidates':[s['identity'] for s in dress_sets[c,d]],'accessory_resource_associations':[]}
            # All candidates for the style; do not pick a default for an ambiguous row.
            model_refs={v['id']:v for r in hs for v in r.get('preferred_models',r['models'])}
            item['hair_exact_model_candidates']=list(model_refs.values());stats['hair_models_'+kind(model_refs)]+=1
            if len(ss)==1:
                s=ss[0]; aa=[identities[p['group'],c,p['id']]['resource'] for p in s['parts'] if p['group']=='accessory'];cmp='exact_order' if aa==m['accessory_ids'] else 'same_multiset' if sorted(aa)==sorted(m['accessory_ids']) else 'different';stats['set_accessories_'+cmp]+=1
                item['declared_set_accessory_comparison']={'set_resource_ids':aa,'result':cmp,'hair_identity':identities['hair',c,s['hair_id']]['identity']}
            for slot,a in enumerate(m['accessory_ids']):
                candidates=by['accessory',c,a]; stats['accessory_'+kind(candidates)]+=1
                assoc={'array_index':slot,'resource_id':a,'identity_candidates':[r['identity'] for r in candidates],'status':'same_character_'+kind(candidates)}
                if not candidates:
                    unmatched[a]+=1; definition=ar.get(a);assoc['resource_definition']=definition;assoc['status']='zero_value_preserved' if a==0 else 'no_same_character_wardrobe_identity'
                    if definition:
                        n='m_acce'+definition['PrefabName'].lower()+f'_{c:02d}.prefab';hits=names[n]
                        if definition['IsCommon']:hits=hits+names['m_acce'+definition['PrefabName'].lower()+'_00.prefab']
                        assoc['index_model_candidates']=[ref(e) for e in hits];stats['unmatched_accessory_index_hit']+=bool(hits)
                item['accessory_resource_associations'].append(assoc)
            mm.append(item)
        form={k:v for k,v in f.items() if k!='raw_members'};form.update(position_basis='unitIdolData array order (1-based), not physical stage coordinates',members=mm, runtime_verified=False)
        if f['song_id'] in examples:
            ex=examples[f['song_id']]; a=[x['character_id'] for x in mm];b=[x for x in ex if x]; cmp='ordered_equal' if a==b else 'same_multiset_different_order' if sorted(a)==sorted(b) else 'different_members';positions[cmp]+=1
            form['master_position_example']={'raw_ids':ex,'comparison':cmp,'scope':'do not reorder unit members from this example'}
        formations[code]=form
    validation.update(counts=dict(stats),member_count_distribution={str(k):v for k,v in sorted(dist.items())},unmatched_accessory_resource_counts={str(k):v for k,v in sorted(unmatched.items())},position_example_comparison=dict(positions),npc_empty_arrays=sum(not x['unitIdolData'] for x in npc.values()),runtime_validation='not_performed')
    return formations,npc,validation
