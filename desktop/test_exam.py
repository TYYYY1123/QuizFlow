import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import Store, question, MODES, TYPES

class ExamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"exam.db"
        self.store = Store(self.path)
        self.addCleanup(self.store.db.close)
        self.bank,_ = self.store.add_bank("考试",[
            question("一",{"A":"甲","B":"乙"},"A"),
            question("二",{"A":"甲","B":"乙"},"B"),
            question("三",{},"参考",TYPES[3])])

    def test_navigation_and_lock(self):
        sid = self.store.start(self.bank,MODES[2])
        qids = json.loads(self.store.session(sid)["qids"])
        self.store.save_exam(sid,0,"A",2)
        self.assertEqual(self.store.session(sid)["pos"],2)
        self.store.save_exam(sid,2,"内容",0)
        self.store.save_exam(sid,0,"",1)
        self.assertNotIn(str(qids[0]),json.loads(self.store.session(sid)["responses"]))
        self.store.lock_exam(sid)
        with self.assertRaises(ValueError):
            self.store.save_exam(sid,1,"B")
        subjective = {qid:True for qid in qids if self.store.get_question(qid)["kind"]==TYPES[3]}
        score,total = self.store.finish(sid,subjective)
        self.assertEqual(total,3)
        self.assertEqual(len(self.store.wrong(self.bank)),3-score)

    def test_deadline_persists(self):
        with patch("core.time.time",return_value=1000):
            sid = self.store.start(self.bank,MODES[2],minutes=1)
            self.assertEqual(self.store.remaining(sid),60)
            self.store.save_exam(sid,0,"A")
        reopened = Store(self.path)
        try:
            with patch("core.time.time",return_value=1061):
                self.assertEqual(reopened.remaining(sid),0)
                with self.assertRaises(ValueError):
                    reopened.save_exam(sid,1,"B")
                reopened.lock_exam(sid)
                marks = {q["id"]:False for q in reopened.questions(self.bank) if q["kind"]==TYPES[3]}
                self.assertEqual(reopened.finish(sid,marks)[1],3)
        finally:
            reopened.db.close()

    def test_migration(self):
        old = Path(self.tmp.name)/"old.db"
        db = sqlite3.connect(old)
        db.execute("""CREATE TABLE sessions(id INTEGER PRIMARY KEY, bank INTEGER, mode TEXT,
            qids TEXT, responses TEXT DEFAULT '{}', pos INTEGER DEFAULT 0,
            done INTEGER DEFAULT 0, started TEXT, finished TEXT)""")
        db.execute("INSERT INTO sessions(id,bank,mode,qids) VALUES(1,1,'模拟考试','[]')")
        db.commit()
        db.close()
        store = Store(old)
        try:
            self.assertIsNone(store.session(1)["deadline"])
            self.assertEqual(store.session(1)["locked"],0)
        finally:
            store.db.close()

if __name__ == "__main__":
    unittest.main()
