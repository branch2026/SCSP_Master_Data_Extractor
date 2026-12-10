"""Reproduce SCSP V0.3.0 research checkpoint on the 20006550 sample.
Metadata-backed candidate wire layouts; not official Formatter source or runtime semantics.
Requires unmodified V0.2.2 engine (GPL-3.0). Historical JSON is never a production input.
"""
import argparse, collections, hashlib, json, math, struct, sys
from pathlib import Path
from .master_reader import parse, Invalid
from .headwear_icons import enrich_headwear_icons
HERE=Path(__file__).resolve().parent
SCHEMA_RESOURCE_VERSION='20006550@aJT1TA1sM/Fo2jV52cTYMHM='

def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf-8')
def count_ok(rows,fn): return {'matched':sum(bool(fn(x)) for x in rows),'total':len(rows)}
def read_schema(): return load(HERE/'master-schema.json')

def parse_all(data,schema):
    need(bool(data) and data[0]==len(schema),'root member count mismatch')
    pos=1; tables={}
    for s in schema:
        try:
            tab=parse(data,pos,s['layout'])
        except (ValueError, struct.error, IndexError, OverflowError) as ex:
            raise Invalid(f"{s['root']} at {pos}: {ex}") from ex
        pos=tab['end_exclusive']; names=[f['name'] for f in s['fields']]
        need(len(set(names))==len(names),'duplicate field names')
        for r in tab['rows']:
            r['values']=dict(zip(names,r.pop('fields').values()))
        tab['type_candidate']=s['type'];tables[s['root']]=tab
    need(pos==len(data),'unconsumed bytes')
    return tables

