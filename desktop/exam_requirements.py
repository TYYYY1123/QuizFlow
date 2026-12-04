"""Conservative Chinese exam-notice parser; all outputs require human review."""
import re
import unicodedata
from core import TYPES

TYPE_ALIASES = {"单项选择题":TYPES[0],"单选题":TYPES[0],"单选":TYPES[0],
                "多项选择题":TYPES[1],"多选题":TYPES[1],"多选":TYPES[1],
                "判断题":TYPES[2],"判断":TYPES[2],"简答题":TYPES[3],"简答":TYPES[3],
                "案例分析题":TYPES[4],"案例题":TYPES[4],"案例分析":TYPES[4]}
DIGITS="零一二三四五六七八九"
NUM=r"(?:\d{1,4}|[零一二两三四五六七八九十百]{1,5})"

def number(s):
    if s.isdecimal():
        return int(s)
    s=s.replace("两","二")
    if all(c in DIGITS for c in s):
        return int("".join(str(DIGITS.index(c)) for c in s))
    m=re.fullmatch(r"(?:(["+DIGITS+r"])百)?(?:(["+DIGITS+r"]?)十)?(零?["+DIGITS+r"])?",s)
    if not m or not s:
        raise ValueError("不支持的中文数字："+s)
    h,t,u=m.groups()
    return (DIGITS.index(h)*100 if h else 0)+(0 if t is None else (DIGITS.index(t) if t else 1)*10)+(DIGITS.index(u[-1]) if u else 0)

def parse_notice(text, topics):
    text=unicodedata.normalize("NFKC",text).strip()
    if not text or len(text)>12000:
        raise ValueError("考试要求长度须为1至12000字符")
    types,weights,warnings={}, {}, []
    aliases="|".join(sorted(map(re.escape,TYPE_ALIASES),key=len,reverse=True))
    def put(mapping,k,v,label):
        if k in mapping and mapping[k]!=v:
            warnings.append(f"{label}「{k}」出现冲突，请核对")
        else:
            mapping[k]=v
    for m in re.finditer(r"("+aliases+r")\s*(?:共|各|[:：])?\s*("+NUM+r")\s*(?:道\s*题|题|道)",text):
        put(types,TYPE_ALIASES[m[1]],number(m[2]),"题型")
    for m in re.finditer(r"("+NUM+r")\s*(?:道\s*题|题|道)\s*("+aliases+r")",text):
        put(types,TYPE_ALIASES[m[2]],number(m[1]),"题型")
    for topic in sorted(set(topics),key=len,reverse=True):
        if not topic or topic=="未分类":
            continue
        pattern=r"(?<![\w])"+re.escape(unicodedata.normalize("NFKC",topic))+r"\s*(?:知识点)?\s*(?:占比|占|[:：])?\s*(\d+(?:\.\d+)?)\s*%"
        # Chinese words often have no whitespace boundaries; match exact topic names,
        # but avoid partial names by requiring the percentage immediately after them.
        pattern=pattern.replace(r"(?<![\w])","")
        for m in re.finditer(pattern,text):
            put(weights,topic,float(m[1]),"知识点")
    totals=[number(m[1]) for m in re.finditer(r"(?:总题量|总题数|共计|共)\s*[:：]?\s*("+NUM+r")\s*(?:道题|题|道)",text)]
    # '单选题共10题' is a per-type count, not a total.
    totals=[number(m[1]) for m in re.finditer(r"(?:总题量|总题数|共计|(?<!题)共)\s*[:：]?\s*("+NUM+r")\s*(?:道题|题|道)",text)]
    if len(set(totals))>1:
        warnings.append("总题量存在多个不同值，请核对")
    total=totals[0] if totals else sum(types.values()) if types else None
    if types and total!=sum(types.values()):
        warnings.append("题型数量之和不等于总题量")
    if weights and abs(sum(weights.values())-100)>0.001:
        warnings.append("识别到的知识点百分比之和不是100%，请检查遗漏或重复")
    if not types and not weights:
        warnings.append("没有识别到明确题型数量或知识点占比")
    if total is None:
        warnings.append("未识别到总题量，请填写")
    if re.search(r"(?:每题|满分|分值|分/题|分／题)",text):
        warnings.append("当前考试等权计分，未自动应用每题分值")
    minutes=None
    times=[number(m[1]) for m in re.finditer(r"("+NUM+r")\s*分钟",text)]
    if len(set(times))==1 and 1<=times[0]<=600:
        minutes=times[0]
    elif times:
        warnings.append("考试时长无法唯一确认")
    if re.search(r"小时|分半",text):
        warnings.append("小时等复杂时长请手动填写")
    return {"total":total,"types":types,"topics":weights},minutes,warnings
