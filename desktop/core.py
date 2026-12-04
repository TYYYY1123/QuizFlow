"""QuizFlow desktop: structured import and persistent study sessions."""
import csv
import json
import random
import re
import sqlite3
import garden
import time
from pathlib import Path

TYPES = ("单选题", "多选题", "判断题", "简答题", "案例分析题")
MODES = ("顺序练习", "随机练习", "模拟考试", "错题重做", "推荐复习")
ALIASES = {"single": TYPES[0], "multiple": TYPES[1], "truefalse": TYPES[2],
           "short": TYPES[3], "case": TYPES[4], "选择题": TYPES[0], "单选": TYPES[0],
           "多选": TYPES[1], "判断": TYPES[2], "简答": TYPES[3], "案例": TYPES[4]}
TF = {"正确": "A", "对": "A", "true": "A", "t": "A", "√": "A", "是": "A", "a": "A",
      "错误": "B", "错": "B", "false": "B", "f": "B", "×": "B", "否": "B", "b": "B"}

def question(stem, options, answer, kind="", topic="未分类", explanation=""):
    stem, answer = str(stem or "").strip(), str(answer or "").strip()
    options = {str(k).upper(): str(v).strip() for k, v in options.items() if v is not None and str(v).strip()}
    kind = ALIASES.get(str(kind).strip().lower(), str(kind).strip())
    if not kind:
        if options:
            kind = TYPES[1] if len(re.findall("[A-H]", answer.upper())) > 1 else TYPES[0]
        elif answer.lower() in TF:
            kind = TYPES[2]
        else:
            kind = TYPES[3]
    if kind not in TYPES or not stem or not answer:
        raise ValueError("缺少题干、参考答案，或题型无效")
    if kind == TYPES[2]:
        # Explicit A/B options can be in either order; respect supplied labels.
        options = options or {"A": "正确", "B": "错误"}
        if answer.upper() in options:
            answer = answer.upper()
        else:
            desired = TF.get(answer.lower())
            matches = [k for k,v in options.items() if TF.get(v.lower()) == desired and desired]
            if len(matches) != 1:
                raise ValueError("判断题答案与选项不一致")
            answer = matches[0]
    elif kind in TYPES[:2]:
        normalized = re.sub(r"[\s,，、;；/]+", "", answer.upper())
        if not re.fullmatch("[A-H]+", normalized):
            raise ValueError("选择题答案须为选项字母")
        answer = "".join(sorted(set(normalized)))
        if len(options) < 2 or any(c not in options for c in answer):
            raise ValueError("选择题选项不全或答案超出选项范围")
        if kind == TYPES[0] and len(answer) != 1:
            raise ValueError("单选题只能有一个答案")
    else:
        options = {}
    return dict(stem=stem, options=options, answer=answer, kind=kind,
                topic=str(topic or "未分类").strip() or "未分类", explanation=str(explanation or "").strip())

def parse_text(text):
    """Accept numbered blocks, A. options, 答案/解析/知识点 labels and legacy six-line blocks."""
    questions, warnings = [], []
    current = None
    section = ""
    field = "stem"
    def flush():
        nonlocal current
        if current:
            try:
                questions.append(question(**current))
            except ValueError as e:
                warnings.append(current["stem"][:45] + "：" + str(e))
        current = None
    for raw in text.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line:
            if current and current["answer"]:
                flush()
            continue
        heading = re.fullmatch(r"(?:[一二三四五六七八九十\d]+[、.．]\s*)?(单项选择题|单选题|多项选择题|多选题|判断题|简答题|案例分析题)[：:]?", line)
        if heading:
            flush()
            section = {"单项选择题": TYPES[0], "多项选择题": TYPES[1]}.get(heading[1], heading[1])
            continue
        numbered = re.match(r"^(?:第\s*(\d+)\s*题[：:.、]?|(\d+)[.．、)）])\s*(.+)", line)
        if numbered:
            flush()
            line = numbered[3]
        if current is None:
            current = dict(stem=line, options={}, answer="", kind=section, topic="未分类", explanation="")
            field = "stem"
            continue
        opt = re.match(r"^([A-Ha-h])[.．、:：)）]\s*(.+)$", line)
        label = re.match(r"^(参考答案|正确答案|答案|解析|知识点|题型)\s*[:：]\s*(.*)$", line)
        if opt:
            current["options"][opt[1].upper()] = opt[2]
            field = "option:" + opt[1].upper()
        elif label:
            field = {"参考答案":"answer","正确答案":"answer","答案":"answer",
                     "解析":"explanation","知识点":"topic","题型":"kind"}[label[1]]
            current[field] = label[2]
        elif current["options"] and not current["answer"] and re.fullmatch(r"[A-Ha-h](?:[\s,，、]*[A-Ha-h])*", line):
            current["answer"] = line
            field = "answer"
        elif field.startswith("option:"):
            current["options"][field[-1]] += "\n" + line
        elif field in ("stem", "answer", "explanation"):
            current[field] += "\n" + line
        else:
            warnings.append("无法识别：" + line[:45])
    flush()
    return questions, warnings

