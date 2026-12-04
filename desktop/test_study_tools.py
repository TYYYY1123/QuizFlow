import unittest
import random
import tempfile
from pathlib import Path
from core import Store, question, TYPES, MODES
from study_tools import generate_from_notes, select_blueprint

class StudyToolsTests(unittest.TestCase):
    def test_notes(self):
        qs, skipped = generate_from_notes("# 数据库\n主键：唯一标识记录\n这是一段普通文字\n主键：唯一标识记录\n外键：关联其他表的字段")
        self.assertEqual(len(qs),2)
        self.assertEqual(len(skipped),2)
        self.assertEqual(qs[0]["topic"],"数据库")
        self.assertEqual(qs[0]["kind"],TYPES[3])
        self.assertEqual(qs[0]["answer"],"唯一标识记录")

    def test_blueprint(self):
        # A greedy choice can fail: single can cover X or Y, multiple can only cover X.
        rows = [{"id":1,"kind":TYPES[0],"topic":"X"},
                {"id":2,"kind":TYPES[0],"topic":"Y"},
                {"id":3,"kind":TYPES[1],"topic":"X"}]
        plan = {"total":2,"types":{TYPES[0]:1,TYPES[1]:1},"topics":{"X":50,"Y":50}}
        for seed in range(10):
            got = select_blueprint(rows,plan,random.Random(seed))
            self.assertEqual({r["id"] for r in got},{2,3})
        with self.assertRaises(ValueError):
            select_blueprint(rows,{"total":2,"types":{TYPES[1]:2}})
        with self.assertRaises(ValueError):
            select_blueprint(rows,{"total":2,"topics":{"Z":100}})
        self.assertEqual(len(select_blueprint(rows,{"total":1})),1)

    def test_edit_and_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp)/"test.db")
            try:
                q1=question("一",{"A":"甲","B":"乙"},"A",topic="X")
                q2=question("二",{"A":"甲","B":"乙"},"B",topic="Y")
                bank,_=store.add_bank("测试",[q1,q2])
                qid=store.questions(bank)[0]["id"]
                store.edit_question(bank,qid,question("修改后",{"A":"甲","B":"乙"},"A",topic="X"))
                self.assertEqual(store.get_question(qid)["stem"],"修改后")
                sid=store.start(bank,MODES[2],blueprint={"total":1,"topics":{"X":100}})
                self.assertEqual(store.session(sid)["qids"],"["+str(qid)+"]")
                with self.assertRaises(ValueError):
                    store.edit_question(bank,qid,q1)
                store.save(sid,0,"A")
                self.assertEqual(store.finish(sid,{}),(1,1))
            finally:
                store.db.close()

if __name__ == "__main__":
    unittest.main()