def reencode_check(data,schema,tables):
    # Second pass encodes from the JSON-reloaded values; original prefixes select the
    # string encoding (not original payload). Integer/float bits and lengths rebuilt.
    rebuilt=bytearray([len(schema)])
    def string(value):
        n=struct.unpack_from('<i',data,len(rebuilt))[0]
        if value is None:
            need(n==-1,'null mismatch'); rebuilt.extend(struct.pack('<i',-1));return
        utf16=value.encode('utf-16-le')
        if n>=0: rebuilt.extend(struct.pack('<i',len(utf16)//2)+utf16)
        else:
            utf8=value.encode('utf-8');rebuilt.extend(struct.pack('<ii',~len(utf8),len(utf16)//2)+utf8)
    for s in schema:
        tab=tables[s['root']];need(len(rebuilt)==tab['collection_offset'],'collection boundary mismatch');rebuilt.extend(struct.pack('<i',len(tab['rows'])))
        for row in tab['rows']:
            need(len(rebuilt)==row['offset'],'row start mismatch');rebuilt.append(len(s['layout']))
            for f,k in zip(s['fields'],s['layout']):
                v=row['values'][f['name']]
                if k=='s': string(v)
                elif k=='S':
                    rebuilt.extend(struct.pack('<i',len(v)))
                    for x in v:string(x)
                elif k=='a': rebuilt.extend(struct.pack('<i',len(v))+b''.join(struct.pack('<i',x) for x in v))
                elif k=='f': rebuilt.extend(struct.pack('<I',int(v['bits_hex'],16)))
                else: rebuilt.extend(struct.pack('<'+{'i':'i','q':'Q','b':'B'}[k],v))
            need(len(rebuilt)==row['end'],'row end mismatch')
        need(len(rebuilt)==tab['end_exclusive'],'collection end mismatch')
    need(rebuilt==data,'independent re-encoding mismatch')
    return digest(rebuilt)

def unique_map(rows,fn):
    result={}
    for r in rows:
        k=fn(r);need(k not in result,f'duplicate identity {k}');result[k]=r
    return result

def build_exports(tables,loc,index):
    rows=lambda n: [r['values'] for r in tables[n]['rows']]
    byid=lambda n:unique_map(rows(n),lambda r:r['Id'])
    chars=byid('CharacterInfos'); dresses=byid('Costumes'); hairs=byid('Hairstyles'); accs=byid('Accessories'); sets=byid('CostumeSets'); cr=byid('CostumeResources'); ar=byid('AccessoryResources'); hr=unique_map(rows('HairstyleResources'),lambda r:(r['MstCharacterInfoId'],r['StyleType'])); idols=byid('Idols'); units=byid('Units')
    byname=collections.defaultdict(list); full=collections.defaultdict(list)
    for e in index['entries']:
        byname[e['name'].rsplit('/',1)[-1].lower()].append(e);full[e['name']].append(e)
    def model(e):return {k:e[k] for k in ('id','name','size','type','file')}
    def hits(n,kind='prefab'):return [model(e) for e in byname.get(n.lower(),[]) if e['type']==kind]
    def unique_icon(n):
        h=hits(n,'png'); return (h[0]['id'],h[0]['file']) if len(h)==1 else ('','')
    def add_model(r,selected,alternatives=()):
        r['models']=selected;r['alternative_models']=list(alternatives);r['asset_kind']='model_candidate' if len(selected)==1 else 'ambiguous' if selected else 'unresolved';r['mapping_status']='candidate' if len(selected)==1 else 'conflict' if selected else 'unresolved'
        r['textures']=[];r['materials']=[];r['appearance_prefabs']=[]
        # Direct dependency names only; no fabricated runtime load status.
        if len(selected)==1:
            src=next((e for e in full[selected[0]['name']] if e['id']==selected[0]['id']),None)
            if src:
                for name in src.get('dependencies',[]):
                    dep=full.get(name,[])
                    if len(dep)==1 and dep[0]['type'] in ('png','mat'):
                        r['textures' if dep[0]['type']=='png' else 'materials'].append(model(dep[0]))
        return r
    rec=[];derived={}; refs={}; unresolved=[]
    source_rows={n:{r['values']['Id']:r for r in tables[n]['rows']} for n in ('CharacterInfos','Costumes','Hairstyles','Accessories','CostumeSets')}
    def evidence_for(table,ident):
        a=source_rows[table][ident];return {'sourceType':'decoded_master','table':table,'recordId':ident,'byteOffset':a['offset'],'endExclusive':a['end'],'fieldStatus':'metadata_backed_candidate_layout'}
    for group,items,icon_type in [('dress',dresses,24),('hair',hairs,25),('accessory',accs,26)]:
        for ident,x in items.items():
            c=x['MstCharacterInfoId'];code=f'{c:02d}';resource=x.get('ResourceId',x.get('HairResourceIdForClient'));need(c in chars,'unknown character')
            r={'id':ident,'character':code,'character_id':c,'group':group,'kind':x.get('AccessoryType',x['CostumeType']),'resource':resource,'source_table':{'dress':'Costumes','hair':'Hairstyles','accessory':'Accessories'}[group]}
            r['source']=evidence_for(r['source_table'],ident)
            r['icon'],r['icon_hash']=unique_icon(f'product_icon_{icon_type}_{ident:07d}.png')
            if group=='dress':
                definition=cr[resource]; n=f"m_dress{definition['PrefabName']}_00.prefab";r['resource_definition']=definition;add_model(r,hits(n));r['mapping']='ResourceId -> CostumeResources.PrefabName -> exact index basename candidate'
            elif group=='hair':
                definition=hr[(c,resource)]; n=f"m_hair_{code}_{definition['HairId']:03d}_{definition['HeadWearId']:05d}.prefab";r['resource_definition']=definition;r['linked_resources']=x['HairAccessoryResourceIdListForClient'];base=f"m_hair_{code}_{definition['HairId']:03d}_00000.prefab";add_model(r,hits(n),[e for e in hits(base) if e not in hits(n)]);r['mapping']='(character, StyleType) -> HairId / HeadWearId -> exact index candidate'
                rr=[]
                for rid in dict.fromkeys(r['linked_resources']):
                    if not rid:continue
                    did=f'headwear-{code}-{rid}';rr.append(did)
                    if did not in derived:
                        definition2=ar[rid]; nm=f"m_acce{definition2['PrefabName']}_{code}.prefab";head={'id':did,'group':'accessory','character':code,'character_id':c,'resource':rid,'subtype':'headwear','derived_from':'hairstyle_headwear','source_hair_ids':[],'resource_definition':definition2,'mapping':'explicit hairstyle resource reference -> AccessoryResources.PrefabName -> exact index candidate'};add_model(head,hits(nm));derived[did]=head
                    derived[did]['source_hair_ids'].append(ident)
                    derived[did].setdefault('sources',[]).append(evidence_for('Hairstyles',ident))
                r['headwear_refs']=rr
                r['preferred_models']=r['models'][:]
                # Legacy consumer selects _00000; retain both explicit variant and base candidate.
                r['models']+=r['alternative_models']
            else:
                definition=ar[resource];n=f"m_acce{definition['PrefabName']}_{code}.prefab";r['category']=x['CostumeType'];r['subtype']={1:'glasses',2:'earring',3:'makeup',4:'eye_l',5:'eye_r',6:'teeth'}.get(x['AccessoryType'],'unknown');r['subtype_basis']='historical naming convention, not verified official enum';r['resource_definition']=definition;add_model(r,hits(n));r['mapping']='ResourceId -> AccessoryResources.PrefabName -> exact character-suffixed index candidate'
                if not r['models'] and definition['IsCommon']==1:
                    shared=hits(f"m_acce{definition['PrefabName']}_00.prefab")
                    if shared:
                        add_model(r,shared);r['mapping']='ResourceId -> AccessoryResources.IsCommon -> shared _00 index candidate';r['shared_candidate']=True
                if not r['models'] and 'NONEDR' in definition['PrefabName'].upper():
                    r['unresolved_reason']='NONEDR resource definition; no exact indexed prefab; sentinel/no-model semantics unverified'
                if x['AccessoryType'] in (3,4,5,6):
                    r['appearance_prefabs']=r['models'][:];r['appearance_status']='binding_not_runtime_verified';r['asset_kind']='appearance_candidate' if r['mapping_status']=='candidate' else r['asset_kind']
            rec.append(r);refs[(group,ident)]=r
    for h in derived.values(): rec.append(h);refs[('accessory',h['id'])]=h
    outsets=[]
    for ident,x in sets.items():
        dd=x['MstCostumeId'];hh=x['MstHairstyleId'];aa=x['MstAccessoryIdList'];parts=[('dress',dd),('hair',hh)]+[('accessory',a) for a in aa if a];need(all(p in refs for p in parts),'missing set part');c=refs[parts[0]]['character'];owners=[refs[p]['character'] for p in parts];parts+= [('accessory',a) for a in refs[('hair',hh)]['headwear_refs']];outsets.append({'id':ident,'character':c,'dress_id':dd,'hair_id':hh,'accessory_ids':aa,'parts':[{'group':g,'id':i} for g,i in dict.fromkeys(parts)],'name':loc['mlCostumeSet_Name'].get(ident),'description':loc.get('mlCostumeSet_Description',{}).get(ident),'ownership_match':all(o==c for o in owners),'compatibility_status':'candidate_declared_set_not_runtime_verified','source':evidence_for('CostumeSets',ident)})
    byset=unique_map(outsets,lambda r:r['id']); charprofiles=[]
    for ident,x in chars.items():
        code=f'{ident:02d}'; defaults={}
        for key in ('MstDefaultCasualCostumeSetId','MstTracksuitLifeSizeCostumeSetId','MstTracksuitCbCostumeSetId'):
            v=x[key];defaults[key]={'id':v,'status':'no_reference' if not v else 'candidate' if v in byset and byset[v]['character']==code else 'conflict'}
        if ident in idols:
            v=idols[ident]['MstDefaultLiveCostumeSetId'];defaults['MstDefaultLiveCostumeSetId']={'id':v,'status':'candidate' if v in byset and byset[v]['character']==code else 'conflict'}
        heads=hits(f'm_head_{code}.prefab');charprofiles.append({'id':ident,'code':code,'name':loc['mlCharacterText_Name'].get(ident),'cv':loc.get('mlCharacterText_CV',{}).get(ident),'profile':x,'unit':units.get(x['MstUnitId']),'default_sets':defaults,'head_models':heads,'idol_record':ident in idols,'source':evidence_for('CharacterInfos',ident),'head_status':'candidate' if len(heads)==1 else 'unresolved' if not heads else 'conflict'})
    for r in rec:
        if r['mapping_status']!='candidate':unresolved.append({'group':r['group'],'id':r['id'],'character':r['character'],'status':r['mapping_status'],'definition':r.get('resource_definition'),'reason':r.get('unresolved_reason','no unique exact index candidate')})
    for r in charprofiles:
        if r['head_status']!='candidate':unresolved.append({'group':'head','id':r['id'],'character':r['code'],'status':r['head_status'],'reason':'no unique standard m_head_XX.prefab in same-version index'})
    scope={'game_version':index['game_version'],'resource_version':index['resource_version'],'schema':1,'schemaVersion':'v030-1','status':'STRUCTURAL_CANDIDATES_NOT_RUNTIME_VERIFIED'}
    character={**scope,'characters':{r['code']:r['name'] for r in charprofiles},'profiles':charprofiles,'formations':{},'formations_status':'not generated: same-version unit.json payloads not supplied'}
    wardrobe={**scope,'records':rec,'sets':outsets,'counts':{'dresses':len(dresses),'hairs':len(hairs),'accessories':len(accs),'headwear':len(derived),'sets':len(sets)},'compatibility_status':'candidate names and ownership, not game runtime rule'}
    counts={g:dict(collections.Counter(r['mapping_status'] for r in rec if r['group']==g and r.get('derived_from') is None)) for g in ('dress','hair','accessory')};counts['headwear']=dict(collections.Counter(r['mapping_status'] for r in derived.values()))
    relations={}
    for table,target,prefix in [('CostumeDifferents',dresses,'Costume'),('HairstyleDifferents',hairs,'Hairstyle'),('AccessoryDifferents',accs,'Accessory')]:
        relations[table]=count_ok(rows(table),lambda x:x['MstOriginal'+prefix+'Id'] in target and x['Mst'+prefix+'Id'] in target)
    relations['default_sets']={k:dict(collections.Counter(r['default_sets'].get(k,{}).get('status','not_applicable') for r in charprofiles)) for k in ('MstDefaultCasualCostumeSetId','MstTracksuitLifeSizeCostumeSetId','MstTracksuitCbCostumeSetId','MstDefaultLiveCostumeSetId')}
    relations['set_owner']=count_ok(outsets,lambda x:x['ownership_match']);relations['heads']=count_ok(charprofiles,lambda x:len(x['head_models'])==1);relations['localization']={n:count_ok(rows(n),lambda x:x['Id'] in loc[key]) for n,key in [('CharacterInfos','mlCharacterText_Name'),('Costumes','mlCostume_UnlockPremise'),('Hairstyles','mlHairstyle_UnlockPremise'),('Accessories','mlAccessory_UnlockPremise'),('CostumeSets','mlCostumeSet_Name')]}
    icon_audit=enrich_headwear_icons(wardrobe,index)
    return character,wardrobe,{'model_candidates':counts,'relations':relations,'unresolved':unresolved,'headwear_icons':icon_audit}
