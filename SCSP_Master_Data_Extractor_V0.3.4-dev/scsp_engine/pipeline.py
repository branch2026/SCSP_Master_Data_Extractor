import hashlib, json, platform, sys, struct, zipfile
from pathlib import Path
from .codec import decode_asset, real_name
from .songs import read_text_tables, song_records, build
from .runway import build_runway
from common.io_utils import write_json, write_csv

from .master_parser import SCHEMA_RESOURCE_VERSION, read_schema, parse_all, reencode_check, build_exports

VERSION = 'V0.3.4-dev'
MASTER_OUTPUTS = ['master-tables.json','master-schema.json','character-data.json','wardrobe-data.json','coverage.json','unresolved.json','export-manifest.json','viewer-catalog-candidates.json']

def extract(index_path, master_path, locale_path, output, log=print, progress=None, unit_zip=None):
    progress = progress or (lambda step, label: None)
    inputs = [Path(x).resolve() for x in (index_path,master_path,locale_path)]
    output = Path(output).resolve()
    outputs = ['song-names.json','song-identities.json','runway_mapping.json','runway_mapping.csv','localize-tables.json','extraction-report.json','extraction.log'] + MASTER_OUTPUTS
    if any((output/n).resolve() in inputs + ([Path(unit_zip).resolve()] if unit_zip else []) for n in outputs): raise ValueError('禁止覆盖输入文件')
    if any((output/n).exists() for n in outputs): raise FileExistsError('输出目录已有提取结果，请选择空目录')
    messages=[]
    logger=log
    def log(message):
        messages.append(message);logger(message)
    progress(1, '读取资源索引')
    log('读取资源索引……')
    index = json.loads(inputs[0].read_text(encoding='utf-8-sig'))
    if index.get('schema') != 1 or not isinstance(index.get('entries'),list) or not all(index.get(k) for k in ('game_version','resource_version')): raise ValueError('不支持的索引格式')
    log(f"游戏 {index['game_version']} / 资源 {index['resource_version']} / {len(index['entries']):,} 条索引")
    decoded = []; evidence = []
    for step,(name,path) in enumerate(zip(('masterdata.bytes','localizetext.bytes'),inputs[1:]),2):
        progress(step, '解码 '+name)
        entries = [e for e in index['entries'] if e.get('id') == 'root/raw/'+name]
        if len(entries) != 1: raise ValueError('索引中缺少唯一条目: '+name)
        e=entries[0]; raw=path.read_bytes()
        if len(raw)!=e['size'] or real_name(e)!=e['file']: raise ValueError('文件大小或索引标识不符: '+name)
        data=decode_asset(e,raw); decoded.append(data)
        evidence.append(dict(name=name,resource_type=e['resource_type'],file=e['file'],raw_bytes=len(raw),decoded_bytes=len(data),raw_sha256=hashlib.sha256(raw).hexdigest(),decoded_sha256=hashlib.sha256(data).hexdigest()))
        log(f'{name}: {len(raw):,} → {len(data):,} 字节')
    master,locale=decoded
    progress(4, '解析本地化数据')
    tables=read_text_tables(locale)
    progress(5, '提取歌曲信息')
    ids=song_records(master); songs=build(index,tables,master)
    if not ids or not songs['songs']: raise ValueError('未发现歌曲身份或名称，拒绝输出空结果')
    log(f'本地化表 {len(tables):,} / 文本 {sum(map(len,tables.values())):,} / 歌曲身份 {len(ids)} / 名称 {len(songs["songs"])}')
    report=dict(tool_version=VERSION,game_version=index['game_version'],resource_version=index['resource_version'],index_entries=len(index['entries']),inputs=evidence,localize_tables=len(tables),localize_texts=sum(map(len,tables.values())),identity_records=len(ids),localized_songs=len(songs['songs']),unmatched=sorted(set(ids)-set(songs['songs'])),master_scope='limited MstSong identity and RUNWAY candidate structure; not full deserialization',python=sys.version,platform=platform.platform(),integrity='size + recomputed index file identifier + local SHA256; not authoritative content hash')
    progress(6, '解析 SHINY RUNWAY')
    try:
        runway=build_runway(index,tables,master,ids)
        report.update(runway_records=len(runway['records']),runway_audio_matches=len(runway['records']),runway_cover_candidates=len(runway['records']),runway_song_links=sum(r['song_id']!=0 for r in runway['records']),runway_status='candidate_structure_verified',status='PASS_LIMITED_SCOPE')
        log(f'RUNWAY: {len(runway["records"])} 条，偏移 {runway["record_offset"]}–{runway["record_end"]}（不含终点）')
    except (ValueError, KeyError) as ex:
        runway=None; report.update(runway_status='unsupported',runway_error=str(ex),status='WARNING_PARTIAL'); log('RUNWAY 未解析: '+str(ex))
    progress(7, '解析主数据结构与关联')
    extended = {}
    if index['game_version']=='2.20.0':
        log('尝试已验证 Schema，资源版本无需固定；每次执行结构及关联校验。')
        try:
            stage = "结构连续读取"
            schema = read_schema()
            master_tables = parse_all(master,schema)
            # JSON round trip, then independent encoder compares every byte.
            stage = "全文件重编码验证"
            roundtrip = reencode_check(master,schema,json.loads(json.dumps(master_tables,ensure_ascii=False,allow_nan=False)))
            stage = "歌曲及 RUNWAY 交叉验证"
            parsed_ids={r['values']['MvScene'].lower():r['values']['Id'] for r in master_tables['Songs']['rows']}
            if parsed_ids != ids: raise ValueError('完整结构歌曲身份与原引擎不一致')
            if runway and (len(runway['records']) != master_tables['RunwayBgms']['count'] or runway['record_offset'] != master_tables['RunwayBgms']['collection_offset']+4 or runway['record_end'] != master_tables['RunwayBgms']['end_exclusive']): raise ValueError('RUNWAY 结构边界不一致')
            stage = "人物装扮引用与资源关联"
            characters,wardrobe,relations=build_exports(master_tables,tables,index)
            for key in ('CostumeDifferents','HairstyleDifferents','AccessoryDifferents','set_owner'):
                check=relations['relations'][key]
                if check['matched']!=check['total']: raise ValueError('引用验证失败: '+key)
            for key,check in relations['relations']['localization'].items():
                if check['matched']!=check['total']: raise ValueError('本地化 ID 验证失败: '+key)
            for key,check in relations['relations']['default_sets'].items():
                if check.get('conflict'): raise ValueError('默认套装引用冲突: '+key)
            coverage=dict(tables=len(master_tables),rows=sum(t['count'] for t in master_tables.values()),decoded_bytes=len(master),consumed_bytes=master_tables[schema[-1]['root']]['end_exclusive'],reencoded_sha256=roundtrip,table_details={k:{x:y for x,y in v.items() if x!='rows'} for k,v in master_tables.items()},model_candidates=relations['model_candidates'],relations=relations['relations'])
            icon_audit=relations['headwear_icons']
            icon_counts=icon_audit['counts']
            coverage['headwear_icons']=icon_audit
            report['headwear_icons']=icon_counts
            log(f"头饰代用封面：{icon_counts['mapped']:,} 条已关联 / {icon_counts['unmapped']:,} 条未关联；非独立头饰原图")
            stage = "Phase 4.3 装扮关联契约"
            from .wardrobe_contract import add_wardrobe_evidence
            association_counts = add_wardrobe_evidence(wardrobe,index=index)
            coverage['wardrobe_associations'] = association_counts
            stage = "装扮名称与数据层证据"
            from .formation_evidence import enrich_data, build_formations
            metadata_counts = enrich_data(characters,wardrobe,master_tables,tables)
            lens_records={(r['character'],r['id']):r for r in wardrobe['records'] if r.get('semantic_class')=='contact_lens_item'}
            for item in relations['unresolved']:
                if item['group']=='accessory' and (item['character'],item['id']) in lens_records:
                    r=lens_records[item['character'],item['id']]
                    item.update(semantic_class=r['semantic_class'],localized_name=r['localized_name'],semantic_evidence=r['semantic_evidence'])
            coverage['metadata_evidence'] = metadata_counts
            report['metadata_evidence'] = metadata_counts
            if unit_zip:
                try:
                    formations,npc,formation_validation = build_formations(unit_zip,index,hashlib.sha256(inputs[0].read_bytes()).hexdigest(),master_tables,characters,wardrobe)
                    characters['formations'] = formations
                    characters['npc_unit_evidence'] = npc
                    characters['formations_status'] = 'verified_payload_candidates' if not formation_validation['missing_song_targets'] else 'partial_verified_payload_candidates'
                    coverage['formation_evidence'] = formation_validation
                    report['formation_evidence'] = formation_validation
                    log(f"编队原始配置：{len(formations)} 首 / {formation_validation['counts'].get('members',0)} 成员；仅数据候选")
                except (ValueError,KeyError,IndexError,TypeError,OSError,zipfile.BadZipFile,RuntimeError,OverflowError) as ex:
                    characters['formations_status'] = 'unit_bundle_validation_failed'
                    report['formation_error'] = f'{type(ex).__name__}: {ex}'
                    log('编队 ZIP 校验失败；保留主数据输出，不生成编队：'+report['formation_error'])
            report['formations_status'] = characters['formations_status']
            from .viewer_export import candidate_catalog
            stage = 'Viewer 同版资源候选验证'
            catalog=candidate_catalog(characters,wardrobe,index)
            manifest=dict(schemaVersion='v030-1',parserVersion=VERSION,gameVersion=index['game_version'],resourceVersion=index['resource_version'],inputs=evidence,index_sha256=hashlib.sha256(inputs[0].read_bytes()).hexdigest(),schema_sha256=hashlib.sha256((Path(__file__).parent/'master-schema.json').read_bytes()).hexdigest(),coverage={k:coverage[k] for k in ('tables','rows','decoded_bytes','consumed_bytes')},unresolved_count=len(relations['unresolved']),source='same-version official raw data and index; no historical JSON',runtime_validation='not_performed',formations_status=characters['formations_status'])
            compatibility=dict(policy='same_game_version_dynamic_structure_validation',schema_reference_resource=SCHEMA_RESOURCE_VERSION,input_resource=index['resource_version'],result='PASS',reference_sample=index['resource_version']==SCHEMA_RESOURCE_VERSION,semantic_scope='candidate layout; not authoritative Formatter or runtime verification')
            manifest['schema_compatibility']=compatibility
            coverage['schema_compatibility']=compatibility
            report['schema_compatibility']=compatibility
            report['wardrobe_associations']=association_counts
            manifest['wardrobe_association_schema']=wardrobe['association_schema']
            manifest['metadata_evidence']=metadata_counts
            manifest['headwear_icons']={'basis':'linked hairstyle thumbnail','counts':icon_counts,'runtime_validation':'not_performed'}
            if 'formation_evidence' in coverage: manifest['formation_evidence']=coverage['formation_evidence']
            if 'formation_error' in report: manifest['formation_error']=report['formation_error']
            extended=dict(zip(MASTER_OUTPUTS,[master_tables,schema,characters,wardrobe,coverage,relations['unresolved'],manifest,catalog]))
            report.update(master_scope='same-game resource version validated at extraction time; full sequential candidate wire layout; field semantics and runtime rules not fully verified',master_status='PASS_STRUCTURAL_SAMPLE',master_tables=coverage['tables'],master_records=coverage['rows'],master_bytes=coverage['consumed_bytes'],wardrobe_records=len(wardrobe['records']),character_records=len(characters['profiles']),unresolved_count=len(relations['unresolved']))
            if runway: report['status']='PASS_STRUCTURAL_SAMPLE'
            log(f"主数据：{coverage['tables']} 表 / {coverage['rows']:,} 记录 / {coverage['consumed_bytes']:,} 字节；逐字节重编码一致；未解决关联 {len(relations['unresolved'])} 项")
        except (ValueError, KeyError, IndexError, TypeError, struct.error, OverflowError) as ex:
            extended = {}
            report.pop('headwear_icons',None)
            report.update(master_status='SCHEMA_VALIDATION_FAILED',master_scope='candidate schema validation failed; legacy limited extraction only',master_error=f'{stage}: {type(ex).__name__}: {ex}',schema_compatibility=dict(policy='same_game_version_dynamic_structure_validation',result='FAIL',stage=stage))
            log('完整主数据解析未通过，保留有限提取：'+report['master_error'])
    else:
        report.update(master_status='UNSUPPORTED_SCHEMA',master_scope='game version outside validated schema family; legacy limited extraction only')
        log('当前游戏版本不属于已验证 Schema 系列；保留有限解析，不生成 Viewer 数据。')
    progress(7, '导出数据及报告')
    output.mkdir(parents=True,exist_ok=True)
    # Do not overwrite earlier runs; callers choose new folders.
    if any((output/n).exists() for n in outputs): raise FileExistsError('输出目录已有提取结果，请选择空目录')
    write_json(output/'song-names.json',songs)
    write_json(output/'song-identities.json',ids)
    write_json(output/'localize-tables.json',tables)
    if runway:
        write_json(output/'runway_mapping.json',runway)
        write_csv(output/'runway_mapping.csv',runway['records'],list(runway['records'][0]))
    for name,value in extended.items(): write_json(output/name,value)
    write_json(output/'extraction-report.json',report)
    log(f'结果已写入: {output}')
    (output/'extraction.log').write_text('\n'.join(messages)+'\n',encoding='utf-8')
    return tables,songs,runway,report
