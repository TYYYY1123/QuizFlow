"""Reusable question preview/editor; edits are validated before import."""
import tkinter as tk
from tkinter import ttk, messagebox
import re
from core import question, TYPES

def edit_one(parent, original):
    win = tk.Toplevel(parent)
    win.title("编辑题目")
    win.geometry("660x650")
    win.transient(parent)
    frame = ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    fields = {}
    for label,key,height in [("题干","stem",4),("选项（每行 A. 内容，主观题留空）","options",5),
                             ("答案","answer",3),("解析","explanation",3)]:
        ttk.Label(frame,text=label).pack(anchor="w")
        box = tk.Text(frame,height=height,wrap="word")
        box.pack(fill="both",expand=True,pady=(0,6))
        value = original.get(key,"")
        if key=="options":
            value = "\n".join(f"{k}. {v}" for k,v in value.items())
        box.insert("1.0",value)
        fields[key] = box
    row = ttk.Frame(frame)
    row.pack(fill="x")
    ttk.Label(row,text="题型").pack(side="left")
    kind = tk.StringVar(value=original.get("kind",TYPES[0]))
    ttk.Combobox(row,textvariable=kind,values=TYPES,state="readonly",width=13).pack(side="left",padx=6)
    ttk.Label(row,text="知识点").pack(side="left")
    topic = tk.StringVar(value=original.get("topic","未分类"))
    ttk.Entry(row,textvariable=topic).pack(side="left",fill="x",expand=True,padx=6)
    result = []
    def save():
        try:
            values = {k:v.get("1.0","end-1c").strip() for k,v in fields.items()}
            opts = {}
            for line in values.pop("options").splitlines():
                if not line.strip():
                    continue
                m = re.fullmatch(r"([A-Ha-h])[.．、:：)]\s*(.+)",line.strip())
                if not m:
                    if not opts:
                        raise ValueError("选项须以 A.、B. 等开头")
                    last = next(reversed(opts))
                    opts[last] += "\n"+line
                    continue
                key = m[1].upper()
                if key in opts:
                    raise ValueError("选项字母不能重复")
                opts[key] = m[2]
            result.append(question(**values,options=opts,kind=kind.get(),topic=topic.get()))
            win.destroy()
        except ValueError as e:
            messagebox.showwarning("检查题目",str(e),parent=win)
    ttk.Button(frame,text="保存校对结果",command=save).pack(anchor="e",pady=(10,0))
    win.grab_set()
    parent.wait_window(win)
    return result[0] if result else None

def preview(parent, questions, warnings=()):
    items = [dict(q) for q in questions]
    win = tk.Toplevel(parent)
    win.title("题库导入校对")
    win.geometry("780x540")
    win.transient(parent)
    frame = ttk.Frame(win,padding=15)
    frame.pack(fill="both",expand=True)
    status = ttk.Label(frame)
    status.pack(anchor="w")
    tree = ttk.Treeview(frame,columns=("kind","stem","answer"),show="headings",selectmode="browse")
    for key,label,width in [("kind","题型",95),("stem","题干",420),("answer","参考答案",150)]:
        tree.heading(key,text=label)
        tree.column(key,width=width)
    area = ttk.Frame(frame)
    area.pack(fill="both",expand=True,pady=8)
    scroll = ttk.Scrollbar(area,orient="vertical",command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y")
    tree.pack(in_=area,side="left",fill="both",expand=True)
    def render():
        tree.delete(*tree.get_children())
        for i,q in enumerate(items):
            tree.insert("","end",iid=str(i),values=(q["kind"],q["stem"].replace("\n"," "),q["answer"].replace("\n"," ")))
        status.configure(text=f"待导入 {len(items)} 题 · {len(warnings)} 条未识别记录 · 双击编辑")
    def selected():
        sel = tree.selection()
        return int(sel[0]) if sel else None
    def edit(event=None):
        idx = selected()
        if idx is not None:
            q = edit_one(win,items[idx])
            win.grab_set()
            if q:
                items[idx] = q
                render()
                tree.selection_set(str(idx))
    def add():
        q = edit_one(win,{"kind":TYPES[0],"options":{},"topic":"未分类"})
        win.grab_set()
        if q:
            items.append(q)
            render()
    def remove():
        idx = selected()
        if idx is not None:
            items.pop(idx)
            render()
    tree.bind("<Double-1>",edit)
    row = ttk.Frame(frame)
    row.pack(fill="x")
    for label,cmd in [("修改选中题",edit),("新增题目",add),("移除选中题",remove)]:
        ttk.Button(row,text=label,command=cmd).pack(side="left",padx=3)
    if warnings:
        def show_warnings():
            text = "\n".join(str(x) for x in warnings[:100])
            messagebox.showinfo("未识别记录（最多显示100条）",text,parent=win)
        ttk.Button(row,text="查看跳过记录",command=show_warnings).pack(side="left",padx=3)
    result = []
    def confirm():
        if not items:
            messagebox.showinfo("提示","至少保留一道题。",parent=win)
            return
        result.extend(items)
        win.destroy()
    ttk.Button(frame,text="确认导入",command=confirm).pack(anchor="e",pady=8)
    render()
    win.grab_set()
    parent.wait_window(win)
    return result or None
