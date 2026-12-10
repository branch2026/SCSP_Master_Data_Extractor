import json, argparse, queue, threading, traceback, os, sys, subprocess, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
from common.io_utils import ROOT,write_json
from common.table_view import TableView
from common.master_view import MasterView
from common.report_view import format_report
from scsp_engine.pipeline import VERSION,extract
from scsp_engine.acquisition import acquire, NAMES

class App:
    def __init__(self,root):
        self.root=root;self.busy=False;self.events=queue.Queue();self.tables={};self.input_paths=[];self.log_lines=[];self.last_output=None;self.active_output=None;self.stage_label="等待开始"
        root.title('SCSP Master Data Extractor | '+VERSION);root.geometry('1120x760');root.minsize(840,560)
        root.protocol('WM_DELETE_WINDOW',self.close);style=ttk.Style(root)
        if 'clam' in style.theme_names():style.theme_use('clam')
        style.configure('Treeview',rowheight=25);style.configure('Header.TLabel',font=('Microsoft YaHei UI',17,'bold'))
        head=ttk.Frame(root,padding=(14,10));head.pack(fill='x');ttk.Label(head,text='SCSP Master Data Extractor',style='Header.TLabel').pack(anchor='w');ttk.Label(head,text=VERSION+'   |   DMM Windows 版   |   主数据获取与提取 / 样本结构解析').pack(anchor='w')
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True,padx=12,pady=(0,8));self.acquire_tab=ttk.Frame(self.tabs,padding=12);self.tabs.add(self.acquire_tab,text='主数据获取');self.setup=ttk.Frame(self.tabs,padding=12);self.tabs.add(self.setup,text='提取任务')
        self.masterview=MasterView(self.tabs);self.tabs.add(self.masterview,text='主数据表');self.browser=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.browser,text='本地化数据表');self.songs=TableView(self.tabs,['code','id','title','artist','reading'],['内部代码','歌曲 ID','官方名称','演唱者','读音']);self.tabs.add(self.songs,text='歌曲信息');self.runway=TableView(self.tabs,['record_id','runway_id','song_id','title','audio_code','audio_resource','audio_bytes','cover_candidate','cover_status','audio_file','cover_file','unknown_integer','unknown_flag'],['记录 ID','推定组 ID','歌曲 ID','名称','音频代码','音频资源','字节数','候选封面','封面状态','音频文件标识','封面文件标识','未知整数','未知标志']);self.tabs.add(self.runway,text='SHINY RUNWAY');self.logtab=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.logtab,text='日志与报告')
        self.vars=[tk.StringVar() for _ in range(4)];self.vars[3].set(str(ROOT/'output'/datetime.now().strftime('%Y%m%d_%H%M%S')))
        for i,label in enumerate(['资源索引 scsp-index.json','原始 masterdata.bytes','原始 localizetext.bytes','输出目录（新建或空目录）']):
            ttk.Label(self.setup,text=label).grid(row=i,column=0,sticky='w',pady=8,padx=(0,10));ttk.Entry(self.setup,textvariable=self.vars[i]).grid(row=i,column=1,sticky='ew');ttk.Button(self.setup,text='浏览…',command=lambda i=i:self.pick(i)).grid(row=i,column=2,padx=6)
        self.unit_var=tk.StringVar()
        ttk.Label(self.setup,text='编队研究 ZIP（可选）').grid(row=4,column=0,sticky='w',pady=8,padx=(0,10));ttk.Entry(self.setup,textvariable=self.unit_var).grid(row=4,column=1,sticky='ew');ttk.Button(self.setup,text='浏览…',command=self.pick_unit).grid(row=4,column=2,padx=6)
        self.setup.columnconfigure(1,weight=1)
        actions=ttk.Frame(self.setup);actions.grid(row=5,column=1,columnspan=2,sticky='w',pady=10)
        self.start=ttk.Button(actions,text='开始解码与提取',command=self.start_job);self.start.pack(side='left')
        self.open_button=ttk.Button(actions,text='打开输出目录',command=self.open_output,state='disabled');self.open_button.pack(side='left',padx=8)
        self.new_button=ttk.Button(actions,text='新建输出路径',command=self.new_output);self.new_button.pack(side='left')
        self.progress=ttk.Progressbar(self.setup,mode='determinate',maximum=8,value=0);self.progress.grid(row=6,column=0,columnspan=3,sticky='ew',pady=5)
        self.progress_text=tk.StringVar(value='等待开始 · 0%');ttk.Label(self.setup,textvariable=self.progress_text).grid(row=7,column=0,columnspan=3,sticky='w')
        self.summary=tk.StringVar(value='请选择同一资源版本的三份文件。master-raw.zip 请先解压。');ttk.Label(self.setup,textvariable=self.summary,wraplength=900,justify='left').grid(row=8,column=0,columnspan=3,sticky='w',pady=12)
        ttk.Label(self.setup,text='说明：同游戏版本自动验证主数据结构；验证失败保留有限提取，详情见日志。\n字段语义与资源运行时绑定仍需验证。\n封面仅为索引匹配候选，尚未验证游戏运行时绑定。编队 ZIP 为可选原始研究结果；不选仍可提取。\n本页面不联网；不修改游戏文件。',wraplength=780).grid(row=9,column=0,columnspan=3,sticky='w',pady=10)
        self.browser_pane=ttk.Panedwindow(self.browser,orient='horizontal');self.browser_pane.pack(fill='both',expand=True)
        left=ttk.Frame(self.browser_pane,padding=(0,0,4,0));self.browser_pane.add(left,weight=1)
        ttk.Label(left,text='表名称搜索（回车）').pack(anchor='w');self.tq=tk.StringVar();e=ttk.Entry(left,textvariable=self.tq,width=30);e.pack(fill='x',pady=4);e.bind('<Return>',lambda e:self.refresh_tables())
        searchbar=ttk.Frame(left);searchbar.pack(fill='x');ttk.Button(searchbar,text='筛选表',command=self.refresh_tables).pack(side='left',expand=True,fill='x');ttk.Button(searchbar,text='清除',command=self.clear_table_search).pack(side='left',padx=(4,0))
        self.table_stats=tk.StringVar(value='0 / 0 表 · 0 文本');ttk.Label(left,textvariable=self.table_stats).pack(anchor='w',pady=4)
        lst=ttk.Frame(left);lst.pack(fill='both',expand=True,pady=5);lst.rowconfigure(0,weight=1);lst.columnconfigure(0,weight=1)
        self.tablelist=tk.Listbox(lst,width=35,exportselection=False);self.tablelist.grid(row=0,column=0,sticky='nsew');scroll=ttk.Scrollbar(lst,command=self.tablelist.yview);scroll.grid(row=0,column=1,sticky='ns');sx=ttk.Scrollbar(lst,orient='horizontal',command=self.tablelist.xview);sx.grid(row=1,column=0,sticky='ew');self.tablelist.config(yscrollcommand=scroll.set,xscrollcommand=sx.set);self.tablelist.bind('<<ListboxSelect>>',self.select_table)
        self.table_names=[];self.selected_name=None;self.textview=TableView(self.browser_pane,['id','text'],['记录 ID','文本']);self.browser_pane.add(self.textview,weight=3)
        self.current_table=tk.StringVar(value='未选择数据表');ttk.Label(left,textvariable=self.current_table,wraplength=300,justify='left').pack(anchor='w')
        self.logtext=tk.Text(self.logtab,wrap='word',state='disabled');self.logtext.pack(side='left',fill='both',expand=True);ls=ttk.Scrollbar(self.logtab,command=self.logtext.yview);ls.pack(side='right',fill='y');self.logtext.config(yscrollcommand=ls.set)
        self.build_acquisition();self.status=tk.StringVar(value='就绪');ttk.Label(root,textvariable=self.status,padding=(12,3)).pack(fill='x');root.after(100,self.poll)
    def build_acquisition(self):
        f=self.acquire_tab;f.columnconfigure(1,weight=1)
        self.acq_vars=[tk.StringVar(value=x) for x in ('',str(ROOT/'master-raw'/datetime.now().strftime('%Y%m%d_%H%M%S')))];self.acq_result=None;self.acq_active=None
        self.acq_entries=[];self.acq_picks=[]
        for i,label in enumerate(('资源索引 scsp-index.json','主数据保存目录（新建或空目录）')):
            ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=8,padx=(0,10));e=ttk.Entry(f,textvariable=self.acq_vars[i]);e.grid(row=i,column=1,sticky='ew');self.acq_entries.append(e)
            b=ttk.Button(f,text='浏览…',command=lambda i=i:self.acq_pick(i));b.grid(row=i,column=2,padx=6);self.acq_picks.append(b)
        self.acq_list=ttk.Treeview(f,columns=('name','size','state'),show='headings',height=3)
        for col,label,width in [('name','原始文件',240),('size','文件大小',150),('state','获取状态',420)]:
            self.acq_list.heading(col,text=label);self.acq_list.column(col,width=width)
        self.acq_list.grid(row=2,column=0,columnspan=3,sticky='ew',pady=8)
        for n in NAMES:self.acq_list.insert('','end',iid=n,values=(n,'—','等待获取'))
        actions=ttk.Frame(f);actions.grid(row=3,column=0,columnspan=3,sticky='w',pady=8)
        self.acq_start=ttk.Button(actions,text='开始获取主数据',command=self.start_acquisition);self.acq_start.pack(side='left')
        self.acq_open=ttk.Button(actions,text='打开保存目录',state='disabled',command=self.open_acquisition);self.acq_open.pack(side='left',padx=8)
        self.acq_new=ttk.Button(actions,text='新建保存路径',command=self.new_acquisition);self.acq_new.pack(side='left')
        self.acq_transfer=ttk.Button(actions,text='转到提取任务',state='disabled',command=self.transfer_acquisition);self.acq_transfer.pack(side='left',padx=8)
        self.acq_progress=ttk.Progressbar(f,maximum=100,mode='determinate');self.acq_progress.grid(row=4,column=0,columnspan=3,sticky='ew',pady=5)
        self.acq_text=tk.StringVar(value='等待开始 · 0%');ttk.Label(f,textvariable=self.acq_text).grid(row=5,column=0,columnspan=3,sticky='w')
        self.acq_summary=tk.StringVar(value='仅获取索引对应版本的两份原始主数据，不自动提取。');ttk.Label(f,textvariable=self.acq_summary,wraplength=900,justify='left').grid(row=6,column=0,columnspan=3,sticky='w',pady=12)
        ttk.Label(f,text='根据资源索引，从 SCSP 游戏 CDN 获取对应版本的两份原始主数据。\n保存原始加密字节，不覆盖游戏或已有文件；获取成功后可转到提取任务。',wraplength=900,justify='left').grid(row=7,column=0,columnspan=3,sticky='w')
    def acq_pick(self,i):
        if self.busy:return
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json'),('全部文件','*.*')]) if i==0 else filedialog.askdirectory(parent=self.root)
        if p:self.acq_vars[i].set(p)
    def new_acquisition(self):
        if self.busy:return
        base=ROOT/'master-raw'/datetime.now().strftime('%Y%m%d_%H%M%S');p=base;n=1
        while p.exists():p=base.with_name(base.name+f'_{n}');n+=1
        self.acq_vars[1].set(str(p))
    def open_acquisition(self):
        if not self.acq_result:return
        p=self.acq_result[1]
        try:
            if not p.is_dir():raise OSError('保存目录不存在')
            if os.name=='nt':os.startfile(str(p))
            elif sys.platform=='darwin':subprocess.Popen(['open',str(p)])
            else:subprocess.Popen(['xdg-open',str(p)])
        except OSError as e:messagebox.showerror('打开目录失败',str(e),parent=self.root)
    def transfer_acquisition(self):
        if self.busy or not self.acq_result:return
        import hashlib
        index,dest,report=self.acq_result
        try:
            if hashlib.sha256(index.read_bytes()).hexdigest()!=report['index_sha256']:raise ValueError('资源索引已改变')
            for record in report['files']:
                if hashlib.sha256((dest/record['name']).read_bytes()).hexdigest()!=record['raw_sha256']:raise ValueError('已获取文件发生变化：'+record['name'])
        except (OSError,ValueError) as e:messagebox.showerror('无法转入',str(e),parent=self.root);return
        for v,p in zip(self.vars,(index,dest/NAMES[0],dest/NAMES[1])):v.set(str(p))
        self.tabs.select(self.setup);self.status.set('已填入原始文件路径，请开始解码与提取')
    def lock_acquisition(self,locked):
        for w in (self.acq_start,self.acq_new,*self.acq_entries,*self.acq_picks):w.config(state='disabled' if locked else 'normal')
        for w in (self.acq_open,self.acq_transfer):w.config(state='normal' if self.acq_result and not locked else 'disabled')
    def start_acquisition(self):
        if self.busy:return
        index,dest=[v.get().strip() for v in self.acq_vars]
        if not index or not Path(index).is_file() or not dest:
            messagebox.showerror('输入错误','请选择资源索引和保存目录',parent=self.root);return
        self.acq_result=None;self.acq_active=(Path(index).resolve(),Path(dest).absolute());self.busy=True;self.lock_acquisition(True);self.start.config(state='disabled');self.new_button.config(state='disabled');self.acq_progress['value']=0;self.acq_text.set('读取索引 · 0%');self.acq_summary.set('正在获取并校验两份原始文件……');self.status.set('正在获取主数据……')
        for n in NAMES:self.acq_list.item(n,values=(n,'—','等待获取'))
        def worker():
            try:
                report=acquire(index,dest,log=lambda s:self.events.put(('log','[获取] '+s)),progress=lambda *v:self.events.put(('acq_progress',v)))
                self.events.put(('acq_done',report))
            except Exception:self.events.put(('acq_error',traceback.format_exc()))
        threading.Thread(target=worker,daemon=True).start()
    def acquisition_event(self,kind,value):
        if kind=='acq_progress':
            done,total,name,state,received,size,speed=value;p=min(99,int(done/total*100));self.acq_progress['value']=p
            speed_text=f'{speed/1024/1024:.2f} MiB/s' if speed>=1024*1024 else f'{speed/1024:.1f} KiB/s'
            if state=='等待获取':self.acq_list.item(name,values=(name,f'{size:,} B',state));return
            self.acq_text.set(f'{name} · {state} · {p}% · {done:,}/{total:,} B · {speed_text}')
            self.acq_list.item(name,values=(name,f'{size:,} B',f'{state} · {received:,}/{size:,} B'));return
        self.busy=False;self.start.config(state='normal');self.new_button.config(state='normal')
        if kind=='acq_error':
            for n in NAMES:
                vals=self.acq_list.item(n,'values')
                if '等待获取' not in vals[2]:self.acq_list.item(n,values=(n,vals[1],'未保存（任务失败）'))
            self.acq_text.set('获取失败');self.acq_summary.set('获取失败，详情见日志；未发布新的完整结果。');self.status.set('主数据获取失败');self.log('[ERROR] '+value);self.lock_acquisition(False);messagebox.showerror('获取失败',value.strip().splitlines()[-1],parent=self.root);return
        index,dest=self.acq_active;self.acq_result=(index,dest,value);self.acq_vars[1].set(str(dest))
        self.input_paths.extend([index,dest/NAMES[0],dest/NAMES[1],dest/'acquisition-report.json'])
        for view in (self.textview,self.songs,self.runway,self.masterview):view.protected_paths.update(self.input_paths)
        self.masterview.view.protected_paths.update(self.input_paths)
        for r in value['files']:self.acq_list.item(r['name'],values=(r['name'],f'{r["raw_bytes"]:,} B','已保存'))
        self.acq_progress['value']=100;self.acq_text.set('获取成功 · 100%');self.status.set('主数据获取成功 | PASS_RAW_ACQUISITION');self.acq_summary.set(f"游戏 {value['game_version']} / 资源 {value['resource_version']}\n保存：{dest}\n原始文件已校验，可点击转到提取任务。")
        self.log('[PASS] 主数据获取完成（未执行解析）');self.lock_acquisition(False)
    def new_output(self):
        if self.busy:return
        base=ROOT/'output'/datetime.now().strftime('%Y%m%d_%H%M%S')
        path=base; n=1
        while path.exists():
            path=base.with_name(base.name+f'_{n}');n+=1
        self.vars[3].set(str(path))
    def open_output(self):
        path=self.last_output
        if not path or not path.is_dir():
            messagebox.showerror('打开目录','最近一次完成的输出目录不存在',parent=self.root);return
        try:
            if os.name=='nt':os.startfile(str(path))
            elif sys.platform=='darwin':subprocess.Popen(['open',str(path)])
            else:subprocess.Popen(['xdg-open',str(path)])
        except OSError as e:messagebox.showerror('打开目录失败',str(e),parent=self.root)
    def pick(self,i):
        if self.busy:return
        p=filedialog.askdirectory(parent=self.root) if i==3 else filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json'),('全部文件','*.*')] if i==0 else [('BYTES','*.bytes'),('全部文件','*.*')]);
        if p:self.vars[i].set(p)
    def pick_unit(self):
        if self.busy:return
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('ZIP','*.zip'),('全部文件','*.*')])
        if p:self.unit_var.set(p)
    def log(self,s):
        line=datetime.now().strftime('%H:%M:%S ') + s; self.log_lines.append(line);self.logtext.config(state='normal');self.logtext.insert('end',line+'\n');self.logtext.see('end');self.logtext.config(state='disabled')
    def start_job(self):
        if self.busy:return
        args=[v.get().strip() for v in self.vars]
        if not all(args) or not all(Path(x).is_file() for x in args[:3]):messagebox.showerror('输入错误','请选择三份存在的原始文件和输出目录');return
        unit_zip=self.unit_var.get().strip() or None
        if unit_zip and not Path(unit_zip).is_file():messagebox.showerror('输入错误','请选择存在的编队研究 ZIP，或清空该栏');return
        self.input_paths.extend(Path(x).resolve() for x in args[:3]+([unit_zip] if unit_zip else []));
        for view in (self.textview,self.songs,self.runway,self.masterview):view.protected_paths.update(self.input_paths)
        self.masterview.view.protected_paths.update(self.input_paths)
        self.active_output=Path(args[3]).resolve();self.busy=True;self.lock_acquisition(True);self.start.config(state='disabled');self.open_button.config(state='disabled');self.new_button.config(state='disabled');self.progress['value']=0;self.stage_label='验证输入';self.progress_text.set('验证输入 · 0%');self.status.set('正在提取……');self.summary.set('正在读取并验证原始文件。');self.log('[INFO] 开始任务')
        def worker():
            try:
                result=extract(*args,unit_zip=unit_zip,log=lambda s:self.events.put(('log',s)),progress=lambda step,label:self.events.put(('progress',(step,label))))
                path=Path(args[3])/'master-tables.json'
                master_tables=json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
                self.events.put(('done',(*result,master_tables)))
            except Exception:self.events.put(('error',traceback.format_exc()))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=='log':self.log('[INFO] '+value);continue
                if kind.startswith('acq_'):self.acquisition_event(kind,value);continue
                if kind=='progress':
                    step,self.stage_label=value
                    self.progress['value']=step
                    self.progress_text.set(f'{self.stage_label} · {int(step/8*100)}%（阶段进度）')
                    continue
                self.busy=False;self.lock_acquisition(False);self.start.config(state='normal');self.new_button.config(state='normal')
                if self.last_output:self.open_button.config(state='normal')
                if kind=='error':
                    self.log('[ERROR] '+value);self.status.set('失败');self.progress_text.set('失败阶段：'+self.stage_label);self.summary.set('提取失败，详情见日志。旧浏览结果（如有）不会被更新。打开输出目录仍指向最近一次完成的任务。');messagebox.showerror('提取失败',value.strip().splitlines()[-1]);continue
                self.tables,songs,runway,report,master_tables=value
                self.last_output=self.active_output;self.vars[3].set(str(self.last_output));self.open_button.config(state='normal')
                for view in (self.textview,self.songs,self.runway):
                    view.protected_paths.update(p.resolve() for p in self.last_output.iterdir() if p.is_file())
                self.masterview.load(master_tables,set(self.input_paths)|{p.resolve() for p in self.last_output.iterdir() if p.is_file()})
                self.tq.set('');self.selected_name=None;self.refresh_tables()
                self.songs.load([dict(code=k,**v) for k,v in songs['songs'].items()]);self.runway.load(runway['records'] if runway else [])
                good=report['status'] in ('PASS_LIMITED_SCOPE','PASS_STRUCTURAL_SAMPLE');state='提取成功（样本结构解析，关联仍待验证）' if report['status']=='PASS_STRUCTURAL_SAMPLE' else '提取成功（有限解析范围）' if good else '部分完成（RUNWAY 未解析）'
                self.progress['value']=8;self.progress_text.set(state+' · 100%（阶段完成）');self.status.set(state+' | '+report['status'])
                self.summary.set(f"游戏 {report['game_version']} / 资源 {report['resource_version']}\n本地化 {report['localize_tables']:,} 表 / {report['localize_texts']:,} 文本\n歌曲身份 {report['identity_records']} / 有名称 {report['localized_songs']} / RUNWAY {report.get('runway_records','未解析')}\n主数据 {report.get('master_tables',0)} 表 / {report.get('master_records',0):,} 记录 · {report.get('master_status','')}\n{state}\n输出：{self.last_output}")
                if report.get('formation_evidence'):
                    ev=report['formation_evidence'];self.summary.set(self.summary.get()+f"\n编队配置 {ev['verified_song_payloads']} 首 / {ev['counts'].get('members',0)} 成员（候选，非运行时验证）")
                    if ev['missing_song_targets']:self.summary.set(self.summary.get()+f"；缺少 {len(ev['missing_song_targets'])} 份已定位配置")
                if report.get('formation_error'):
                    self.summary.set(self.summary.get()+'\n编队 ZIP 校验失败，主数据已保留；详情见日志。')
                    self.status.set(self.status.get()+' | 编队未导出')
                self.log(('[PASS] ' if good else '[WARNING] ')+state+'\n'+format_report(report))
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def clear_table_search(self):
        self.tq.set('');self.refresh_tables()
    def refresh_tables(self):
        q=self.tq.get().casefold().strip();old=self.selected_name
        self.table_names=sorted(k for k in self.tables if q in k.casefold());self.tablelist.delete(0,'end');self.tablelist.insert('end',*self.table_names)
        self.table_stats.set(f'{len(self.table_names):,} / {len(self.tables):,} 表 · {sum(map(len,self.tables.values())):,} 文本')
        self.selected_name=None
        if self.table_names:
            n=self.table_names.index(old) if old in self.table_names else 0
            self.tablelist.selection_set(n);self.tablelist.see(n);self.select_table()
        else:self.current_table.set('无匹配数据表');self.textview.load([])
    def select_table(self,event=None):
        sel=self.tablelist.curselection()
        if sel:
            name=self.table_names[sel[0]]
            if name==self.selected_name:return
            self.selected_name=name;self.current_table.set(name+f'（{len(self.tables[name]):,} 条）');self.textview.load([dict(id=k,text=v) for k,v in self.tables[name].items()])
    def close(self):
        if self.busy:messagebox.showinfo('任务运行中','请等待当前任务结束后退出。');return
        self.root.destroy()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cli',action='store_true');parser.add_argument('--index');parser.add_argument('--master');parser.add_argument('--locale');parser.add_argument('--output');parser.add_argument('--unit-zip');a=parser.parse_args()
    if a.cli:
        if not all((a.index,a.master,a.locale,a.output)):parser.error('CLI requires --index --master --locale --output')
        *_,report=extract(a.index,a.master,a.locale,a.output,unit_zip=a.unit_zip);return 3 if report.get('formation_error') else 0 if report['status'] in ('PASS_LIMITED_SCOPE','PASS_STRUCTURAL_SAMPLE') else 2
    root=tk.Tk();App(root);root.mainloop();return 0
if __name__=='__main__':raise SystemExit(main())
