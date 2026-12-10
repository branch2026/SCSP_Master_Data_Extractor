"""GUI browser smoke using genuine extraction output (not mock table rows)."""
import json,sys,tkinter as tk
from pathlib import Path
from app import App
p=Path(sys.argv[1]); tables=json.loads((p/'master-tables.json').read_text());report=json.loads((p/'extraction-report.json').read_text())
root=tk.Tk();app=App(root);root.update()
try:
    app.masterview.load(tables);app.tabs.select(app.masterview);root.update()
    assert len(app.masterview.tables)==183 and sum(t['count'] for t in tables.values())==report['master_records']
    app.masterview.query.set('Costumes');app.masterview.refresh();root.update()
    assert app.masterview.selected=='Costumes' and len(app.masterview.view.rows)==tables['Costumes']['count']
    app.masterview.view.sort('Id');assert app.masterview.view.filtered[0]['Id']==min(r['Id'] for r in app.masterview.view.rows)
    print('PASS: real 20006600 table data, 183 tables, table selection and numeric sort in Linux Tk GUI')
finally:root.destroy()
