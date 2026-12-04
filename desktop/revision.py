"""Offline, explainable revision scheduling based on completed attempts."""
from datetime import datetime, timezone, timedelta
import csv
import math

INTERVALS = (1, 3, 7, 14, 30, 60)

def utc_now():
    return datetime.now(timezone.utc)

def parse_utc(value):
    t = datetime.fromisoformat(value)
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)

def revision_items(store, bank, now=None):
    now = now or utc_now()
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    rows = store.db.execute("""
      SELECT a.question,a.correct,s.finished,a.id FROM attempts a
      JOIN sessions s ON s.id=a.session JOIN questions q ON q.id=a.question
      WHERE q.bank=? AND s.done=1 ORDER BY s.finished,a.id
    """,(bank,))
    histories = {}
    for row in rows:
        histories.setdefault(row["question"],[]).append(row)
    items = []
    for q in store.questions(bank):
        history = histories.get(q["id"],[])
        streak = 0
        for a in reversed(history):
            if not a["correct"]:
                break
            streak += 1
        wrong = sum(not a["correct"] for a in history)
        if not history:
            status, due, priority = "未练习", None, 1
        elif not streak:
            status, due, priority = "错题优先", parse_utc(history[-1]["finished"]), 0
        else:
            due = parse_utc(history[-1]["finished"]) + timedelta(days=INTERVALS[min(streak-1,len(INTERVALS)-1)])
            status, priority = ("到期复习",1) if due <= now else ("暂未到期",2)
        items.append(dict(id=q["id"],stem=q["stem"],kind=q["kind"],topic=q["topic"],
                          total=len(history),wrong=wrong,streak=streak,status=status,due=due,priority=priority))
    return sorted(items,key=lambda r:(r["priority"],r["due"] or now,-r["wrong"],r["id"]))

def recommended_ids(store, bank, limit=20, now=None):
    if type(limit) is not int or limit<=0:
        raise ValueError("复习题量必须是正整数")
    return [r["id"] for r in revision_items(store,bank,now) if r["priority"]<2][:limit]

def overview(store,bank,now=None):
    items = revision_items(store,bank,now)
    attempted = sum(r["total"]>0 for r in items)
    mastered = sum(r["streak"]>=3 for r in items)
    return dict(total=len(items),attempted=attempted,mastered=mastered,
                due=sum(r["priority"]<2 for r in items),
                wrong=sum(r["priority"]==0 for r in items),
                attempts=sum(r["total"] for r in items),
                errors=sum(r["wrong"] for r in items))

def export_report(store,bank,path):
    """CSV uses UTF-8 BOM for Excel; protect cells from spreadsheet formulas."""
    def safe(value):
        text = str(value)
        return "'"+text if text.lstrip().startswith(("=","+","-","@")) or text.startswith(("\t","\r","\n")) else text
    items = revision_items(store,bank)
    with open(path,"w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["题干","题型","知识点","作答次数","错误次数","连续正确次数","复习状态","下次复习时间（UTC）"])
        for r in items:
            writer.writerow([safe(r["stem"]),safe(r["kind"]),safe(r["topic"]),r["total"],
                             r["wrong"],r["streak"],r["status"],r["due"].isoformat() if r["due"] else ""])
