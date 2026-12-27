import datetime, unittest
import kgs
class PipelineTest(unittest.TestCase):
    def test_topics(self):
        for slot in kgs.SLOTS:
            topic=kgs.get_topic(datetime.date(2026,12,28),slot)
            self.assertTrue(topic["facts"]); self.assertNotIn("github.com",topic["link"])
            text=kgs.caption(topic,slot)
            self.assertIn("#KaisthaGroups",text); self.assertIn(kgs.WEBSITE,text)
    def test_ledger(self):
        self.assertEqual(kgs.ledger()["version"],1)
    def test_logo(self):
        self.assertTrue(kgs.LOGO.exists())
if __name__=="__main__":unittest.main()
