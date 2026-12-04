"""Offline study-note conversion and exam blueprints (no API or network)."""
import json
import math
import random
import re
from pathlib import Path
from core import question, TYPES

def read_notes(path):
    path = Path(path)
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".docx":
        from docx import Document
        d = Document(path)
        return "\n".join([p.text for p in d.paragraphs] +
                         ["：".join(c.text for c in r.cells) for t in d.tables for r in t.rows])
    if path.suffix.lower() == ".pdf":
        from PyPDF2 import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    raise ValueError("复习笔记支持 TXT、DOCX、文字型 PDF")

def generate_from_notes(text):
    """Create self-assessed questions from explicit term-definition notes."""
    result, skipped, seen = [], [], set()
    topic = "未分类"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = re.fullmatch(r"(?:#{1,6}\s*|知识点[:：]\s*)(.+)", line)
        if heading:
            topic = heading[1].strip()
            continue
        line = re.sub(r"^(?:[-*]\s+|\d+[.、．]\s*)", "", line)
        pair = re.match(r"^([^:：\n]{1,60})[:：]\s*(.{2,})$", line)
        if not pair:
            skipped.append(line[:70])
            continue
        term, definition = (x.strip() for x in pair.groups())
        if not term or term == definition or (term, definition) in seen:
            skipped.append(line[:70])
            continue
        seen.add((term, definition))
        result.append(question("请解释：" + term, {}, definition, TYPES[3], topic,
                               "由笔记中的原始定义生成，请核对参考答案。"))
    return result, skipped

def load_blueprint(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)

def select_blueprint(rows, plan, rng=None):
    """Exact type quotas and/or topic weights; largest remainder + constrained matching."""
    rng = rng or random
    if not isinstance(plan, dict):
        raise ValueError("组卷配置必须是 JSON 对象")
    types, topics = plan.get("types", {}), plan.get("topics", {})
    total = plan.get("total")
    if not isinstance(types, dict) or not isinstance(topics, dict):
        raise ValueError("types 和 topics 必须是对象")
    if any(k not in TYPES or type(v) is not int or v < 0 for k,v in types.items()):
        raise ValueError("题型数量无效")
    if total is None and types:
        total = sum(types.values())
    if type(total) is not int or total < 1 or total > len(rows):
        raise ValueError("总题量无效或题库题量不足")
    if types and sum(types.values()) != total:
        raise ValueError("题型数量之和必须等于总题量")
    if any(not isinstance(k,str) or not k.strip() or type(v) not in (int,float)
           or not math.isfinite(v) or v < 0 for k,v in topics.items()):
        raise ValueError("知识点权重必须是非负有限数字")
    if topics:
        weight = sum(topics.values())
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError("知识点权重之和必须大于0")
        exact = {k:total*v/weight for k,v in topics.items()}
        target = {k:math.floor(v) for k,v in exact.items()}
        for k in sorted(exact,key=lambda k:exact[k]-target[k],reverse=True)[:total-sum(target.values())]:
            target[k]+=1
    else:
        target = {"*":total}
    types = types or {"*":total}
    pool = list(rows)
    rng.shuffle(pool)
    # Flow graph: source -> type -> topic -> sink. Edge capacities reflect actual pools.
    source, sink = ("s",""), ("z","")
    caps, adj = {}, {}
    def edge(a,b,n):
        caps[a,b] = n
        caps[b,a] = 0
        adj.setdefault(a,[]).append(b)
        adj.setdefault(b,[]).append(a)
    grouped = {}
    for row in pool:
        k = row["kind"] if "*" not in types else "*"
        t = row["topic"] if "*" not in target else "*"
        if k in types and t in target:
            grouped.setdefault((k,t),[]).append(row)
    for k,n in types.items():
        edge(source,("k",k),n)
    for (k,t),items in grouped.items():
        edge(("k",k),("t",t),len(items))
    for t,n in target.items():
        edge(("t",t),sink,n)
    flow = 0
    while flow < total:
        parent = {source:None}
        queue = [source]
        for a in queue:
            for b in adj.get(a,[]):
                if b not in parent and caps[a,b] > 0:
                    parent[b] = a
                    queue.append(b)
            if sink in parent:
                break
        if sink not in parent:
            raise ValueError("题库无法同时满足题型与知识点配额，请调整配置或增加题目")
        n, b = total-flow, sink
        while b != source:
            a = parent[b]
            n = min(n,caps[a,b])
            b = a
        b = sink
        while b != source:
            a = parent[b]
            caps[a,b] -= n
            caps[b,a] += n
            b = a
        flow += n
    selected = []
    for (k,t),items in grouped.items():
        selected.extend(items[:caps[("t",t),("k",k)]])
    rng.shuffle(selected)
    return selected
