"""Small vector illustrations and accessible, dismissible feedback."""
import math
import random
import tkinter as tk
from tkinter import ttk, messagebox
import garden

CREAM="#FAF9F3"
GREEN="#47755A"
INK="#263E33"

def celebrate(parent,answer,explanation):
    win=tk.Toplevel(parent)
    win.title("答对啦")
    win.geometry("420x390")
    win.transient(parent)
    win.configure(bg=CREAM)
    canvas=tk.Canvas(win,height=116,bg=CREAM,highlightthickness=0)
    canvas.pack(fill="x",padx=15,pady=(10,0))
    tk.Label(win,text="答对啦！",bg=CREAM,fg=GREEN,font=("Microsoft YaHei UI",22,"bold")).pack()
    tk.Label(win,text="每一份努力，都在悄悄发芽。",bg=CREAM,fg=INK,font=("Microsoft YaHei UI",10)).pack(pady=4)
    body=tk.Text(win,height=5,wrap="word",bd=0,padx=10,pady=8,font=("Microsoft YaHei UI",11))
    body.pack(fill="both",expand=True,padx=18,pady=7)
    body.insert("1.0","参考答案："+answer+"\n"+explanation+"\n完成本轮练习后结算花园资源。")
    body.configure(state="disabled")
    particles=[]
    for cx,cy in ((100,55),(195,40),(295,57)):
        for i in range(16):
            angle=2*math.pi*i/16
            v=random.uniform(1.4,3.2)
            color=random.choice(("#87B799","#D8B66D","#E5A7AE","#BAD4AC","#47755A"))
            particles.append([cx,cy,v*math.cos(angle),v*math.sin(angle),color])
    callback=None
    def draw(frame=0):
        nonlocal callback
        callback=None
        canvas.delete("all")
        for p in particles:
            x,y,vx,vy,color=p
            x+=vx*frame
            y+=vy*frame+0.025*frame*frame
            r=max(1,3-frame/25)
            canvas.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="")
        if frame<34:
            callback=win.after(26,lambda:draw(frame+1))
    def close():
        if callback is not None:
            win.after_cancel(callback)
        win.destroy()
    ttk.Button(win,text="继续学习",style="Accent.TButton",command=close).pack(pady=(0,13))
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Return>",lambda e:close())
    win.bind("<Escape>",lambda e:close())
    win.grab_set()
    draw()
    parent.wait_window(win)

def illustration(canvas,species,growth):
    name,cost,steps,center,petal=garden.FLOWERS[species]
    canvas.create_oval(24,120,136,143,fill="#E6EBDD",outline="")
    canvas.create_polygon(53,100,107,100,101,134,59,134,fill="#C8A68B",outline="")
    canvas.create_rectangle(50,98,110,108,fill="#D8B89B",outline="")
    height=16+growth/steps*54
    top=101-height
    canvas.create_line(80,101,80,top,fill=GREEN,width=4,smooth=True)
    canvas.create_oval(51,top+18,78,top+30,fill="#8BB68F",outline="")
    canvas.create_oval(82,top+7,110,top+22,fill="#A1C69C",outline="")
    if growth>=steps:
        for i in range(8):
            a=i*math.pi/4
            x,y=80+15*math.cos(a),top+15*math.sin(a)
            canvas.create_oval(x-11,y-11,x+11,y+11,fill=petal,outline="")
        canvas.create_oval(69,top-11,91,top+11,fill=center,outline="")
    elif growth>0:
        canvas.create_oval(72,top-9,88,top+8,fill=petal,outline="")
    else:
        canvas.create_oval(73,top-5,87,top+4,fill="#9ABD87",outline="")

def garden_page(app):
    app.clear()
    db=app.store.db
    sun,dew=garden.wallet(db)
    app.heading("我的学习花园",f"阳光 {sun}     露水 {dew}     每天每道题首次答对并完成练习，各获得 1 份资源。")
    shop=ttk.Frame(app.page)
    shop.pack(fill="x",pady=(0,12))
    ttk.Label(shop,text="花种商店",font=("Microsoft YaHei UI",14,"bold")).pack(anchor="w")
    buttons=ttk.Frame(shop)
    buttons.pack(fill="x",pady=6)
    def buy(key):
        try:
            garden.plant(db,key)
            garden_page(app)
        except ValueError as e:
            messagebox.showinfo("花园",str(e),parent=app.root)
    for key,(name,cost,steps,_,_) in garden.FLOWERS.items():
        app.btn(buttons,f"{name} · {cost} 阳光",lambda k=key:buy(k)).pack(side="left",padx=(0,5))
    footer=ttk.Frame(app.page)
    footer.pack(side="bottom",fill="x")
    app.btn(footer,"返回学习首页",app.home,True).pack(side="right")
    ttk.Label(app.page,text="我的植物",font=("Microsoft YaHei UI",14,"bold")).pack(anchor="w")
    outer=ttk.Frame(app.page)
    outer.pack(fill="both",expand=True,pady=8)
    scroll=ttk.Scrollbar(outer,orient="vertical")
    scroll.pack(side="right",fill="y")
    surface=tk.Canvas(outer,bg=CREAM,highlightthickness=0,yscrollcommand=scroll.set)
    surface.pack(side="left",fill="both",expand=True)
    scroll.configure(command=surface.yview)
    body=ttk.Frame(surface)
    window=surface.create_window(0,0,window=body,anchor="nw")
    surface.bind("<Configure>",lambda e:surface.itemconfigure(window,width=e.width))
    body.bind("<Configure>",lambda e:surface.configure(scrollregion=surface.bbox("all")))
    def irrigate(pid):
        try:
            garden.water(db,pid)
            garden_page(app)
        except ValueError as e:
            messagebox.showinfo("花园",str(e),parent=app.root)
    rows=garden.plants(db)
    if not rows:
        ttk.Label(body,text="花园还空着呢。完成几道题，种下第一朵小花吧！",wraplength=650).pack(pady=45)
    for i,p in enumerate(rows):
        key=p["species"]
        name,_,steps,_,_=garden.FLOWERS[key]
        card=tk.Frame(body,bg="#FFFFFF",highlightbackground="#DCE5D8",highlightthickness=1,padx=8,pady=8)
        card.grid(row=i//3,column=i%3,padx=6,pady=6,sticky="nsew")
        body.columnconfigure(i%3,weight=1)
        image=tk.Canvas(card,width=160,height=150,bg=CREAM,highlightthickness=0)
        image.pack()
        illustration(image,key,p["growth"])
        tk.Label(card,text=name,bg="#FFFFFF",fg=INK,font=("Microsoft YaHei UI",12,"bold")).pack(pady=3)
        tk.Label(card,text="已开花" if p["growth"]>=steps else f"成长 {p['growth']} / {steps}",bg="#FFFFFF",fg=GREEN).pack()
        if p["growth"]<steps:
            app.btn(card,"浇水 · 1 露水",lambda pid=p["id"]:irrigate(pid)).pack(pady=6)
