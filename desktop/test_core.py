import tempfile
import unittest
from pathlib import Path
from core import Store, TYPES, MODES, question, parse_text, parse_rows, import_file

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"test.db"
        self.store = Store(self.path)
        self.addCleanup(self.store.db.close)
        self.qs = [
            question("单选示例",{"A":"甲","B":"乙"},"A",TYPES[0],"基础"),
            question("多选示例",{"A":"甲","B":"乙","C":"丙"},"BA",TYPES[1],"基础"),
            question("判断示例",{},"对",TYPES[2],"判断"),
            question("简答示例",{},"参考",TYPES[3],"理论"),
            question("案例示例",{},"分析",TYPES[4],"理论")]
        self.bank,n = self.store.add_bank("题库一",self.qs)
        self.assertEqual(n,5)

    def test_import(self):
        sample = "1. 示例\nA.甲\nB.乙\nA\n\n判断题\n2. 正确吗\n答案：对\n知识点：基础\n\n简答题\n3. 为什么\n参考答案：原因\n解析：详解\n"
        qs,w = parse_text(sample)
        self.assertEqual(w,[])
        self.assertEqual([q["kind"] for q in qs],[TYPES[0],TYPES[2],TYPES[3]])
        self.assertEqual(qs[1]["topic"],"基础")
        qs,w = parse_rows([{"题目":"题干","A":"甲","B":"乙","答案":"C"}])
        self.assertEqual(len(qs),0)
        self.assertEqual(len(w),1)
        original = Path(__file__).resolve().parent.parent/"data"/"questions.txt"
        qs,w = import_file(original)
        self.assertGreater(len(qs),0)
        self.assertEqual(w,[])

    def test_bank_isolation_dedup_and_reopen(self):
        _,n = self.store.add_bank("题库一",self.qs)
        self.assertEqual(n,0)
        other,n = self.store.add_bank("题库二",self.qs)
        self.assertNotEqual(other,self.bank)
        self.assertEqual(n,5)
        sid = self.store.start(self.bank,MODES[0],count=2)
        self.store.save(sid,0,"B")
        second = Store(self.path)
        try:
            self.assertEqual(second.session(sid)["pos"],1)
            self.assertEqual(len(second.unfinished(other)),0)
            self.assertEqual(len(second.questions(other)),5)
        finally:
            second.db.close()
        self.store.save(sid,1,"AB")
        self.assertEqual(self.store.finish(sid,{}),(1,2))
        self.assertEqual(len(self.store.wrong(self.bank)),1)
        self.assertEqual(len(self.store.wrong(other)),0)
        retry = self.store.start(self.bank,MODES[3])
        self.store.save(retry,0,"A")
        self.assertEqual(self.store.finish(retry,{}),(1,1))
        self.assertEqual(len(self.store.wrong(self.bank)),0)
        self.assertEqual(len(self.store.history(self.bank)),2)
        self.assertEqual(self.store.topics(self.bank)[0]["mistakes"],1)

    def test_exam_and_subjective(self):
        with self.assertRaises(ValueError):
            self.store.start(self.bank,MODES[2],quotas={TYPES[3]:2})
        sid = self.store.start(self.bank,MODES[2],quotas={TYPES[3]:1,TYPES[4]:1})
        import json
        qids = json.loads(self.store.session(sid)["qids"])
        with self.assertRaises(ValueError):
            self.store.finish(sid,{})
        for i,qid in enumerate(qids):
            self.store.save(sid,i,"我的答案")
        with self.assertRaises(ValueError):
            self.store.finish(sid,{qids[0]:True})
        self.assertEqual(self.store.finish(sid,{qids[0]:True,qids[1]:False}),(1,2))
        self.assertEqual(len(self.store.wrong(self.bank)),1)

if __name__ == "__main__":
    unittest.main()
