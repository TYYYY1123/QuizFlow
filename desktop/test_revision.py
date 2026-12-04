import csv
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from core import Store, question, MODES
from revision import revision_items, recommended_ids, overview, export_report

class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.store=Store(self.path/"test.db")
        self.addCleanup(self.store.db.close)
        self.bank,_=self.store.add_bank("A",[
            question("=1+1",{"A":"甲","B":"乙"},"A"),
            question("二",{"A":"甲","B":"乙"},"A"),
            question("三",{"A":"甲","B":"乙"},"A")])
        self.other,_=self.store.add_bank("B",[question("其他",{"A":"甲","B":"乙"},"A")])
        self.ids=[r["id"] for r in self.store.questions(self.bank)]
        self.now=datetime(2026,1,10,tzinfo=timezone.utc)

    def attempt(self,qid,correct,when):
        sid=self.store.start(self.bank,MODES[0],count=1)
        with self.store.db:
            self.store.db.execute("UPDATE sessions SET qids=? WHERE id=?",(json.dumps([qid]),sid))
        self.store.save(sid,0,"A" if correct else "B")
        self.store.finish(sid,{})
        with self.store.db:
            self.store.db.execute("UPDATE sessions SET finished=? WHERE id=?",(when.isoformat(),sid))

    def test_due_and_priority(self):
        self.attempt(self.ids[0],False,self.now-timedelta(hours=1))
        self.attempt(self.ids[1],True,self.now-timedelta(hours=2))
        items=revision_items(self.store,self.bank,self.now)
        self.assertEqual([x["status"] for x in items],["错题优先","未练习","暂未到期"])
        self.assertEqual(recommended_ids(self.store,self.bank,20,self.now),[self.ids[0],self.ids[2]])
        self.assertEqual(overview(self.store,self.bank,self.now)["due"],2)
        self.assertEqual(overview(self.store,self.other,self.now)["attempts"],0)
        self.assertEqual(len(recommended_ids(self.store,self.bank,20,self.now+timedelta(days=1))),3)

    def test_streak_and_reset(self):
        for d in (3,2,1):
            self.attempt(self.ids[0],True,self.now-timedelta(days=d))
        item=next(r for r in revision_items(self.store,self.bank,self.now) if r["id"]==self.ids[0])
        self.assertEqual(item["streak"],3)
        self.assertEqual(item["due"],self.now+timedelta(days=6))
        self.assertEqual(overview(self.store,self.bank,self.now)["mastered"],1)
        self.attempt(self.ids[0],False,self.now)
        item=revision_items(self.store,self.bank,self.now)[0]
        self.assertEqual(item["streak"],0)
        self.assertEqual(item["status"],"错题优先")

    def test_recommended_mode_and_export(self):
        sid=self.store.start(self.bank,MODES[4],count=2)
        self.assertEqual(len(json.loads(self.store.session(sid)["qids"])),2)
        path=self.path/"report.csv"
        export_report(self.store,self.bank,path)
        with path.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.reader(f))
        self.assertEqual(len(rows),4)
        self.assertTrue(any(r[0]=="'=1+1" for r in rows))

if __name__=="__main__":
    unittest.main()
