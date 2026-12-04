import unittest
from unittest.mock import patch
from core import TYPES
from local_ai import generate, grade, chat, MAX_SOURCE

class LocalAITests(unittest.TestCase):
    def test_generate_and_evidence(self):
        source="数据库主键能够唯一标识表中的一条记录。"
        good=dict(stem="主键有什么作用？",kind=TYPES[3],options=[],
                  answer="唯一标识一条记录",topic="数据库",explanation="主键是唯一标识。",
                  evidence="数据库主键能够唯一标识表中的一条记录")
        bad=dict(good,stem="错误依据",evidence="这段话没有出现在材料中")
        wrong=dict(good,stem="错误题型",kind=TYPES[0])
        def fake(model,instruction,data,schema):
            self.assertEqual(data["source"],source)
            self.assertEqual(data["count"],4)
            return {"questions":[good,bad,wrong,good]}
        qs,warnings=generate("test",source,4,[TYPES[3]],call=fake)
        self.assertEqual(len(qs),1)
        self.assertEqual(len(warnings),3)
        self.assertIn("【资料依据】",qs[0]["explanation"])

    def test_objective_validation(self):
        source="Python 字典可以存储键值对。"
        row=dict(stem="哪种类型支持键值对？",kind=TYPES[0],
                 options=[{"letter":"A","text":"dict"},{"letter":"B","text":"list"}],
                 answer="C",topic="Python",explanation="",evidence=source)
        qs,w=generate("test",source,1,[TYPES[0]],call=lambda *a:{"questions":[row]})
        self.assertFalse(qs)
        self.assertTrue(w)
        row["answer"]="A"
        qs,w=generate("test",source,1,[TYPES[0]],call=lambda *a:{"questions":[row]})
        self.assertEqual(qs[0]["answer"],"A")

    def test_limits_and_cloud_guard(self):
        for source,n in [("",1),("a"*(MAX_SOURCE+1),1),("valid",11)]:
            with self.assertRaises(ValueError):
                generate("test",source,n,[TYPES[0]],call=lambda *a:self.fail("network called"))
        with patch("local_ai.urllib.request.build_opener") as opener:
            for model in ("x-cloud","namespace/model",""):
                with self.assertRaises(ValueError):
                    chat(model,"instruction",{}, {})
            opener.assert_not_called()

    def test_grade(self):
        result={"score":80,"matched":["要点一"],"missing":["要点二"],"feedback":"补充第二个要点"}
        self.assertEqual(grade("test","题干","参考答案","作答",call=lambda *a:result),result)
        for bad in (dict(result,score=101),dict(result,score=True),dict(result,missing="bad")):
            with self.assertRaises(ValueError):
                grade("test","题干","参考答案","作答",call=lambda *a:bad)

if __name__=="__main__":
    unittest.main()
