import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from core import Store, question, TYPES, MODES
from exam_requirements import parse_notice, number

class RequirementTests(unittest.TestCase):
    def test_notice(self):
        plan,minutes,warnings=parse_notice(
            "共20题，单选题十二题，判断题8题。数据库占60%，Python占40%。考试90分钟。",
            ["数据库","Python"])
        self.assertEqual(plan["total"],20)
        self.assertEqual(plan["types"],{TYPES[0]:12,TYPES[2]:8})
        self.assertEqual(plan["topics"],{"数据库":60.0,"Python":40.0})
        self.assertEqual(minutes,90)
        self.assertEqual(warnings,[])
        self.assertEqual(number("一百零五"),105)
        self.assertEqual(number("二十"),20)
        self.assertEqual(number("两百"),200)

    def test_conflict(self):
        plan,minutes,warnings=parse_notice("共20题，单选题5题，判断题10题。数据库占60%。每题2分。",["数据库"])
        self.assertEqual(plan["total"],20)
        self.assertGreaterEqual(len(warnings),3)

class PersistenceTests(unittest.TestCase):
    def test_feedback_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"study.sqlite3"
            store=Store(path)
            try:
                bank,_=store.add_bank("测试",[question("解释主键",{},"唯一标识",TYPES[3])])
                sid=store.start(bank,MODES[0])
                qid=json.loads(store.session(sid)["qids"])[0]
                store.save(sid,0,"区分记录")
                result={"score":70,"matched":["区分"],"missing":["唯一"],"feedback":"补充唯一性"}
                store.save_ai_feedback(sid,qid,"test-model",result)
                self.assertEqual(store.ai_feedback(sid,qid)["result"],result)
                store.finish(sid,{qid:True})
                self.assertEqual(store.ai_feedback(sid,qid)["model"],"test-model")
                dest=Path(d)/"backup.sqlite3"
                store.backup(dest)
                with self.assertRaises(ValueError):
                    store.backup(dest)
                with self.assertRaises(ValueError):
                    store.backup(path)
                db=sqlite3.connect(dest)
                try:
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                    self.assertEqual(db.execute("SELECT count(*) FROM ai_feedback").fetchone()[0],1)
                finally:
                    db.close()
            finally:
                store.db.close()

if __name__=="__main__":
    unittest.main()
