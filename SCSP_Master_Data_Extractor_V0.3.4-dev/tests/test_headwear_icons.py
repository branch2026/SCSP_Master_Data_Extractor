import copy, unittest, json, tempfile, hashlib
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from scsp_engine.master_parser import build_exports
from scsp_engine.headwear_icons import enrich_headwear_icons,FIELDS
from scsp_engine.codec import real_name
from scsp_engine.wardrobe_contract import add_wardrobe_evidence
from scsp_engine.viewer_export import candidate_catalog
from common.report_view import format_report

V='20006600@synthetic-research'
def entry(name,seed):
    e=dict(id='root/assetbundles/'+name,catalog='root/assetbundles',name=name,type=name.rsplit('.',1)[-1],size=100+seed,checksum=seed,label_crc=seed+1,dependencies=[],content_addresses=[],seed=0,resource_type=1);e['file']=real_name(e);return e

def fixture(legacy=False, inputs=False):
    i=dict(schema=1,game_version='2.20.0',resource_version=V,entries=[entry(n,j+1) for j,n in enumerate(['product_icon_24_0001001.png','product_icon_25_0001001.png','product_icon_25_0001002.png','product_icon_26_0001003.png','m_head_01.prefab','m_dress_0128_01frlb_00.prefab','m_hair_01_001_00000.prefab','m_acce_00128_01frlb_00_01.prefab'])]);
    char=dict(Id=1,MstUnitId=1,MstDefaultCasualCostumeSetId=1001,MstTracksuitLifeSizeCostumeSetId=0,MstTracksuitCbCostumeSetId=0)
    tables=dict(CharacterInfos=[char],Costumes=[dict(Id=1001,MstCharacterInfoId=1,CostumeType=1,ResourceId=128)],Hairstyles=[dict(Id=x,MstCharacterInfoId=1,CostumeType=1,HairResourceIdForClient=1,HairAccessoryResourceIdListForClient=[12800,12800,0]) for x in (1001,1002)],Accessories=[dict(Id=1003,MstCharacterInfoId=1,CostumeType=1,AccessoryType=2,ResourceId=12800)],CostumeSets=[dict(Id=1001,MstCostumeId=1001,MstHairstyleId=1001,MstAccessoryIdList=[1003]),dict(Id=1002,MstCostumeId=1001,MstHairstyleId=1002,MstAccessoryIdList=[])],CostumeResources=[dict(Id=128,PrefabName='_0128_01frlb')],AccessoryResources=[dict(Id=12800,PrefabName='_00128_01frlb_00',IsCommon=0)],HairstyleResources=[dict(MstCharacterInfoId=1,StyleType=1,HairId=1,HeadWearId=0)],Idols=[],Units=[dict(Id=1)],CostumeDifferents=[],HairstyleDifferents=[],AccessoryDifferents=[])
    t={k:{'rows':[dict(values=v,offset=j*100,end=j*100+10) for j,v in enumerate(rows)]} for k,rows in tables.items()}
    loc=dict(mlCharacterText_Name={1:'A'},mlCostumeSet_Name={1001:'set1',1002:'set2'},mlCostume_UnlockPremise={1001:'a'},mlHairstyle_UnlockPremise={1001:'a',1002:'b'},mlAccessory_UnlockPremise={1003:'c'})
    if inputs:return i,t,loc
    if legacy:
        with patch('scsp_engine.master_parser.enrich_headwear_icons', return_value={'counts':{},'details':[]}):
            c,w,r=build_exports(t,loc,i)
    else:
        c,w,r=build_exports(t,loc,i)
    return i,c,w,r

