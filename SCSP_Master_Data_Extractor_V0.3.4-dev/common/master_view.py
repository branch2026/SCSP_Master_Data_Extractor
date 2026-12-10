"""Display parsed Master Data only; candidate field names and offsets retained."""
import tkinter as tk
from tkinter import ttk
from .table_view import TableView

class MasterView(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent,padding=8)
        self.tables={};self.names=[];self.selected=None;self.protected_paths=set()
        self.pane=ttk.Panedwindow(self,orient='horizontal');self.pane.pack(fill='both',expand=True)
        left=ttk.Frame(self.pane,padding=(0,0,4,0));self.pane.add(left,weight=1)
        ttk.Label(left,text='主数据表名称搜索（回车）').pack(anchor='w');self.query=tk.StringVar();entry=ttk.Entry(left,textvariable=self.query,width=29);entry.pack(fill='x',pady=4);entry.bind('<Return>',lambda _:self.refresh())
        bar=ttk.Frame(left);bar.pack(fill='x');ttk.Button(bar,text='筛选表',command=self.refresh).pack(side='left',fill='x',expand=True);ttk.Button(bar,text='清除',command=self.clear).pack(side='left',padx=4)
        self.stats=tk.StringVar(value='尚未提取主数据');ttk.Label(left,textvariable=self.stats,wraplength=290).pack(anchor='w',pady=4)
        frame=ttk.Frame(left);frame.pack(fill='both',expand=True);frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        self.listbox=tk.Listbox(frame,width=34,exportselection=False);self.listbox.grid(row=0,column=0,sticky='nsew');y=ttk.Scrollbar(frame,command=self.listbox.yview);y.grid(row=0,column=1,sticky='ns');x=ttk.Scrollbar(frame,orient='horizontal',command=self.listbox.xview);x.grid(row=1,column=0,sticky='ew');self.listbox.configure(yscrollcommand=y.set,xscrollcommand=x.set);self.listbox.bind('<<ListboxSelect>>',self.select)
        self.caption=tk.StringVar(value='字段名来自 Metadata；布局为真实样本验证的候选结构。');ttk.Label(left,textvariable=self.caption,wraplength=290,justify='left').pack(anchor='w',pady=4)
        self.right=ttk.Frame(self.pane);self.pane.add(self.right,weight=3);self.view=None
        self.show_table(None)
    def clear(self):self.query.set('');self.refresh()
    def load(self,tables,protected=()):
        self.tables=tables;self.protected_paths.update(protected);self.query.set('');self.selected=None;self.refresh()
    def refresh(self):
        q=self.query.get().strip().casefold();old=self.selected
        self.names=[k for k,v in self.tables.items() if q in k.casefold() or q in v['type_candidate'].casefold()]
        self.listbox.delete(0,'end');self.listbox.insert('end',*[f"{k} ({self.tables[k]['count']:,})" for k in self.names]);self.stats.set(f"{len(self.names):,} / {len(self.tables):,} 表 · {sum(t['count'] for t in self.tables.values()):,} 记录")
        self.selected=None
        if self.names:
            n=self.names.index(old) if old in self.names else 0;self.listbox.selection_set(n);self.listbox.see(n);self.select()
        else:self.show_table(None)
    def select(self,event=None):
        sel=self.listbox.curselection()
        if sel:
            name=self.names[sel[0]]
            if name!=self.selected:self.show_table(name)
    def show_table(self,name):
        self.selected=name
        if self.view is not None:self.view.destroy()
        table=self.tables.get(name,{})
        rows=[dict(r['values'],__byte_offset=r['offset'],__end_exclusive=r['end']) for r in table.get('rows',[])]
        fields=list(rows[0]) if rows else ['__byte_offset']
        labels=[{'__byte_offset':'字节偏移','__end_exclusive':'结束偏移（不含）'}.get(k,k) for k in fields]
        self.view=TableView(self.right,fields,labels);self.view.pack(fill='both',expand=True);self.view.protected_paths.update(self.protected_paths);self.view.load(rows)
        if name:self.caption.set(f"{table['type_candidate']}\n记录：{table['count']:,} · 字段：{table['member_count']}\n偏移：{table['collection_offset']}–{table['end_exclusive']}\n字段语义、实际运行规则仍需验证。")
        else:self.caption.set('没有匹配的已解析表。仅显示真实数据，不显示未支持版本的空表。')
