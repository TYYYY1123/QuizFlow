import json
import tempfile
import unittest
from pathlib import Path
from core import Store, MODES, question
import garden

class GardenTests(unittest.TestCase):
    def test_rewards_and_growth(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"garden.sqlite3"
            store=Store(path)
            try:
                bank,_=store.add_bank("花园测试",[
                    question(str(i),{"A":"正确","B":"错误"},"A") for i in range(4)])
                for _ in range(2):
                    sid=store.start(bank,MODES[0])
                    for pos in range(4):
                        store.save(sid,pos,"A" if pos<3 else "B")
                    self.assertEqual(store.finish(sid,{}),(3,4))
                self.assertEqual(garden.wallet(store.db),(3,3))
                with self.assertRaises(ValueError):
                    garden.plant(store.db,"tulip")
                pid=garden.plant(store.db,"daisy")
                self.assertEqual(garden.wallet(store.db),(0,3))
                for _ in range(3):
                    garden.water(store.db,pid)
                self.assertEqual(garden.wallet(store.db),(0,0))
                with self.assertRaises(ValueError):
                    garden.water(store.db,pid)
                qid=store.questions(bank)[0]["id"]
                with store.db:
                    self.assertTrue(garden.reward(store.db,qid,"2000-01-01"))
                    self.assertFalse(garden.reward(store.db,qid,"2000-01-01"))
                self.assertEqual(garden.wallet(store.db),(1,1))
            finally:
                store.db.close()
            reopened=Store(path)
            try:
                self.assertEqual(garden.wallet(reopened.db),(1,1))
                self.assertEqual(garden.plants(reopened.db)[0]["growth"],3)
            finally:
                reopened.db.close()

if __name__=="__main__":
    unittest.main()