def head(w):return next(r for r in w['records'] if r.get('derived_from')=='hairstyle_headwear')
def hairs(w):return [r for r in w['records'] if r['group']=='hair']
class HeadwearIcons(unittest.TestCase):
    def setUp(self):self.i,self.c,self.w,self.r=fixture(legacy=True)
    def enrich(self):return enrich_headwear_icons(self.w,self.i)
    def test_actual_parser_gap_and_fix(self):
        self.assertNotIn('icon',head(self.w)); old=copy.deepcopy(self.w);r=self.enrich();self.assertEqual(head(self.w)['icon'],hairs(self.w)[0]['icon']);self.assertEqual(r['counts']['mapped'],1);self.assertEqual(head(self.w)['icon_source_hair_id'],1001);self.assertEqual({k:v for k,v in head(self.w).items() if k not in FIELDS},head(old));self.assertEqual(old['sets'],self.w['sets'])
    def test_shared_headwear(self):
        r=self.enrich()['counts'];self.assertEqual(r['multiple_distinct_icons'],1);self.assertEqual(r['representative_differs_from_set_hair'],1);self.assertEqual(r['set_specific_icon_available'],1)
    def test_first_missing_second_valid(self):
        hairs(self.w)[0]['icon']='';self.enrich();self.assertEqual(head(self.w)['icon_source_hair_id'],1002)
    def test_bad_file_key(self):
        for h in hairs(self.w):h['icon_hash']='wrong'
        self.assertEqual(self.enrich()['counts']['unmapped'],1);self.assertFalse(head(self.w)['icon'])
    def test_other_character(self):
        for h in hairs(self.w):h['character']='02'
        self.assertEqual(self.enrich()['counts']['unmapped'],1)
    def test_link_required(self):
        for h in hairs(self.w):h['linked_resources']=[]
        self.assertEqual(self.enrich()['counts']['unmapped'],1)
    def test_reverse_link_required(self):
        for h in hairs(self.w):h['headwear_refs']=[]
        self.assertEqual(self.enrich()['counts']['unmapped'],1)
    def test_ambiguous_icon(self):
        for h in hairs(self.w):
            name=h['icon'].rsplit('/',1)[-1];self.i['entries'].append(entry('alt/'+name,99))
        self.assertEqual(self.enrich()['counts']['unmapped'],1)
    def test_wrong_icon_type_or_owner(self):
        h=hairs(self.w);h[0]['icon']=h[1]['icon'];h[0]['icon_hash']=h[1]['icon_hash'];h[1]['icon']=''
        self.assertEqual(self.enrich()['counts']['unmapped'],1)
    def test_version_mismatch(self):
        self.i['resource_version']='other';self.assertRaises(ValueError,self.enrich)
    def test_repeat(self):
        r=self.enrich();old=copy.deepcopy(self.w);self.assertEqual(r,self.enrich());self.assertEqual(old,self.w)
    def test_production_build_exports(self):
        i,c,w,r=fixture(); _,old_c,old_w,old_r=fixture(legacy=True)
        self.assertEqual(r['headwear_icons']['counts']['mapped'],1)
        self.assertEqual(head(w)['icon_source_hair_id'],1001)
        self.assertEqual(head(w)['icon_basis'],'linked hairstyle thumbnail')
        self.assertEqual(head(w)['icon_status'],'same_version_proxy_candidate')
        for a,b in zip(old_w['records'],w['records']):
            self.assertEqual(a,{k:v for k,v in b.items() if k not in FIELDS} if b.get('derived_from')=='hairstyle_headwear' else b)
        self.assertEqual(old_w['sets'],w['sets']);self.assertEqual(c,old_c)
        self.assertEqual({k:v for k,v in old_r.items() if k!='headwear_icons'},{k:v for k,v in r.items() if k!='headwear_icons'})
        add_wardrobe_evidence(old_w,index=i);add_wardrobe_evidence(w,index=i)
        self.assertEqual(candidate_catalog(c,old_w,i),candidate_catalog(c,w,i))
    def test_recomputed_key_mismatch(self):
        for h in hairs(self.w):
            e=next(e for e in self.i['entries'] if e['id']==h['icon']);e['file']='bad';h['icon_hash']='bad'
        result=self.enrich();self.assertEqual(result['counts']['unmapped'],1)
        self.assertEqual(result['details'][0]['reasons']['invalid_index_file_key'],2)
        self.assertIsNone(head(self.w)['icon_source_hair_id'])
    def test_report_summary(self):
        self.assertIn('2,293 条已关联 / 0 条未关联',format_report({'status':'PASS_STRUCTURAL_SAMPLE','headwear_icons':{'mapped':2293,'unmapped':0}}))
    def test_pipeline_output_contract(self):
        from scsp_engine.pipeline import extract, VERSION
        i,t,loc=fixture(inputs=True)
        t['Songs']={'rows':[{'values':{'Id':1,'MvScene':'001_test'}}]}
        t['RunwayBgms']={'rows':[{'values':{}}], 'collection_offset':0,'end_exclusive':10}
        for tab in t.values():tab['count']=len(tab['rows']);tab.setdefault('end_exclusive',10)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for j,name in enumerate(('masterdata.bytes','localizetext.bytes')):
                e=entry(name,j+100);e.update(id='root/raw/'+name,resource_type=64,size=10);e['file']=real_name(e);i['entries'].append(e);(p/name).write_bytes(b'x'*10)
            ip=p/'index.json';ip.write_text(json.dumps(i));out=p/'result'
            # Only upstream parsing is simulated; actual build_exports, contract,
            # candidate catalogue, file writes and version/manifest integration run.
            values={'read_text_tables':loc,'song_records':{'001_test':1},'build':{'songs':{'001_test':'Test'}},'build_runway':{'records':[{'song_id':1}],'record_offset':4,'record_end':10},'read_schema':[{'root':'RunwayBgms'}],'parse_all':t,'reencode_check':'synthetic-roundtrip'}
            with ExitStack() as stack:
                for name,val in values.items():stack.enter_context(patch('scsp_engine.pipeline.'+name,return_value=val))
                stack.enter_context(patch('scsp_engine.formation_evidence.enrich_data',return_value={}))
                _,_,_,report=extract(ip,p/'masterdata.bytes',p/'localizetext.bytes',out,log=lambda m:None)
            self.assertEqual(report['master_status'],'PASS_STRUCTURAL_SAMPLE',report)
            self.assertEqual(len(list(out.iterdir())),15)
            read=lambda n:json.loads((out/n).read_text(encoding='utf-8'))
            manifest=read('export-manifest.json');self.assertEqual(manifest['schemaVersion'],'v030-1');self.assertEqual(manifest['parserVersion'],VERSION)
            self.assertEqual(manifest['index_sha256'],hashlib.sha256(ip.read_bytes()).hexdigest())
            self.assertEqual(report['headwear_icons']['mapped'],1)
            self.assertEqual(manifest['headwear_icons']['counts'],report['headwear_icons'])
            self.assertEqual(read('coverage.json')['headwear_icons']['counts'],report['headwear_icons'])
            self.assertEqual(head(read('wardrobe-data.json'))['icon_source_hair_id'],1001)
            self.assertIn('头饰代用封面',(out/'extraction.log').read_text(encoding='utf-8'))
