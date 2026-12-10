"""Game-independent JSON/CSV and portable paths."""
import csv, json, os, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write('\n')
        except BaseException:
            f.close(); tmp.unlink(missing_ok=True); raise
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)

def write_csv(path, rows, fields):
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
