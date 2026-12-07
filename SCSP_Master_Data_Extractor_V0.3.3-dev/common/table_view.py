"""Game-independent paged table, sorting, search, copy and export."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .io_utils import write_csv, write_json


def search_key(value):
    """Normalize whitespace for matching only; never alter source text."""
    return " ".join(str(value).casefold().split())


def sort_rows(rows, key, descending=False):
    def value(row):
        v = row.get(key)
        if isinstance(v, (int, float)):
            return (0, v)
        return (1, str(v).casefold())
    present = [r for r in rows if r.get(key) is not None]
    missing = [r for r in rows if r.get(key) is None]
    return sorted(present, key=value, reverse=descending) + missing


class TableView(ttk.Frame):
    PAGE = 300

    def __init__(self, parent, fields, labels=None):
        super().__init__(parent, padding=8)
        self.fields = fields
        self.labels = dict(zip(fields, labels or fields))
        self.protected_paths = set()
        self.rows, self.filtered = [], []
        self.page = 0
        self.sort_key = None
        self.descending = False
        bar = ttk.Frame(self)
        bar.pack(fill='x', pady=(0, 7))
        ttk.Label(bar, text='搜索：').pack(side='left')
        self.query = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.query)
        entry.pack(side='left', fill='x', expand=True)
        entry.bind('<Return>', lambda e: self.filter())
        ttk.Button(bar, text='筛选', command=self.filter).pack(side='left', padx=4)
        ttk.Button(bar, text='清除', command=self.clear).pack(side='left')
        ttk.Button(bar, text='导出筛选结果', command=self.export).pack(side='right', padx=4)
        pane = ttk.Panedwindow(self, orient='vertical')
        pane.pack(fill='both', expand=True)
        self.pane = pane
        top = ttk.Frame(pane)
        bottom = ttk.Frame(pane, height=110)
        pane.add(top, weight=4)
        pane.add(bottom, weight=1)
        frame = ttk.Frame(top)
        frame.pack(fill='both', expand=True)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(frame, columns=fields, show='headings', selectmode='browse')
        self.tree.grid(row=0, column=0, sticky='nsew')
        y = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        y.grid(row=0, column=1, sticky='ns')
        x = ttk.Scrollbar(frame, orient='horizontal', command=self.tree.xview)
        x.grid(row=1, column=0, sticky='ew')
        self.tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        for k in fields:
            self.tree.heading(k, text=self.labels[k], command=lambda k=k: self.sort(k))
            self.tree.column(k, width=90 if k in ('id','record_id','song_id') else (500 if k=='text' else 180), stretch=k in ('text','title'), minwidth=50)
        nav = ttk.Frame(top)
        nav.pack(fill='x', pady=4)
        self.status = ttk.Label(nav, text='0 条')
        self.status.pack(side='left')
        self.next = ttk.Button(nav, text='下一页', command=lambda: self.move(1))
        self.next.pack(side='right')
        self.prev = ttk.Button(nav, text='上一页', command=lambda: self.move(-1))
        self.prev.pack(side='right', padx=4)
        detailbar = ttk.Frame(bottom)
        detailbar.pack(fill='x', pady=(3,2))
        ttk.Label(detailbar, text='记录详情').pack(side='left')
        self.copy_button = ttk.Button(detailbar, text='复制记录', command=self.copy_record)
        self.copy_button.pack(side='right')
        self.copy_text_button = ttk.Button(detailbar, text='复制文本', command=self.copy_text)
        if 'text' in fields:
            self.copy_text_button.pack(side='right', padx=4)
        self.detail = tk.Text(bottom, height=5, wrap='word', state='disabled')
        dy = ttk.Scrollbar(bottom, command=self.detail.yview)
        dy.pack(side='right', fill='y')
        self.detail.pack(fill='both', expand=True)
        self.detail.config(yscrollcommand=dy.set)
        self.tree.bind('<<TreeviewSelect>>', self.show_detail)
        self.tree.bind('<Control-c>', lambda e: self.copy_record())
        self.render()

    def load(self, rows):
        self.rows = list(rows)
        self.query.set('')
        self.sort_key = None
        self.descending = False
        self.filter()

    def clear(self):
        self.query.set('')
        self.filter()

    def filter(self):
        q = search_key(self.query.get())
        self.filtered = [r for r in self.rows if not q or any(q in search_key(v) for v in r.values() if v is not None)]
        if self.sort_key:
            self.filtered = sort_rows(self.filtered, self.sort_key, self.descending)
        self.page = 0
        self.render()

    def sort(self, key):
        self.descending = not self.descending if self.sort_key == key else False
        self.sort_key = key
        self.filter()

    @property
    def pages(self):
        return max(1, (len(self.filtered)+self.PAGE-1)//self.PAGE)

    def move(self, d):
        self.page = max(0, min(self.page+d, self.pages-1))
        self.render()

    def render(self):
        self.tree.delete(*self.tree.get_children())
        start = self.page*self.PAGE
        for i,r in enumerate(self.filtered[start:start+self.PAGE], start):
            self.tree.insert('', 'end', iid=str(i), values=[str(r.get(k,'')) if r.get(k) is not None else '(null)' for k in self.fields])
        for k in self.fields:
            self.tree.heading(k, text=self.labels[k]+((' ▼' if self.descending else ' ▲') if k==self.sort_key else ''))
        self.status.config(text=f'{len(self.filtered):,} / {len(self.rows):,} 条 · 第 {self.page+1}/{self.pages} 页')
        self.prev.config(state='normal' if self.page>0 else 'disabled')
        self.next.config(state='normal' if self.page+1<self.pages else 'disabled')
        self.tree.yview_moveto(0)
        self.show_detail()

    def selected(self):
        sel = self.tree.selection()
        return self.filtered[int(sel[0])] if sel and int(sel[0])<len(self.filtered) else None

    def record_text(self, row):
        return '\n'.join(f'{self.labels.get(k,k)} ({k}): {v if v is not None else "(null)"}' for k,v in row.items())

    def show_detail(self, event=None):
        row = self.selected()
        self.detail.config(state='normal')
        self.detail.delete('1.0','end')
        if row is not None:
            self.detail.insert('end', self.record_text(row))
        self.detail.config(state='disabled')
        state = 'normal' if row is not None else 'disabled'
        self.copy_button.config(state=state)
        self.copy_text_button.config(state=state)

    def copy_record(self):
        row = self.selected()
        if row is not None:
            self.clipboard_clear()
            self.clipboard_append(self.record_text(row))
        return 'break'

    def copy_text(self):
        row = self.selected()
        if row is not None:
            self.clipboard_clear()
            self.clipboard_append('' if row.get('text') is None else str(row['text']))
        return 'break'

    def export_to(self, path):
        path = Path(path)
        if not self.filtered:
            raise ValueError('没有可导出的记录')
        if path.resolve() in self.protected_paths:
            raise ValueError('禁止覆盖原始输入或标准提取结果')
        if path.suffix.lower()=='.json':
            write_json(path, self.filtered)
        elif path.suffix.lower()=='.csv':
            # Include all underlying fields, not just visible columns.
            fields = list(dict.fromkeys(self.fields + [k for r in self.filtered for k in r]))
            write_csv(path, self.filtered, fields)
        else:
            raise ValueError('请选择 .csv 或 .json 文件')

    def export(self):
        if not self.filtered:
            messagebox.showinfo('导出','没有可导出的记录',parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension='.csv', filetypes=[('CSV','*.csv'),('JSON','*.json')])
        if not path:
            return
        try:
            self.export_to(path)
            messagebox.showinfo('导出',f'已导出 {len(self.filtered):,} 条筛选记录（全部页）',parent=self)
        except Exception as e:
            messagebox.showerror('导出失败',str(e),parent=self)
