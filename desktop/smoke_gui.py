"""Run in a real/virtual display: python desktop/smoke_gui.py."""
import json
import tempfile
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from unittest.mock import patch
import app
from core import question, MODES

def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)

def button(ui,text):
    return next(w for w in widgets(ui.page) if isinstance(w,ttk.Button) and w.cget("text")==text)

def run():
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(app,"DATA",Path(tmp)):
            root = tk.Tk()
            ui = app.App(root)
            try:
                bank,_=ui.store.add_bank("GUI测试",[
                    question("一",{"A":"甲","B":"乙"},"A"),
                    question("二",{"A":"甲","B":"乙"},"B")])
                ui.bank=bank
                ui.sid=ui.store.start(bank,MODES[2],minutes=10)
                sid=ui.sid
                ui.show_question()
                root.update()
                first=ui.store.get_question(json.loads(ui.store.session(sid)["qids"])[0])
                radio=next(w for w in widgets(ui.page) if isinstance(w,ttk.Radiobutton) and w.cget("value")==first["answer"])
                radio.invoke()
                root.update()
                assert json.loads(ui.store.session(sid)["responses"])[str(first["id"])]==first["answer"]
                button(ui,"下一题").invoke()
                root.update()
                assert ui.store.session(sid)["pos"]==1
                button(ui,"上一题").invoke()
                root.update()
                assert ui.store.session(sid)["pos"]==0
                button(ui,"保存返回").invoke()
                root.update()
                assert ui.sid is None
                ui.sid=sid
                ui.show_question()
                root.update()
                radio=next(w for w in widgets(ui.page) if isinstance(w,ttk.Radiobutton) and w.cget("value")==first["answer"])
                assert root.getvar(str(radio.cget("variable")))==first["answer"]
                with patch.object(app.messagebox,"askyesno",return_value=True):
                    button(ui,"交卷").invoke()
                root.update()
                assert ui.store.session(sid)["done"]==1
                assert ui.store.history(bank)[0]["score"]==1
                print("Tk GUI smoke test passed")
            finally:
                ui.close()

if __name__=="__main__":
    run()
