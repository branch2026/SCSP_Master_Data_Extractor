"""Interactive widget smoke test with real data; run with a graphical display.
Usage: python -m validation.gui_smoke HANDOFF_DIR NEW_OUTPUT_DIR
"""
import csv, json, sys, tempfile, time, zipfile, tkinter as tk
from pathlib import Path
from unittest.mock import patch
from app import App
from common.table_view import TableView


def main(base, output):
    base, output = Path(base), Path(output).resolve()
    assert not output.exists()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        with zipfile.ZipFile(base/'01_原始游戏数据/master-raw.zip') as z:
            for n in ('masterdata.bytes','localizetext.bytes'):
                (td/n).write_bytes(z.read(n))
        root=tk.Tk(); app=App(root); root.update()
        errors=[]
        root.report_callback_exception=lambda *args: errors.append(args)
        def wait():
            deadline=time.monotonic()+90
            while app.busy and time.monotonic()<deadline:
                root.update();time.sleep(.02)
            root.update();assert not app.busy and not errors,errors
        try:
            assert all(not v.get() for v in app.vars[:3])
            for v,p in zip(app.vars,[base/'01_原始游戏数据/scsp-index.json',td/'masterdata.bytes',td/'localizetext.bytes',output]):v.set(str(p))
            app.start.invoke();wait()
            assert len(app.tables)==5759 and len(app.songs.rows)==192 and len(app.runway.rows)==93
            assert float(app.progress['value'])==8 and '100%' in app.progress_text.get()
            assert app.last_output==output and Path(app.vars[3].get())==output
            assert app.selected_name==app.table_names[0] and app.tablelist.curselection()==(0,)
            assert len(app.masterview.tables)==183 and sum(t['count'] for t in app.masterview.tables.values())==106258
            app.tabs.select(app.masterview);root.update();app.masterview.query.set('CostumeResources');app.masterview.refresh();root.update();assert len(app.masterview.view.rows)==1617
            v=app.masterview.view;v.sort('Id');assert v.filtered[0]['Id']==min(r['Id'] for r in v.rows);v.query.set('_0128_01FRLB');v.filter();assert len(v.filtered)==1 and v.filtered[0]['Id']==128;v.tree.selection_set('0');root.update();v.copy_record();assert '_0128_01FRLB' in root.clipboard_get();v.export_to(td/'master-filtered.json');assert json.loads((td/'master-filtered.json').read_text())[0]['Id']==128
            try:v.export_to(output/'master-tables.json')
            except ValueError:pass
            else:raise AssertionError('master output protection')
            print('PASS Master Data GUI: 183 tables, search, sort, copy, export and output protection')
            print('PASS real GUI extraction, automatic table selection, completed progress and exact output path')
            app.tabs.select(app.browser);root.update()
            before=app.browser_pane.sashpos(0);app.browser_pane.sashpos(0,before+40);root.update();assert app.browser_pane.sashpos(0)>before
            before=app.textview.pane.sashpos(0);app.textview.pane.sashpos(0,before-30);root.update();assert app.textview.pane.sashpos(0)<before
            app.tq.set('MLMUSIC_NAME');app.refresh_tables();root.update()
            assert app.selected_name=='mlMusic_Name';assert len(app.textview.rows)>0
            app.textview.query.set('Ambitious Eve');app.textview.filter();assert len(app.textview.filtered)>=1
            app.textview.tree.selection_set('0');root.update();app.textview.copy_text();assert 'Ambitious Eve' in ' '.join(root.clipboard_get().split())
            app.textview.copy_record();assert 'Ambitious Eve' in ' '.join(root.clipboard_get().split())
            app.tq.set('does_not_exist___');app.refresh_tables();assert not app.textview.rows and not app.table_names
            app.clear_table_search();assert len(app.table_names)==5759
            print('PASS both pane sashes, table filter, text filter, copy and empty result')
            app.tabs.select(app.songs);root.update();v=app.songs
            v.sort('id');assert [r['id'] for r in v.filtered]==sorted(r['id'] for r in v.rows)
            v.sort('id');assert [r['id'] for r in v.filtered]==sorted((r['id'] for r in v.rows),reverse=True)
            v.query.set('ノクチル');v.filter();assert v.filtered and all(any('ノクチル' in str(x) for x in r.values()) for r in v.filtered)
            for ext in ['json','csv']:v.export_to(td/f'songs.{ext}')
            assert json.loads((td/'songs.json').read_text())==v.filtered
            with (td/'songs.csv').open(encoding='utf-8-sig',newline='') as f:assert len(list(csv.DictReader(f)))==len(v.filtered)
            for p in (td/'masterdata.bytes',output/'song-names.json'):
                try:v.export_to(p)
                except ValueError:pass
                else:raise AssertionError('protected path not rejected')
            app.tabs.select(app.runway);root.update();app.runway.export_to(td/'runway.csv')
            with (td/'runway.csv').open(encoding='utf-8-sig',newline='') as f:
                rows=list(csv.DictReader(f));assert len(rows)==93;assert set(app.runway.rows[0])<=set(rows[0])
            print('PASS numeric sorting, Japanese search, JSON and CSV export, protected paths, all RUNWAY fields')
            page=TableView(root,['id','text']);page.load([dict(id=i,text=f'row {i}') for i in range(701)])
            assert page.pages==3 and len(page.tree.get_children())==300 and page.prev.instate(['disabled'])
            page.move(1);assert page.page==1;page.move(1);assert len(page.tree.get_children())==101 and page.next.instate(['disabled'])
            page.export_to(td/'all-pages.json');assert len(json.loads((td/'all-pages.json').read_text()))==701
            page.destroy();print('PASS synthetic 701-row pagination and full-filter export')
            # Verify launch target without opening host file manager.
            with patch('app.subprocess.Popen') as popen:
                app.open_button.invoke();assert popen.call_args.args[0][-1]==str(output)
            app.new_button.invoke();assert Path(app.vars[3].get())!=output
            with patch('app.subprocess.Popen') as popen:
                app.open_button.invoke();assert popen.call_args.args[0][-1]==str(output)
            assert '提取结果摘要' in app.logtext.get('1.0','end')
            # Repeat with existing output, force real pipeline failure.
            app.vars[3].set(str(output));
            with patch('app.messagebox.showerror') as dialog:
                app.start.invoke();wait();assert dialog.called
            assert float(app.progress['value'])<8 and '失败' in app.progress_text.get() and app.last_output==output and len(app.songs.rows)==192
            assert not errors
            print('PASS output opener target (mocked), new path, readable report, actual failed repeat preserves last result')
        finally:root.destroy()
    print('GUI_SMOKE_PASS')

if __name__=='__main__':main(*sys.argv[1:])