def parse_rows(rows):
    questions, warnings = [], []
    for i, raw in enumerate(rows, 2):
        row = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}
        def get(*keys, default=""):
            return next((row[k] for k in keys if k in row and row[k] is not None and str(row[k]).strip()), default)
        try:
            questions.append(question(get("question","stem","题干","题目"),
                {k: get(k.lower(), "选项"+k) for k in "ABCDEFGH"},
                get("answer","答案","参考答案"), get("type","kind","题型"),
                get("topic","知识点",default="未分类"), get("explanation","解析")))
        except ValueError as e:
            warnings.append(f"第{i}行：{e}")
    return questions, warnings

def import_file(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            return parse_rows(csv.DictReader(f))
    if suffix == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            rows = book.active.values
            headers = next(rows, ())
            return parse_rows(dict(zip(headers, row)) for row in rows)
        finally:
            book.close()
    if suffix == ".docx":
        from docx import Document
        doc = Document(path)
        questions, warnings = parse_text("\n".join(p.text for p in doc.paragraphs))
        for table in doc.tables:
            rows = [[c.text for c in r.cells] for r in table.rows]
            if rows:
                q, w = parse_rows(dict(zip(rows[0], r)) for r in rows[1:])
                questions.extend(q)
                warnings.extend(w)
        return questions, warnings
    if suffix == ".pdf":
        from PyPDF2 import PdfReader
        text = "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
        if not text.strip():
            return [], ["PDF没有可提取文字，扫描件须先OCR"]
        return parse_text(text)
    if suffix == ".txt":
        return parse_text(path.read_text(encoding="utf-8-sig"))
    raise ValueError("不支持该文件格式")

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS banks(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY, bank INTEGER NOT NULL REFERENCES banks(id),
          stem TEXT NOT NULL, options TEXT NOT NULL, answer TEXT NOT NULL, kind TEXT NOT NULL,
          topic TEXT NOT NULL, explanation TEXT NOT NULL, UNIQUE(bank,stem,options,answer,kind));
        CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, bank INTEGER NOT NULL REFERENCES banks(id),
          mode TEXT NOT NULL, qids TEXT NOT NULL, responses TEXT NOT NULL DEFAULT '{}',
          pos INTEGER NOT NULL DEFAULT 0, done INTEGER NOT NULL DEFAULT 0, started TEXT DEFAULT CURRENT_TIMESTAMP,
          finished TEXT);
        CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, session INTEGER NOT NULL REFERENCES sessions(id),
          question INTEGER NOT NULL REFERENCES questions(id), response TEXT NOT NULL, correct INTEGER NOT NULL,
          UNIQUE(session,question));
        CREATE TABLE IF NOT EXISTS ai_feedback(
          session INTEGER NOT NULL REFERENCES sessions(id), question INTEGER NOT NULL REFERENCES questions(id),
          model TEXT NOT NULL, response TEXT NOT NULL, result TEXT NOT NULL,
          created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(session,question));
        """)
        garden.init(self.db)
        columns = {r["name"] for r in self.db.execute("PRAGMA table_info(sessions)")}
        with self.db:
            for name, definition in (("deadline","REAL"),("locked","INTEGER NOT NULL DEFAULT 0")):
                if name not in columns:
                    self.db.execute(f"ALTER TABLE sessions ADD COLUMN {name} {definition}")
    def banks(self):
        return self.db.execute("SELECT b.id,b.name,COUNT(q.id) n FROM banks b LEFT JOIN questions q ON q.bank=b.id GROUP BY b.id ORDER BY b.name").fetchall()
    def add_bank(self, name, questions):
        name = name.strip()
        if not name or not questions:
            raise ValueError("题库名称和有效题目不能为空")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO banks(name) VALUES(?)", (name,))
            bank = self.db.execute("SELECT id FROM banks WHERE name=?", (name,)).fetchone()[0]
            before = self.db.total_changes
            for q in questions:
                self.db.execute("INSERT OR IGNORE INTO questions(bank,stem,options,answer,kind,topic,explanation) VALUES(?,?,?,?,?,?,?)",
                    (bank,q["stem"],json.dumps(q["options"],ensure_ascii=False,sort_keys=True),q["answer"],q["kind"],q["topic"],q["explanation"]))
            return bank, self.db.total_changes-before
    def edit_question(self, bank, qid, q):
        # Preserve historical scoring: do not change a question already used in any session.
        if not self.db.execute("SELECT 1 FROM questions WHERE id=? AND bank=?",(qid,bank)).fetchone():
            raise ValueError("题目不存在")
        for row in self.db.execute("SELECT qids FROM sessions WHERE bank=?",(bank,)):
            if qid in json.loads(row["qids"]):
                raise ValueError("题目已进入练习记录，不能直接覆盖；请在新题库导入修订版")
        try:
            with self.db:
                self.db.execute("UPDATE questions SET stem=?,options=?,answer=?,kind=?,topic=?,explanation=? WHERE id=? AND bank=?",
                    (q["stem"],json.dumps(q["options"],ensure_ascii=False,sort_keys=True),q["answer"],q["kind"],q["topic"],q["explanation"],qid,bank))
        except sqlite3.IntegrityError as e:
            raise ValueError("与题库中已有题目重复") from e
    def questions(self, bank):
        return self.db.execute("SELECT * FROM questions WHERE bank=? ORDER BY id",(bank,)).fetchall()
    def get_question(self, qid):
        return self.db.execute("SELECT * FROM questions WHERE id=?",(qid,)).fetchone()
    def wrong(self, bank):
        return self.db.execute("""SELECT q.* FROM questions q JOIN attempts a ON a.id=
          (SELECT MAX(id) FROM attempts WHERE question=q.id) WHERE q.bank=? AND a.correct=0 ORDER BY q.id""",(bank,)).fetchall()
    def start(self, bank, mode, count=None, quotas=None, blueprint=None, minutes=None):
        if mode not in MODES:
            raise ValueError("未知模式")
        if minutes is not None and (mode != MODES[2] or type(minutes) is not int or not 1 <= minutes <= 600):
            raise ValueError("考试时长须为1至600分钟")
        deadline = time.time() + minutes * 60 if minutes is not None else None
        rows = self.wrong(bank) if mode == MODES[3] else self.questions(bank)
        if mode == MODES[4]:
            from revision import recommended_ids
            ids = recommended_ids(self,bank,limit=count if count is not None else 20)
            rows = [self.get_question(qid) for qid in ids]
        if blueprint is not None:
            if mode != MODES[2] or quotas is not None or count is not None:
                raise ValueError("组卷配置只能单独用于模拟考试")
            from study_tools import select_blueprint
            rows = select_blueprint(rows, blueprint)
        elif quotas is not None:
            selected = []
            if mode != MODES[2] or any(k not in TYPES or not isinstance(n,int) or n<0 for k,n in quotas.items()):
                raise ValueError("题型配额无效")
            for k,n in quotas.items():
                pool = [r for r in rows if r["kind"] == k]
                if n > len(pool):
                    raise ValueError(f"{k}数量不足（仅{len(pool)}题）")
                selected.extend(random.sample(pool,n))
            rows = selected
        else:
            rows = list(rows)
        if mode in (MODES[1],MODES[2]):
            random.shuffle(rows)
        if count is not None:
            if count <= 0:
                raise ValueError("题量必须大于0")
            rows = rows[:count]
        if not rows:
            raise ValueError("没有可练习的题目")
        with self.db:
            return self.db.execute("INSERT INTO sessions(bank,mode,qids,deadline) VALUES(?,?,?,?)",
                (bank,mode,json.dumps([r["id"] for r in rows]),deadline)).lastrowid
    def session(self, sid):
        return self.db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
    def unfinished(self, bank):
        return self.db.execute("SELECT * FROM sessions WHERE bank=? AND done=0 ORDER BY id DESC",(bank,)).fetchall()
    def remaining(self, sid):
        s = self.session(sid)
        return None if s["deadline"] is None else max(0, s["deadline"]-time.time())
    def save_exam(self, sid, pos, response, destination=None):
        s = self.session(sid)
        qids = json.loads(s["qids"])
        if s["mode"] != MODES[2] or s["done"] or s["locked"] or self.remaining(sid) == 0:
            raise ValueError("试卷已锁定或考试时间已结束")
        destination = pos if destination is None else destination
        if not 0 <= pos < len(qids) or not 0 <= destination < len(qids):
            raise ValueError("答题位置无效")
        responses = json.loads(s["responses"])
        if str(response).strip():
            responses[str(qids[pos])] = str(response).strip()
        else:
            responses.pop(str(qids[pos]),None)
        with self.db:
            self.db.execute("UPDATE sessions SET responses=?,pos=? WHERE id=?",
                (json.dumps(responses,ensure_ascii=False),destination,sid))
    def lock_exam(self, sid):
        s = self.session(sid)
        if s["mode"] != MODES[2] or s["done"]:
            raise ValueError("试卷状态无效")
        with self.db:
            self.db.execute("UPDATE sessions SET locked=1 WHERE id=?",(sid,))
    def save(self, sid, pos, response):
        s = self.session(sid)
        qids = json.loads(s["qids"])
        if s["done"] or s["locked"] or self.remaining(sid) == 0 or not 0 <= pos < len(qids):
            raise ValueError("答题位置无效")
        responses = json.loads(s["responses"])
        responses[str(qids[pos])] = str(response)
        with self.db:
            self.db.execute("UPDATE sessions SET responses=?,pos=? WHERE id=?",
                            (json.dumps(responses,ensure_ascii=False),pos+1,sid))
    def finish(self, sid, subjective):
        s = self.session(sid)
        if s["done"]:
            raise ValueError("本次练习已提交")
        qids, responses = json.loads(s["qids"]), json.loads(s["responses"])
        if not s["locked"] and any(str(qid) not in responses for qid in qids):
            raise ValueError("还有未作答的题目")
        score = 0
        with self.db:
            for qid in qids:
                q = self.get_question(qid)
                response = responses.get(str(qid),"")
                if not response.strip():
                    correct = False
                elif q["kind"] in TYPES[3:]:
                    if qid not in subjective:
                        raise ValueError("主观题尚未自评")
                    correct = bool(subjective[qid])
                else:
                    correct = is_correct(q,response)
                score += int(correct)
                if correct:
                    garden.reward(self.db,qid)
                self.db.execute("INSERT INTO attempts(session,question,response,correct) VALUES(?,?,?,?)",
                                (sid,qid,response,int(correct)))
            self.db.execute("UPDATE sessions SET done=1,finished=CURRENT_TIMESTAMP WHERE id=?",(sid,))
        return score,len(qids)
    def save_ai_feedback(self,sid,qid,model,result):
        session=self.session(sid)
        if session is None or session["done"] or qid not in json.loads(session["qids"]):
            raise ValueError("批改记录不属于当前未完成练习")
        responses=json.loads(session["responses"])
        response=responses.get(str(qid),"")
        q=self.get_question(qid)
        if q["kind"] not in TYPES[3:] or not response.strip():
            raise ValueError("只保存已作答的主观题批改")
        if not isinstance(result,dict) or type(result.get("score")) is not int or not 0<=result["score"]<=100:
            raise ValueError("AI 建议分无效")
        for k in ("matched","missing"):
            if not isinstance(result.get(k),list) or any(not isinstance(x,str) for x in result[k]):
                raise ValueError("AI 要点格式无效")
        if not isinstance(result.get("feedback"),str):
            raise ValueError("AI 建议格式无效")
        with self.db:
            self.db.execute("""INSERT OR REPLACE INTO ai_feedback(session,question,model,response,result)
                              VALUES(?,?,?,?,?)""",(sid,qid,model,response,json.dumps(result,ensure_ascii=False)))
    def ai_feedback(self,sid,qid):
        row=self.db.execute("SELECT * FROM ai_feedback WHERE session=? AND question=?",(sid,qid)).fetchone()
        if not row:
            return None
        session=self.session(sid)
        if row["response"]!=json.loads(session["responses"]).get(str(qid)):
            return None
        return {"model":row["model"],"result":json.loads(row["result"]),"created":row["created"]}
    def backup(self,path):
        import os
        import tempfile
        from contextlib import closing
        from pathlib import Path
        destination=Path(path).resolve()
        original=Path(self.db.execute("PRAGMA database_list").fetchone()["file"]).resolve()
        if destination==original:
            raise ValueError("备份文件不能覆盖正在使用的数据库")
        if destination.exists():
            raise ValueError("备份文件已存在，请使用新文件名")
        fd,tmp=tempfile.mkstemp(prefix=".quizflow-backup-",dir=destination.parent)
        os.close(fd)
        try:
            with closing(sqlite3.connect(tmp)) as target:
                self.db.backup(target)
            # Atomic no-overwrite placement on the same filesystem.
            os.link(tmp,destination)
        finally:
            os.unlink(tmp)
    def history(self, bank):
        return self.db.execute("""SELECT s.id,s.mode,s.finished,COUNT(a.id) total,SUM(a.correct) score
          FROM sessions s JOIN attempts a ON a.session=s.id WHERE s.bank=? AND s.done=1 GROUP BY s.id ORDER BY s.id DESC""",(bank,)).fetchall()
    def topics(self, bank):
        return self.db.execute("""SELECT q.topic,COUNT(*) total,SUM(1-a.correct) mistakes
          FROM attempts a JOIN questions q ON a.question=q.id WHERE q.bank=? GROUP BY q.topic
          ORDER BY 1.0*SUM(1-a.correct)/COUNT(*) DESC, COUNT(*) DESC""",(bank,)).fetchall()

def is_correct(q, response):
    return "".join(sorted(set(str(response).upper().strip()))) == q["answer"]
