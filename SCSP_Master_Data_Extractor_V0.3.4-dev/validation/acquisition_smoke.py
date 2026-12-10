"""Real handoff bytes via injected CDN transport; no local acquisition UI.
No actual CDN request; GUI runs under a display (Xvfb supported).
Usage: python -m validation.acquisition_smoke HANDOFF_DIR NEW_OUTPUT_DIR
"""
import hashlib, io, json, sys, time, tkinter as tk, zipfile
from pathlib import Path
from unittest.mock import patch
from app import App
from scsp_engine.acquisition import acquire, load_plan, NAMES, CDN

class Response(io.BytesIO):
    def getcode(self):return 200
    def read(self,n=-1):raise AssertionError('read1 required')
    def read1(self,n=-1):return super().read(n)
class Transport:
    def __init__(self,raw):self.raw=raw;self.urls=[];self.closed=False
    def open(self,url,timeout=20):self.urls.append(url);return Response(self.raw[url.rsplit('/',1)[-1]])
    def close(self):self.closed=True

def main(base,output):
    base=Path(base);output=Path(output).resolve();output.mkdir(exist_ok=False)
    index=base/'01_原始游戏数据/scsp-index.json';plan=load_plan(index);raw={}
    with zipfile.ZipFile(base/'01_原始游戏数据/master-raw.zip') as z:
        for e in plan['entries']:
            key=e['file'];raw[key]=z.read(e['name'])
    root=tk.Tk();a=App(root);root.update();errors=[];root.report_callback_exception=lambda *args:errors.append(args)
    def wait():
        deadline=time.monotonic()+45
        while a.busy and time.monotonic()<deadline:root.update();time.sleep(.02)
        root.update();assert not a.busy and not errors,errors
    def run(dest):
        a.acq_vars[0].set(str(index));a.acq_vars[1].set(str(dest));a.acq_start.invoke();wait()
    def verify(dest):
        assert a.acq_result and a.acq_result[1]==dest and float(a.acq_progress['value'])==100
        for e in plan['entries']:assert (dest/e['name']).read_bytes()==raw[e['file']]
        assert not a.tables # fetching must not automatically extract
    try:
        assert [a.tabs.tab(t,'text') for t in a.tabs.tabs()]==['主数据获取','提取任务','主数据表','本地化数据表','歌曲信息','SHINY RUNWAY','日志与报告']
        assert all(not v.get() for v in a.vars[:3]) and not a.acq_vars[0].get()
        assert len(a.acq_vars)==2 and not hasattr(a,'acq_mode')
        t=Transport(raw);dest=output/'cdn-raw';a.tabs.select(a.acquire_tab)
        with patch('app.acquire',side_effect=lambda *args,**kw:acquire(*args,**kw,transport_factory=lambda _:t)):run(dest)
        verify(dest);assert a.acq_list.item(NAMES[0],'values')[2]=='已保存'
        with patch('app.subprocess.Popen') as opener:a.acq_open.invoke();assert opener.call_args.args[0][-1]==str(dest)
        assert t.closed and t.urls==[f'{CDN}/{e["file"][:2]}/{e["file"]}' for e in plan['entries']]
        a.acq_transfer.invoke();assert Path(a.vars[1].get())==dest/NAMES[0]
        a.vars[3].set(str(output/'extracted'));a.start.invoke();wait();assert len(a.tables)==5759 and len(a.songs.rows)==192 and len(a.runway.rows)==93
        print('PASS injected CDN transport with real raw bytes, two exact URLs, transfer and real extraction')
        # Failure must not replace files or publish a new successful acquisition.
        a.tabs.select(a.acquire_tab);before=(dest/NAMES[0]).read_bytes()
        with patch('app.messagebox.showerror') as dialog:run(dest);assert dialog.called
        assert a.acq_result is None and a.acq_transfer.instate(['disabled']) and (dest/NAMES[0]).read_bytes()==before and len(a.songs.rows)==192
        print('PASS failed acquisition does not overwrite previous files or replace prior parsed view')
        import urllib.error
        bad=Transport(raw);original=bad.open
        def fail_second(url,timeout=20):
            if url.endswith(plan['entries'][1]['file']):raise urllib.error.HTTPError(url,403,'denied',{},None)
            return original(url,timeout)
        bad.open=fail_second;dest=output/'failed-raw'
        with patch('app.acquire',side_effect=lambda *args,**kw:acquire(*args,**kw,transport_factory=lambda _:bad)),patch('app.messagebox.showerror') as dialog:
            run(dest);assert dialog.called
        assert not dest.exists() and a.acq_transfer.instate(['disabled']) and all('未保存' in a.acq_list.item(n,'values')[2] for n in NAMES)
        assert 'HTTP 403' in a.logtext.get('1.0','end') and not list(output.glob('.scsp-acq-*'))
        print('PASS second-file failure reports unsaved status, HTTP diagnostics and no staged residue')
    finally:root.destroy()
    print('ACQUISITION_SMOKE_PASS')
if __name__=='__main__':main(*sys.argv[1:])
