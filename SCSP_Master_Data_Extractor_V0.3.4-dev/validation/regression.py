"""Reproduce the supplied snapshot without feeding expected JSON into extraction."""
import json, sys, tempfile, zipfile
from pathlib import Path
from scsp_engine.pipeline import extract
from scsp_engine.runway import build_runway
from scsp_engine.songs import song_records
from scsp_engine.codec import decode_asset
from common.io_utils import write_json

def main(base,out):
    base=Path(base);out=Path(out); index_path=base/'01_原始游戏数据/scsp-index.json'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        with zipfile.ZipFile(base/'01_原始游戏数据/master-raw.zip') as z:
            for name in ('masterdata.bytes','localizetext.bytes'):(d/name).write_bytes(z.read(name))
        tables,songs,runway,report=extract(index_path,d/'masterdata.bytes',d/'localizetext.bytes',out)
        with zipfile.ZipFile(base/'02_已验证研究成果/SCSP_Master_Data_Research_20006550.zip') as z:
            expected=json.loads(z.read('song-names.json')); expected_runway=json.loads(z.read('runway_mapping.json'))
        old=json.loads((base/'02_已验证研究成果/旧版_song-names.json').read_text(encoding='utf-8'))
        checks=dict(song_full_object=songs==expected,old_song_mapping=songs['songs']==old['songs'],runway_records_all_fields=bool(runway and runway['records']==expected_runway['records']),runway_other_metadata_equal=bool(runway and {k:v for k,v in runway.items() if k!='record_end'}=={k:v for k,v in expected_runway.items() if k!='record_end'}),end_correction=bool(runway and runway['record_end']==expected_runway['record_end']-1))
        idx=json.loads(index_path.read_text(encoding='utf-8-sig')); entry=next(e for e in idx['entries'] if e.get('id')=='root/raw/masterdata.bytes');master=decode_asset(entry,(d/'masterdata.bytes').read_bytes()); shifted=build_runway(idx,tables,b'\x99'*43+master,song_records(master));checks['shifted_real_master_test']=bool(runway and shifted['records']==runway['records'] and shifted['record_offset']==runway['record_offset']+43 and shifted['record_end']==runway['record_end']+43)
        checks['baseline_counts']=(report['localize_tables'],report['localize_texts'],report['identity_records'],report['localized_songs'],report.get('runway_records'))==(5759,145671,193,192,93)
        write_json(out/'regression-comparison.json',dict(checks=checks,passed=all(checks.values())));print(checks)
        return 0 if all(checks.values()) else 1
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python -m validation.regression HANDOFF_DIR NEW_OUTPUT_DIR')
    raise SystemExit(main(sys.argv[1],sys.argv[2]))
