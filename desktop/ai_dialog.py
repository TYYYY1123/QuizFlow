"""Tk dialogs for optional local AI; worker threads never touch Tk."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from core import TYPES
from local_ai import generate, grade, MAX_SOURCE

def run_task(parent, task):
    win=tk.Toplevel(parent)
    win.title("本地 AI")
    win.transient(parent)
    frame=ttk.Frame(win,padding=20)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="本地模型正在处理，耗时取决于电脑性能。").pack()
    progress=ttk.Progressbar(frame,mode="indeterminate",length=260)
    progress.pack(pady=12)
    progress.start(15)
    ttk.Label(frame,text="取消只关闭本次等待；模型可能仍在计算。").pack()
    q=queue.Queue()
    result=[]
    def work():
        try:
            q.put((True,task()))
        except Exception as e:
            q.put((False,str(e)))
    threading.Thread(target=work,daemon=True).start()
    poll_id=None
    def close():
        nonlocal poll_id
        if poll_id is not None:
            win.after_cancel(poll_id)
            poll_id=None
        progress.stop()
        win.destroy()
    def poll():
        nonlocal poll_id
        poll_id=None
        try:
            ok,value=q.get_nowait()
        except queue.Empty:
            poll_id=win.after(150,poll)
            return
        result.append((ok,value))
        close()
    ttk.Button(frame,text="取消等待",command=close).pack(pady=(10,0))
    win.protocol("WM_DELETE_WINDOW",close)
    win.grab_set()
    poll_id=win.after(150,poll)
    parent.wait_window(win)
    if not result:
        return None
    ok,value=result[0]
    if not ok:
        messagebox.showwarning("本地 AI 不可用",value,parent=parent)
        return None
    return value

def ask_model(parent,initial=""):
    return simpledialog.askstring("本地模型","输入已经安装的 Ollama 本地模型名称（运行 ollama list 查看）。\n请使用本地模型，并关闭 Ollama 云功能；不要填写 API Key。",
                                  initialvalue=initial,parent=parent)

def generate_dialog(parent,source,model):
    win=tk.Toplevel(parent)
    win.title("AI 智能出题")
    win.geometry("670x540")
    win.transient(parent)
    frame=ttk.Frame(win,padding=15)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text=f"每次最多 {MAX_SOURCE} 字符，1–10 题。长资料可分段选择。\n请确认资料可交给本机模型处理。AI 结果必须校对。",wraplength=620).pack(anchor="w")
    box=tk.Text(frame,wrap="word",height=12)
    box.pack(fill="both",expand=True,pady=8)
    box.insert("1.0",source[:MAX_SOURCE])
    if len(source)>MAX_SOURCE:
        ttk.Label(frame,text="原资料较长：这里只载入前一段。剩余资料可另行分段导入。",foreground="#9e521b").pack(anchor="w")
    row=ttk.Frame(frame)
    row.pack(fill="x")
    ttk.Label(row,text="模型").pack(side="left")
    model_var=tk.StringVar(value=model or "")
    ttk.Entry(row,textvariable=model_var,width=24).pack(side="left",padx=6)
    ttk.Label(row,text="题量").pack(side="left")
    count=tk.StringVar(value="5")
    ttk.Spinbox(row,from_=1,to=10,textvariable=count,width=5).pack(side="left",padx=6)
    flags={k:tk.BooleanVar(value=k in TYPES[:3]) for k in TYPES}
    for k,v in flags.items():
        ttk.Checkbutton(frame,text=k,variable=v).pack(anchor="w")
    result=[]
    def submit():
        try:
            n=int(count.get())
            src=box.get("1.0","end-1c").strip()
            selected=[k for k,v in flags.items() if v.get()]
            name=model_var.get().strip()
            if not 1<=n<=10 or not selected or not src or len(src)>MAX_SOURCE or not name:
                raise ValueError("请检查模型名称、题量、题型和资料长度")
        except ValueError as e:
            messagebox.showwarning("检查输入",str(e),parent=win)
            return
        result.append((name,src,n,selected))
        win.destroy()
    ttk.Button(frame,text="确认并开始生成",command=submit).pack(anchor="e")
    win.grab_set()
    parent.wait_window(win)
    if not result:
        return None
    name,src,n,selected=result[0]
    generated=run_task(parent,lambda:generate(name,src,n,selected))
    return (name,generated) if generated is not None else None

def grading_dialog(parent,model,stem,reference,response):
    if not model:
        model=ask_model(parent)
    if not model:
        return None,None
    result=run_task(parent,lambda:grade(model,stem,reference,response))
    if result is None:
        return model,None
    def bullets(items):
        return "\n".join("• "+x for x in items) or "无"
    messagebox.showinfo("AI 批改建议（非正式评分）",
        f"建议分：{result['score']}/100\n\n已覆盖要点：\n{bullets(result['matched'])}\n\n"
        f"遗漏或错误要点：\n{bullets(result['missing'])}\n\n建议：{result['feedback']}\n\n"
        "请自行核对；本次正式记录仍由你确认对错。",parent=parent)
    return model,result
