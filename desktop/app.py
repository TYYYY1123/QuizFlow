"""Launch with: python desktop/app.py"""
import json
import math
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from core import Store, TYPES, MODES, import_file, is_correct
from editor import preview, edit_one
from study_tools import read_notes, generate_from_notes, load_blueprint
from revision import revision_items, overview, export_report
from ai_dialog import generate_dialog, grading_dialog
from exam_requirements import parse_notice
from garden_ui import garden_page, celebrate

ROOT = Path(sys._MEIPASS) if getattr(sys,"frozen",False) else Path(__file__).resolve().parent.parent
DATA = Path.home() / ".quizflow"
BG, INK, MUTED, ACCENT = "#FAF9F3", "#263E33", "#65776A", "#47755A"
PANEL, LINE, SOFT, NAV = "#FFFFFF", "#DCE5D8", "#E5F0DF", "#E4EDDF"

class App:
    def __init__(self, root):
        self.root = root
        root.title("QuizFlow · 学习工作台")
        root.geometry("1040x740")
        root.minsize(820, 600)
        root.configure(bg=BG)
        DATA.mkdir(exist_ok=True)
        self.store = Store(DATA / "study.sqlite3")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10), background=BG, foreground=INK)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Microsoft YaHei UI", 11))
        style.configure("TButton", font=("Microsoft YaHei UI", 10), padding=(14,9),
                        background=PANEL, foreground=INK, bordercolor=LINE, lightcolor=PANEL,
                        darkcolor=PANEL, relief="flat", focuscolor=SOFT)
        style.map("TButton", background=[("pressed",SOFT),("active","#EDF4E9")],
                  foreground=[("disabled","#A4B0A5")])
        style.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT,
                        lightcolor=ACCENT,darkcolor=ACCENT)
        style.map("Accent.TButton", background=[("pressed","#365E46"),("active","#56866A")],
                  foreground=[("disabled","#DDE9DC"),("!disabled","white")])
        style.configure("TRadiobutton", background=BG, foreground=INK, font=("Microsoft YaHei UI", 11))
        style.configure("TCheckbutton", background=BG, foreground=INK, font=("Microsoft YaHei UI", 11))
        style.map("TRadiobutton", background=[("active",SOFT)])
        style.map("TCheckbutton", background=[("active",SOFT)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=INK,
                        rowheight=34, bordercolor=LINE, lightcolor=PANEL,darkcolor=PANEL, relief="flat")
        style.configure("Treeview.Heading", background=SOFT,foreground=INK, relief="flat",
                        bordercolor=SOFT, padding=(8,8),font=("Microsoft YaHei UI",10,"bold"))
        style.map("Treeview",background=[("selected",SOFT)],foreground=[("selected","#365E46")])
        style.configure("Horizontal.TProgressbar",troughcolor=SOFT,background=ACCENT,
                        bordercolor=SOFT,lightcolor=ACCENT,darkcolor=ACCENT,thickness=8)
        style.configure("Vertical.TScrollbar",background="#CFDCCD",troughcolor=PANEL,
                        bordercolor=PANEL,lightcolor=PANEL,darkcolor=PANEL,arrowsize=12)
        root.option_add("*Text.background", PANEL)
        root.option_add("*Text.foreground", INK)
        root.option_add("*Text.insertBackground", ACCENT)
        root.option_add("*Text.relief", "flat")
        self.bank = None
        self.sid = None
        self.exam_timer = None
        self.exam_save = None
        self.ai_model = ""
        self.page = ttk.Frame(root, padding=24)
        self.page.pack(fill="both", expand=True)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.home()

    def clear(self):
        if self.exam_timer is not None:
            self.root.after_cancel(self.exam_timer)
            self.exam_timer = None
        self.exam_save = None
        self.page.configure(padding=24)
        for w in self.page.winfo_children():
            w.destroy()

    def heading(self, title, subtitle=""):
        ttk.Label(self.page, text=title, font=("Microsoft YaHei UI", 23, "bold")).pack(anchor="w")
        if subtitle:
            ttk.Label(self.page, text=subtitle, foreground=MUTED, wraplength=760).pack(anchor="w", pady=(4,16))

    def btn(self, parent, label, command, primary=False):
        return ttk.Button(parent, text=label, command=command,
                          style="Accent.TButton" if primary else "TButton")

    def home(self):
        self.sid = None
        self.clear()
        self.page.configure(padding=0)
        sidebar=tk.Frame(self.page,bg=NAV,width=194)
        sidebar.pack(side="left",fill="y")
        sidebar.pack_propagate(False)
        def nav_label(text,size=10,color="#637A66",bold=False):
            tk.Label(sidebar,text=text,bg=NAV,fg=color,
                font=("Microsoft YaHei UI",size,"bold" if bold else "normal"),anchor="w").pack(fill="x",padx=20)
        tk.Label(sidebar,text="Q / F",bg=ACCENT,fg="white",font=("Segoe UI",18,"bold"),
                 padx=12,pady=8).pack(anchor="w",padx=20,pady=(26,10))
        nav_label("QuizFlow",20,INK,True)
        nav_label("你的学习空间",10)
        def nav(text,cmd,active=False):
            base="#C9DFC7" if active else NAV
            button=tk.Button(sidebar,text=text,command=cmd,bg=base,fg=INK if active else "#344C3D",
                      activebackground="#D2E6CE",activeforeground=INK,relief="flat",bd=0,
                      anchor="w",padx=12,pady=10,font=("Microsoft YaHei UI",11),cursor="hand2")
            button.pack(fill="x",padx=12,pady=2)
        tk.Frame(sidebar,height=1,bg="#C9D9C5").pack(fill="x",padx=20,pady=20)
        nav("学习首页",self.home,True)
        nav("我的学习花园",lambda:garden_page(self))
        nav("今日推荐复习",self.revision)
        nav("学习记录与知识点",self.stats)
        nav("管理题目",self.manage)
        nav("继续未完成练习",self.resume)
        tk.Frame(sidebar,height=1,bg="#C9D9C5").pack(fill="x",padx=20,pady=14)
        nav("识别考试要求",self.notice_exam)
        nav("按组卷配置考试",self.blueprint)
        nav("备份学习数据",self.backup)
        tk.Label(sidebar,text="V 2.7  ·  每天一点绿意",bg=NAV,fg="#617B65",
                 font=("Microsoft YaHei UI",9)).pack(side="bottom",pady=16)
        main=tk.Frame(self.page,bg=BG,padx=24,pady=20)
        main.pack(side="left",fill="both",expand=True)
        def label(parent,text,size=11,color=INK,bg=BG,bold=False,**kw):
            return tk.Label(parent,text=text,fg=color,bg=bg,anchor="w",
                font=("Microsoft YaHei UI",size,"bold" if bold else "normal"),**kw)
        head=tk.Frame(main,bg=BG)
        head.pack(fill="x")
        label(head,"学习工作台",24,bold=True).pack(side="left")
        self.btn(head,"＋ 导入题库",self.choose_import,True).pack(side="right")
        label(main,"每天进步一点点，慢慢把不会的变成会的。",10,MUTED).pack(anchor="w",pady=(2,10))
        banner=tk.Frame(main,bg=SOFT,padx=14,pady=9)
        banner.pack(fill="x",pady=(0,12))
        label(banner,"GROW AT YOUR OWN PACE",9,ACCENT,SOFT,True).pack(side="left")
        self.btn(banner,"去花园",lambda:garden_page(self)).pack(side="right")
        banks=self.store.banks()
        self.rows={str(b["id"]):b for b in banks}
        if str(self.bank) not in self.rows:
            self.bank=banks[0]["id"] if banks else None
        stats=tk.Frame(main,bg=BG)
        stats.pack(fill="x")
        values=[]
        for i,(title,color) in enumerate([("题库总题量",ACCENT),("待重做错题","#C26A56"),("已完成练习","#397C74")]):
            stats.columnconfigure(i,weight=1,uniform="metrics")
            card=tk.Frame(stats,bg=PANEL,highlightbackground=LINE,highlightthickness=1,padx=14,pady=11)
            card.grid(row=0,column=i,sticky="nsew",padx=(0,8) if i<2 else 0)
            label(card,title,10,MUTED,PANEL).pack(anchor="w")
            v=label(card,"0",23,color,PANEL,True)
            v.pack(anchor="w",pady=(3,0))
            values.append(v)
        section=tk.Frame(main,bg=BG)
        section.pack(fill="x",pady=(18,6))
        label(section,"我的题库",15,bold=True).pack(side="left")
        label(section,f"{len(banks)} 个题库",10,MUTED).pack(side="right")
        library=tk.Frame(main,bg=PANEL,highlightbackground=LINE,highlightthickness=1)
        library.pack(fill="both",expand=True)
        if banks:
            tree=ttk.Treeview(library,columns=("name","n","wrong"),show="headings",height=4,selectmode="browse")
            for col,title,width in [("name","题库名称",230),("n","题量",75),("wrong","错题",75)]:
                tree.heading(col,text=title)
                tree.column(col,width=width,minwidth=60,anchor="w",stretch=col=="name")
            scroll=ttk.Scrollbar(library,orient="vertical",command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right",fill="y")
            tree.pack(fill="both",expand=True,padx=8,pady=8)
            for b in banks:
                tree.insert("","end",iid=str(b["id"]),values=(b["name"],b["n"],len(self.store.wrong(b["id"]))))
            tree.selection_set(str(self.bank))
        else:
            empty=tk.Frame(library,bg=PANEL)
            empty.pack(expand=True,pady=12)
            label(empty,"还没有题库",16,INK,PANEL,True).pack(anchor="center")
            label(empty,"导入自己的资料，或者先体验示例题库。",10,MUTED,PANEL).pack(anchor="center",pady=5)
            self.btn(empty,"加载原项目示例",self.sample).pack(pady=5)
        modes=tk.Frame(main,bg=BG)
        modes.pack(fill="x",pady=(14,0))
        label(modes,"开始学习",15,bold=True).pack(anchor="w",pady=(0,6))
        cards=tk.Frame(modes,bg=BG)
        cards.pack(fill="x")
        for i,(mode,desc) in enumerate(zip(MODES[:4],["按题目顺序","打乱题目","限时模拟","巩固薄弱点"])):
            cards.columnconfigure(i,weight=1,uniform="modes")
            tile=tk.Frame(cards,bg=PANEL,highlightbackground=LINE,highlightthickness=1,padx=4,pady=5)
            tile.grid(row=0,column=i,sticky="nsew",padx=(0,6) if i<3 else 0)
            self.btn(tile,mode,lambda m=mode:self.start(m),i==0).pack(fill="x")
            label(tile,desc,9,MUTED,PANEL).pack(anchor="center",pady=(4,2))
        bottom=tk.Frame(main,bg=BG)
        bottom.pack(fill="x",pady=(12,0))
        self.btn(bottom,"AI 智能出题",self.ai_generate,True).pack(side="left",padx=(0,6))
        self.btn(bottom,"笔记转练习",self.notes).pack(side="left")
        summary=label(main,"",9,MUTED)
        summary.pack(anchor="w",pady=(8,0))
        def update_summary(event=None):
            if banks:
                ids=tree.selection()
                if ids:
                    self.bank=int(ids[0])
            if self.bank is None:
                summary.configure(text="学习记录仅保存在你的电脑中。")
                return
            b=self.rows[str(self.bank)]
            hist=self.store.history(self.bank)
            for widget,value in zip(values,(b["n"],len(self.store.wrong(self.bank)),len(hist))):
                widget.configure(text=str(value))
            summary.configure(text=f"当前题库：{b['name']}  ·  未完成练习 {len(self.store.unfinished(self.bank))} 次  ·  本地自动保存")
        if banks:
            tree.bind("<<TreeviewSelect>>",update_summary)
        update_summary()

    def tree(self, columns, labels, widths, height):
        frame = ttk.Frame(self.page)
        frame.pack(fill="both",expand=True)
        tree = ttk.Treeview(frame,columns=columns,show="headings",height=height,selectmode="browse")
        for col,label,width in zip(columns,labels,widths):
            tree.heading(col,text=label)
            tree.column(col,width=width,anchor="w")
        scroll = ttk.Scrollbar(frame,orient="vertical",command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        tree.pack(side="left",fill="both",expand=True)
        return tree

    def choose_import(self):
        path = filedialog.askopenfilename(parent=self.root, title="选择题库文件",
            filetypes=[("题库文件","*.txt *.csv *.xlsx *.docx *.pdf"),("全部文件","*.*")])
        if path:
            self.load(path,Path(path).stem)

    def sample(self):
        self.load(ROOT / "data" / "questions.txt","C语言示例题库")

    def load(self,path,name):
        try:
            qs,warnings = import_file(path)
            self.save_import(qs,warnings,name)
        except Exception as e:
            messagebox.showerror("导入失败",str(e))

    def notes(self):
        path = filedialog.askopenfilename(parent=self.root,title="选择术语：定义格式的笔记",
            filetypes=[("复习笔记","*.txt *.docx *.pdf")])
        if not path:
            return
        try:
            qs, skipped = generate_from_notes(read_notes(path))
            self.save_import(qs,skipped,Path(path).stem+" · 笔记练习")
        except Exception as e:
            messagebox.showerror("转换失败",str(e))

    def ai_generate(self):
        path=filedialog.askopenfilename(parent=self.root,title="选择 AI 出题资料",
            filetypes=[("复习资料","*.txt *.docx *.pdf")])
        if not path:
            return
        try:
            source=read_notes(path)
            result=generate_dialog(self.root,source,self.ai_model)
            if result is not None:
                self.ai_model,(qs,warnings)=result
                self.save_import(qs,warnings,Path(path).stem+" · AI题库")
        except Exception as e:
            messagebox.showwarning("无法出题",str(e))

    def save_import(self,qs,warnings,name):
        if not qs:
            messagebox.showwarning("没有自动识别的题目","可以在校对窗口手动新增题目。\n"+"\n".join(warnings[:5]))
        checked = preview(self.root,qs,warnings)
        if not checked:
            return
        name = simpledialog.askstring("题库名称","输入新题库名称；同名则追加去重。",initialvalue=name,parent=self.root)
        if name is None:
            return
        self.bank,n = self.store.add_bank(name,checked)
        messagebox.showinfo("导入完成",f"新增 {n} 道题，重复题自动跳过。")
        self.home()

    def manage(self):
        if not self.need_bank():
            return
        self.clear()
        self.heading("题库管理","双击修改尚未进入练习的题目。已有答题记录的原题保持不变，以保护历史成绩。")
        tree = self.tree(("kind","stem","topic"),("题型","题干","知识点"),(110,430,140),height=12)
        for r in self.store.questions(self.bank):
            tree.insert("","end",iid=str(r["id"]),values=(r["kind"],r["stem"],r["topic"]))
        def edit(event=None):
            ids = tree.selection()
            if not ids:
                return
            qid = int(ids[0])
            old = dict(self.store.get_question(qid))
            old["options"] = json.loads(old["options"])
            new = edit_one(self.root,old)
            if new:
                try:
                    self.store.edit_question(self.bank,qid,new)
                    self.manage()
                except ValueError as e:
                    messagebox.showwarning("不能修改",str(e))
        def add():
            new = edit_one(self.root,{"kind":TYPES[0],"options":{},"topic":"未分类"})
            if new:
                bank_name = next(b["name"] for b in self.store.banks() if b["id"]==self.bank)
                _,n = self.store.add_bank(bank_name,[new])
                if not n:
                    messagebox.showinfo("提示","该题已存在。")
                self.manage()
        tree.bind("<Double-1>",edit)
        bottom = ttk.Frame(self.page)
        bottom.pack(fill="x",pady=12)
        self.btn(bottom,"返回",self.home).pack(side="left")
        self.btn(bottom,"新增题目",add,True).pack(side="right")
        self.btn(bottom,"修改选中题",edit).pack(side="right",padx=6)

    def notice_exam(self):
        if not self.need_bank():
            return
        path=filedialog.askopenfilename(parent=self.root,title="选择考试要求（可取消后手动粘贴）",
            filetypes=[("考试要求","*.txt *.docx *.pdf")])
        try:
            text=read_notes(path) if path else ""
        except Exception as e:
            messagebox.showwarning("无法读取",str(e))
            return
        win=tk.Toplevel(self.root)
        win.title("识别考试要求")
        win.geometry("760x690")
        win.transient(self.root)
        frame=ttk.Frame(win,padding=16)
        frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="原文（可粘贴或修改）").pack(anchor="w")
        source=tk.Text(frame,height=8,wrap="word")
        source.pack(fill="both",expand=True)
        source.insert("1.0",text)
        ttk.Label(frame,text="识别结果：请核对题量、题型和知识点比例，可直接修改配置。").pack(anchor="w",pady=(8,0))
        output=tk.Text(frame,height=9,wrap="word")
        output.pack(fill="both",expand=True)
        status=ttk.Label(frame,text="",wraplength=710,foreground=MUTED)
        status.pack(anchor="w")
        minutes=tk.StringVar(value="30")
        bar=ttk.Frame(frame)
        bar.pack(fill="x",pady=8)
        ttk.Label(bar,text="时长（分钟，0不限时）").pack(side="left")
        ttk.Entry(bar,textvariable=minutes,width=7).pack(side="left",padx=6)
        result=[]
        def parse():
            try:
                topics=[r["topic"] for r in self.store.questions(self.bank)]
                plan,m,warnings=parse_notice(source.get("1.0","end-1c"),topics)
                output.delete("1.0","end")
                output.insert("1.0",json.dumps(plan,ensure_ascii=False,indent=2))
                if m is not None:
                    minutes.set(str(m))
                status.configure(text="；".join(warnings) or "识别完成，请与原文逐项核对。")
            except ValueError as e:
                messagebox.showwarning("识别失败",str(e),parent=win)
        def confirm():
            try:
                plan=json.loads(output.get("1.0","end-1c"))
                m=int(minutes.get())
                if not 0<=m<=600:
                    raise ValueError("时长必须在0至600分钟之间")
                if not messagebox.askyesno("确认组卷","确认已核对所有题型、数量与比例？当前等权计分。",parent=win):
                    return
                sid=self.store.start(self.bank,MODES[2],blueprint=plan,minutes=m or None)
                result.append(sid)
                win.destroy()
            except (ValueError,TypeError) as e:
                messagebox.showwarning("不能组卷",str(e),parent=win)
        self.btn(bar,"识别原文",parse).pack(side="left",padx=6)
        self.btn(bar,"确认并开始考试",confirm,True).pack(side="right")
        if text.strip():
            parse()
        win.grab_set()
        self.root.wait_window(win)
        if result:
            self.sid=result[0]
            self.show_question()

    def blueprint(self):
        if not self.need_bank():
            return
        path = filedialog.askopenfilename(parent=self.root,title="导入 JSON 组卷配置",
            filetypes=[("组卷配置","*.json")])
        if path:
            try:
                plan = load_blueprint(path)
                minutes = self.ask_duration()
                if minutes is None:
                    return
                self.sid = self.store.start(self.bank,MODES[2],blueprint=plan,minutes=minutes or None)
                self.show_question()
            except Exception as e:
                messagebox.showwarning("无法组卷",str(e))

    def need_bank(self):
        if self.bank is None:
            messagebox.showinfo("提示","请先导入并选择一个题库。")
            return False
        return True

    def ask_duration(self):
        return simpledialog.askinteger("考试时长","请输入分钟数（0 表示不计时）。计时考试退出后仍继续计时。",
            minvalue=0,maxvalue=600,initialvalue=30,parent=self.root)

    def start(self,mode):
        if not self.need_bank():
            return
        rows = self.store.wrong(self.bank) if mode==MODES[3] else self.store.questions(self.bank)
        if not rows:
            messagebox.showinfo("提示","当前没有可练习的题目。")
            return
        try:
            quotas = None
            count = None
            if mode==MODES[2] and messagebox.askyesno("组卷方式","是否按题型自定义题量？\n选否将随机抽取指定数量的题。"):
                quotas = {}
                for k in TYPES:
                    available = sum(q["kind"]==k for q in rows)
                    if available:
                        n = simpledialog.askinteger("题型配额",f"{k}（最多 {available} 题）",minvalue=0,maxvalue=available,initialvalue=available,parent=self.root)
                        if n is None:
                            return
                        quotas[k] = n
            else:
                count = simpledialog.askinteger("练习题量",f"共 {len(rows)} 道可用题目",minvalue=1,maxvalue=len(rows),initialvalue=len(rows),parent=self.root)
                if count is None:
                    return
            minutes = self.ask_duration() if mode==MODES[2] else 0
            if minutes is None:
                return
            self.sid = self.store.start(self.bank,mode,count,quotas,minutes=minutes or None)
            self.show_question()
        except ValueError as e:
            messagebox.showwarning("无法开始",str(e))

    def resume(self):
        if not self.need_bank():
            return
        rows = self.store.unfinished(self.bank)
        if not rows:
            messagebox.showinfo("提示","没有未完成的练习。")
            return
        descriptions = "\n".join(f"{r['id']}：{r['mode']} · {len(json.loads(r['responses']))}/{len(json.loads(r['qids']))}" for r in rows[:15])
        selected = simpledialog.askinteger("继续练习","输入练习编号：\n"+descriptions,initialvalue=rows[0]["id"],parent=self.root)
        if selected is None:
            return
        if selected not in [r["id"] for r in rows]:
            messagebox.showerror("提示","该编号不属于当前题库的未完成练习。")
            return
        self.sid = selected
        self.show_question()

    def show_question(self):
        s = self.store.session(self.sid)
        qids = json.loads(s["qids"])
        pos = s["pos"]
        exam = s["mode"]==MODES[2]
        if exam:
            if s["locked"] or self.store.remaining(self.sid)==0:
                self.store.lock_exam(self.sid)
                self.finish()
                return
            pos = min(pos,len(qids)-1)
        elif pos >= len(qids):
            self.finish()
            return
        q = self.store.get_question(qids[pos])
        self.clear()
        self.heading(s["mode"],f"第 {pos+1} / {len(qids)} 题   ·   {q['kind']}" + ("" if exam else f"   ·   {q['topic']}"))
        responses = json.loads(s["responses"])
        progress = ttk.Progressbar(self.page,maximum=len(qids),value=len(responses))
        progress.pack(fill="x",pady=(0,8))
        if exam:
            clock = ttk.Label(self.page,foreground=ACCENT)
            clock.pack(anchor="e")
            card = ttk.Frame(self.page)
            card.pack(fill="x",pady=(0,8))
            # A compact card for large exams: all question numbers in a scrollable dropdown.
            jump = tk.StringVar()
            card_select = ttk.Combobox(card,textvariable=jump,state="readonly",width=22)
            card_select.pack(side="left")
            count_label = ttk.Label(card,text="")
            count_label.pack(side="left",padx=8)
            def refresh_card():
                now = json.loads(self.store.session(self.sid)["responses"])
                labels = [f"{i+1} · {'已答' if str(qid) in now else '未答'}" for i,qid in enumerate(qids)]
                card_select.configure(values=labels)
                card_select.current(pos)
                progress.configure(value=len(now))
                count_label.configure(text=f"已答 {len(now)} / {len(qids)}")
            refresh_card()
        bottom = ttk.Frame(self.page)
        bottom.pack(side="bottom",fill="x",pady=(12,0))
        if not exam:
            self.btn(bottom,"保存进度并返回",self.home).pack(side="left")
        wrap = max(420,self.root.winfo_width()-95)
        # Long stems and answer options stay scrollable on small screens.
        outer = ttk.Frame(self.page)
        outer.pack(fill="both",expand=True)
        canvas = tk.Canvas(outer,bg=BG,highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right",fill="y")
        canvas.pack(side="left",fill="both",expand=True)
        body = ttk.Frame(canvas)
        window = canvas.create_window(0,0,window=body,anchor="nw")
        body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(window,width=e.width))
        ttk.Label(body,text=q["stem"],font=("Microsoft YaHei UI",15,"bold"),wraplength=wrap,justify="left").pack(anchor="w",pady=(8,20))
        options = json.loads(q["options"])
        previous = responses.get(str(q["id"]),"")
        if q["kind"] in TYPES[3:]:
            answer = tk.Text(body,height=8,wrap="word",font=("Microsoft YaHei UI",12))
            answer.pack(fill="x",pady=8)
            answer.insert("1.0",previous)
            get = lambda:answer.get("1.0","end-1c").strip()
        elif q["kind"]==TYPES[1]:
            variables = {k:tk.BooleanVar(value=k in previous) for k in options}
            for k,v in options.items():
                ttk.Checkbutton(body,text=f"{k}. {v}",variable=variables[k]).pack(anchor="w",pady=5)
            get = lambda:"".join(k for k in variables if variables[k].get())
        else:
            var = tk.StringVar(value=previous)
            for k,v in options.items():
                ttk.Radiobutton(body,text=f"{k}. {v}",value=k,variable=var).pack(anchor="w",pady=6)
            get = var.get
        if exam:
            def persist(destination=pos):
                if self.exam_save is not persist or self.sid != s["id"] or self.store.remaining(self.sid)==0:
                    return False
                self.store.save_exam(self.sid,pos,get(),destination)
                return True
            self.exam_save = persist
            def auto_save(*args):
                if self.exam_save is persist and persist():
                    refresh_card()
            if q["kind"] in TYPES[3:]:
                answer.bind("<KeyRelease>",auto_save)
                answer.bind("<<Paste>>",lambda e:self.root.after_idle(auto_save))
                answer.bind("<<Cut>>",lambda e:self.root.after_idle(auto_save))
            elif q["kind"]==TYPES[1]:
                for v in variables.values():
                    v.trace_add("write",auto_save)
            else:
                var.trace_add("write",auto_save)
            def navigate(destination):
                if persist(destination):
                    self.show_question()
            def leave():
                persist()
                self.home()
            def lock_and_finish():
                self.clear()
                self.store.lock_exam(self.sid)
                self.finish()
            def hand_in():
                if not persist():
                    lock_and_finish()
                    return
                n = len(json.loads(self.store.session(self.sid)["responses"]))
                if messagebox.askyesno("确认交卷",f"已答 {n} 题，未答 {len(qids)-n} 题（未答计零分）。交卷后不能修改。确认提交？"):
                    if self.sid == s["id"] and self.exam_save is persist:
                        lock_and_finish()
            card_select.bind("<<ComboboxSelected>>",lambda e:navigate(card_select.current()))
            self.btn(bottom,"保存返回",leave).pack(side="left")
            self.btn(bottom,"上一题",lambda:navigate(pos-1)).pack(side="left",padx=4) if pos else None
            self.btn(bottom,"下一题",lambda:navigate(pos+1)).pack(side="left",padx=4) if pos+1<len(qids) else None
            self.btn(bottom,"交卷",hand_in,True).pack(side="right")
            def tick():
                self.exam_timer = None
                remaining = self.store.remaining(s["id"])
                if remaining is None:
                    clock.configure(text="不限时考试")
                    return
                if remaining <= 0:
                    self.clear()
                    self.store.lock_exam(s["id"])
                    messagebox.showinfo("考试结束","考试时间已到，已锁定试卷。未作答题目计零分。")
                    self.finish()
                    return
                seconds = math.ceil(remaining)
                clock.configure(text=f"剩余时间  {seconds//60:02d}:{seconds%60:02d}",
                                foreground="#b3261e" if seconds<=60 else ACCENT)
                self.exam_timer = self.root.after(250,tick)
            tick()
            return
        def submit():
            response = get()
            if not response:
                messagebox.showinfo("提示","请先作答。")
                return
            self.store.save(self.sid,pos,response)
            if s["mode"]!=MODES[2] and q["kind"] not in TYPES[3:]:
                if is_correct(q,response):
                    celebrate(self.root,q["answer"],q["explanation"])
                else:
                    messagebox.showinfo("答题反馈",f"这题还需要再巩固一下。\n正确答案：{q['answer']}\n{q['explanation']}")
            self.show_question()
        self.btn(bottom,"提交本题 / 下一题",submit,True).pack(side="right")

    def finish(self):
        sid = self.sid
        s = self.store.session(sid)
        responses = json.loads(s["responses"])
        subjective = {}
        subjective_ids=[qid for qid in json.loads(s["qids"])
                        if self.store.get_question(qid)["kind"] in TYPES[3:] and responses.get(str(qid),"").strip()]
        use_ai=bool(subjective_ids) and messagebox.askyesno("主观题批改方式",
            "是否使用本地 AI 提供批改建议？\n仅向本机 Ollama 发送题目、参考答案和作答。请确保使用本地模型并关闭云功能。\n选否则按原方式自评。")
        for qid in json.loads(s["qids"]):
            q = self.store.get_question(qid)
            if q["kind"] in TYPES[3:] and responses.get(str(qid),"").strip():
                saved=self.store.ai_feedback(sid,qid)
                if use_ai and saved is None:
                    self.ai_model,result=grading_dialog(self.root,self.ai_model,q["stem"],q["answer"],responses[str(qid)])
                    if result is None:
                        use_ai=False
                    else:
                        self.store.save_ai_feedback(sid,qid,self.ai_model,result)
                elif saved is not None:
                    r=saved["result"]
                    messagebox.showinfo("已保存的 AI 批改建议",f"建议分：{r['score']}/100\n覆盖：{'；'.join(r['matched'])}\n遗漏：{'；'.join(r['missing'])}\n建议：{r['feedback']}")
                choice = messagebox.askyesnocancel("主观题自评",
                    f"{q['stem']}\n\n你的答案：{responses[str(qid)]}\n\n参考答案：{q['answer']}\n{q['explanation']}\n\n是否答对？选择取消可稍后继续自评。")
                if choice is None:
                    self.home()
                    return
                subjective[qid] = choice
        score,total = self.store.finish(sid,subjective)
        self.review(sid,score,total)

    def review(self,sid,score,total):
        self.clear()
        self.heading(f"本次练习：{score} / {total}",f"正确率 {score/total:.0%} · 已保存到当前题库 · 主观题按自评统计")
        box = tk.Text(self.page,wrap="word",font=("Microsoft YaHei UI",11),padx=12,pady=12)
        box.pack(fill="both",expand=True)
        for i,a in enumerate(self.store.db.execute("SELECT a.*,q.stem,q.answer,q.options,q.explanation FROM attempts a JOIN questions q ON q.id=a.question WHERE a.session=? ORDER BY a.id",(sid,)),1):
            opts = "\n".join(f"{k}. {v}" for k,v in json.loads(a["options"]).items())
            box.insert("end",f"{i}. {'正确' if a['correct'] else '错误'} · {a['stem']}\n{opts}\n你的答案：{a['response']}\n参考答案：{a['answer']}\n{a['explanation']}\n\n")
        box.configure(state="disabled")
        def ai_history():
            window=tk.Toplevel(self.root)
            window.title("AI 批改记录")
            window.geometry("700x540")
            text=tk.Text(window,wrap="word",padx=12,pady=12)
            text.pack(fill="both",expand=True)
            found=False
            for qid in json.loads(self.store.session(sid)["qids"]):
                saved=self.store.ai_feedback(sid,qid)
                if saved:
                    found=True
                    r=saved["result"]
                    text.insert("end",f"{self.store.get_question(qid)['stem']}\n模型：{saved['model']} · 建议分：{r['score']}/100\n覆盖：{'；'.join(r['matched'])}\n遗漏：{'；'.join(r['missing'])}\n建议：{r['feedback']}\n\n")
            if not found:
                text.insert("end","本次没有已保存的 AI 批改建议。")
            text.configure(state="disabled")
        actions=ttk.Frame(self.page)
        actions.pack(fill="x",pady=12)
        self.btn(actions,"查看 AI 批改记录",ai_history).pack(side="left")
        self.btn(actions,"返回学习工作台",self.home,True).pack(side="right")

    def revision(self):
        if not self.need_bank():
            return
        self.clear()
        items = revision_items(self.store,self.bank)
        metrics = overview(self.store,self.bank)
        self.heading("今日复习计划",f"建议复习 {metrics['due']} 题 · 最近答错 {metrics['wrong']} 题 · 已练习 {metrics['attempted']}/{metrics['total']} 题")
        ttk.Label(self.page,text="优先复习错题，其次到期题和新题；连续答对后逐步延长复习间隔。",wraplength=740).pack(anchor="w",pady=(0,10))
        tree = self.tree(("status","stem","streak","due"),("复习状态","题目","连对次数","下次复习（本地时间）"),(110,320,80,180),height=11)
        for r in items:
            due = r["due"].astimezone().strftime("%Y-%m-%d %H:%M") if r["due"] else "首次练习"
            tree.insert("","end",values=(r["status"],r["stem"].replace("\n"," "),r["streak"],due))
        bottom=ttk.Frame(self.page)
        bottom.pack(fill="x",pady=10)
        self.btn(bottom,"返回",self.home).pack(side="left")
        self.btn(bottom,"导出学习报告",self.export).pack(side="left",padx=8)
        def start_review():
            if not metrics["due"]:
                messagebox.showinfo("复习计划","当前没有到期或未练习的题目，可以稍后再来。")
                return
            n=simpledialog.askinteger("今日复习","选择本轮复习题量",minvalue=1,maxvalue=metrics["due"],initialvalue=min(20,metrics["due"]),parent=self.root)
            if n is not None:
                try:
                    self.sid=self.store.start(self.bank,MODES[4],count=n)
                    self.show_question()
                except ValueError as e:
                    messagebox.showinfo("复习计划",str(e))
        self.btn(bottom,"开始推荐复习",start_review,True).pack(side="right")

    def export(self):
        path=filedialog.asksaveasfilename(parent=self.root,title="导出学习报告",defaultextension=".csv",
            filetypes=[("CSV（Excel 可打开）","*.csv")],initialfile="QuizFlow学习报告.csv")
        if path:
            try:
                export_report(self.store,self.bank,path)
                messagebox.showinfo("已导出","学习报告已保存。")
            except OSError as e:
                messagebox.showerror("导出失败",str(e))

    def backup(self):
        path=filedialog.asksaveasfilename(parent=self.root,title="备份所有题库和学习数据",
            defaultextension=".sqlite3",filetypes=[("SQLite 数据库","*.sqlite3")],initialfile="QuizFlow-backup.sqlite3")
        if path:
            try:
                self.store.backup(path)
                messagebox.showinfo("备份成功","已保存所有题库、成绩和批改记录。请妥善保管。")
            except (OSError,ValueError) as e:
                messagebox.showwarning("备份失败",str(e))

    def stats(self):
        if not self.need_bank():
            return
        self.clear()
        history = self.store.history(self.bank)
        m = overview(self.store,self.bank)
        accuracy = f"{1-m['errors']/m['attempts']:.0%}" if m["attempts"] else "暂无"
        self.heading("学习记录与薄弱知识点",f"累计完成 {len(history)} 次 · 总体正确率 {accuracy} · 覆盖 {m['attempted']}/{m['total']} 题 · 连对≥3次 {m['mastered']} 题")
        if history:
            recent = list(reversed(history[:8]))
            chart = tk.Canvas(self.page,height=104,bg=BG,highlightthickness=0)
            chart.pack(fill="x",pady=(0,8))
            def draw(event):
                chart.delete("all")
                w=max(event.width,200)
                chart.create_text(8,7,text="最近练习正确率",anchor="nw",fill=MUTED)
                step=(w-24)/len(recent)
                for i,r in enumerate(recent):
                    pct=r["score"]/r["total"]
                    x=12+i*step
                    y=78-52*pct
                    chart.create_rectangle(x+step*.2,y,x+step*.8,78,fill=ACCENT,outline="")
                    chart.create_text(x+step*.5,max(24,y-8),text=f"{pct:.0%}",fill=INK)
                    chart.create_text(x+step*.5,91,text=str(i+1),fill=MUTED)
            chart.bind("<Configure>",draw)
        ttk.Label(self.page,text="历史练习（双击查看答题详情）").pack(anchor="w")
        tree = self.tree(("mode","score","time"),("模式","得分","完成时间（UTC）"),(180,100,250),height=5)
        for row in history:
            tree.insert("","end",iid=str(row["id"]),values=(row["mode"],f"{row['score']}/{row['total']}",row["finished"]))
        def open_review(event):
            ids = tree.selection()
            if ids:
                row = next(r for r in history if str(r["id"])==ids[0])
                self.review(row["id"],row["score"],row["total"])
        tree.bind("<Double-1>",open_review)
        ttk.Label(self.page,text="按错误率排序的知识点",font=("Microsoft YaHei UI",14,"bold")).pack(anchor="w",pady=(16,5))
        tree2 = self.tree(("topic","total","wrong","rate"),("知识点","作答次数","错误次数","错误率"),(250,90,90,90),height=5)
        for r in self.store.topics(self.bank):
            tree2.insert("","end",values=(r["topic"],r["total"],r["mistakes"],f"{r['mistakes']/r['total']:.0%}"))
        actions = ttk.Frame(self.page)
        actions.pack(fill="x",pady=10)
        self.btn(actions,"导出学习报告",self.export).pack(side="left")
        self.btn(actions,"返回学习工作台",self.home,True).pack(side="right")

    def close(self):
        if self.exam_save is not None:
            self.exam_save()
        self.clear()
        self.store.db.close()
        self.root.destroy()

def packaged_check(output):
    """Test packaged imports and sample data using a temporary, isolated database."""
    from tempfile import TemporaryDirectory
    from docx import Document
    from openpyxl import Workbook
    from PyPDF2 import PdfReader
    import traceback
    output=Path(output)
    try:
        with TemporaryDirectory() as tmp:
            db=Store(Path(tmp)/"test.sqlite3")
            try:
                qs,warnings=import_file(ROOT/"data"/"questions.txt")
                if not qs:
                    raise RuntimeError("packaged sample data missing or invalid")
                bank,_=db.add_bank("Packaging check",qs)
                if not db.questions(bank):
                    raise RuntimeError("packaged database failed")
                root=tk.Tk()
                root.withdraw()
                root.update_idletasks()
                root.destroy()
            finally:
                db.db.close()
        output.write_text("OK",encoding="utf-8")
    except Exception:
        output.write_text(traceback.format_exc(),encoding="utf-8")
        raise

if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        packaged_check(sys.argv[2])
    else:
        App(tk.Tk()).root.mainloop()
