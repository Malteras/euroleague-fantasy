"""Tests for tools/log_league.py. Run: python3 -m unittest tools/test_log_league.py (or from tools/: python3 -m unittest test_log_league)"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import log_league as ll


class LogLeagueTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.path = os.path.join(self.dir.name, 'league.json')
    def tearDown(self): self.dir.cleanup()

    def test_records_a_round_and_keeps_the_rounds_in_order(self):
        self.assertEqual(ll.main(['17', '--rank', '9', '--points', '1234'], self.path), 0)
        self.assertEqual(ll.main(['16', '--rank', '10', '--of', '10', '--points', '1100', '--leader', '1400'], self.path), 0)
        d = json.load(open(self.path))
        self.assertEqual(list(d['rounds']), ['16', '17'])
        self.assertEqual(d['rounds']['17'], {'rank': 9, 'of': 10, 'points': 1234.0})

    def test_a_recorded_round_is_kept_unless_replaced(self):
        ll.main(['17', '--rank', '9'], self.path)
        self.assertEqual(ll.main(['17', '--rank', '5'], self.path), 1)
        self.assertEqual(json.load(open(self.path))['rounds']['17']['rank'], 9)
        self.assertEqual(ll.main(['17', '--rank', '5', '--replace'], self.path), 0)
        self.assertEqual(json.load(open(self.path))['rounds']['17']['rank'], 5)

    def test_rank_must_fit_the_league(self):
        self.assertEqual(ll.main(['17', '--rank', '11', '--of', '10'], self.path), 1)
        self.assertEqual(ll.main(['17', '--of', '10'], self.path), 1)
        self.assertFalse(os.path.exists(self.path))

    def test_show_on_an_empty_log(self):
        self.assertEqual(ll.show(ll.load(self.path)), 'no league data yet')


if __name__ == '__main__':
    unittest.main()
