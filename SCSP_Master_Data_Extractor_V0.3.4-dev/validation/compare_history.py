"""Read historical 20006500 files only AFTER generating the 20006550 result."""
import argparse, json, collections, hashlib
from pathlib import Path
from scsp_engine.master_parser import load, write, unique_map, need, sha

def main():
 p=argparse.ArgumentParser();p.add_argument('--results',type=Path,required=True);p.add_argument('--old-character',type=Path,required=True);p.add_argument('--old-wardrobe',type=Path,required=True);p.add_argument('--old-index',type=Path,required=True);p.add_argument('--new-index',type=Path,required=True);a=p.parse_args()
 c,w,idx=load(a.old_character),load(a.old_wardrobe),load(a.old_index);nc,nw,ni=load(a.results/'character-data.json'),load(a.results/'wardrobe-data.json'),load(a.new_index);need(c['resource_version']==w['resource_version']==idx['resource_version'],'old version mismatch');need(nc['resource_version']==nw['resource_version']==ni['resource_version'] and nc['resource_version']!=c['resource_version'],'new version mismatch')
 key=lambda x:(x['group'],str(x['id']),x['character']); old=unique_map(w['records'],key);new=unique_map(nw['records'],key);oi=unique_map(idx['entries'],lambda x:x['id']);nii=unique_map(ni['entries'],lambda x:x['id']);shared=oi.keys()&nii.keys(); r={'old_version':idx['resource_version'],'new_version':ni['resource_version'],'old_index_count':len(oi),'new_index_count':len(nii),'index_common':len(shared),'index_added':sorted(nii.keys()-oi.keys()),'index_removed':sorted(oi.keys()-nii.keys()),'index_changed_file_or_size':[k for k in sorted(shared) if any(oi[k][f]!=nii[k][f] for f in ('file','size'))],'inputs':{str(k.name):sha(k) for k in [a.old_character,a.old_wardrobe,a.old_index,a.new_index]},'characters_equal':c['characters']==nc['characters'],'old_formations':len(c['formations']),'new_formations':len(nc['formations']),'formation_status':nc['formations_status'],'groups':{},'differences':{},'four_samples':[],'old_index_master_records':{k:{f:oi[k][f] for f in ('id','file','size')} for k in ('root/raw/masterdata.bytes','root/raw/localizetext.bytes')},'new_index_master_records':{k:{f:nii[k][f] for f in ('id','file','size')} for k in ('root/raw/masterdata.bytes','root/raw/localizetext.bytes')}}
 for group in ('dress','hair','accessory','headwear'):
  pred=lambda v:(v.get('subtype')=='headwear') if group=='headwear' else v['group']==group and v.get('subtype')!='headwear'
  oo={k:v for k,v in old.items() if pred(v)};nn={k:v for k,v in new.items() if pred(v)}; keys=oo.keys()&nn.keys();resource_diffs=[];model_diff=[];model_overlap=0;no_old_model=0;only_new=0;only_old=0;old_index_errors=[]
  for k in sorted(keys):
   x,y=oo[k],nn[k]
   if x.get('resource')!=y.get('resource'):resource_diffs.append([k,x.get('resource'),y.get('resource')])
   xm={m['id'] for m in x.get('models',[])};ym={m['id'] for m in y.get('models',[])}
   if xm&ym:model_overlap+=1
   if not xm:no_old_model+=1
   if ym and not xm:only_new+=1
   if xm and not ym:only_old+=1
   if xm!=ym:model_diff.append({'key':k,'old':sorted(xm),'new':sorted(ym),'new_alternatives':[m['id'] for m in y.get('alternative_models',[])]})
   for m in x.get('models',[]):
    e=oi.get(m['id']);
    if not e or e['size']!=m['size']:old_index_errors.append([k,m['id']])
  r['groups'][group]={'old':len(oo),'new':len(nn),'common':len(keys),'resource_id_equal':len(keys)-len(resource_diffs),'model_overlap':model_overlap,'old_no_model':no_old_model,'only_new_model':only_new,'only_old_model':only_old,'model_set_equal':len(keys)-len(model_diff),'old_index_model_errors':len(old_index_errors)};r['differences'][group]={'new_keys':sorted(nn.keys()-oo.keys()),'old_keys':sorted(oo.keys()-nn.keys()),'resource_ids':resource_diffs,'model_sets':model_diff,'old_index_model_errors':old_index_errors}
 os=unique_map(w['sets'],lambda x:x['id']);ns=unique_map(nw['sets'],lambda x:x['id']);fields=['character','dress_id','hair_id','accessory_ids','parts'];r['sets']={'old':len(os),'new':len(ns),'common':len(os.keys()&ns.keys()),'equal_core_fields':sum(all(os[k][f]==ns[k][f] for f in fields) for k in os.keys()&ns.keys())};r['differences']['sets']=[{'id':k,'old':{f:os[k][f] for f in fields},'new':{f:ns[k][f] for f in fields}} for k in sorted(os.keys()&ns.keys()) if any(os[k][f]!=ns[k][f] for f in fields)]
 for k in (1001,1002,2001,3001):
  s=ns[k];d=new[('dress',str(s['dress_id']),s['character'])];h=new[('hair',str(s['hair_id']),s['character'])];r['four_samples'].append({'set_id':k,'character':s['character'],'parts':s['parts'],'dress_resource':d['resource'],'dress_models':d['models'],'hair_resource':h['resource_definition'],'hair_models':h['models'],'hair_base_candidates':h['alternative_models'],'old_set_core_equal':all(os[k][f]==s[f] for f in fields),'all_parts_have_model_candidates':all(bool(new[(p['group'],str(p['id']),s['character'])]['models']) for p in s['parts'])})
 # Historical prepare script requires hair model _00000 in models[]. New exact variant may differ; report, don't hide.
 r['legacy_hair_filter']={'exact_selected_base_count':sum(any(m['name'].endswith('_00000.prefab') for m in x['models']) for x in new.values() if x['group']=='hair'),'total':nw['counts']['hairs'],'note':'current Viewer sample prep filters _00000; explicit adapter/alternative selection needed'}
 write(a.results/'historical-comparison.json',r);print(json.dumps({k:v for k,v in r.items() if k not in ('differences','index_added','index_removed','index_changed_file_or_size','four_samples')},ensure_ascii=False,indent=2));print('index added,removed,changed',len(r['index_added']),len(r['index_removed']),len(r['index_changed_file_or_size']));print('four samples',[(x['set_id'],x['old_set_core_equal'],x['all_parts_have_model_candidates']) for x in r['four_samples']])
if __name__=='__main__':main()
