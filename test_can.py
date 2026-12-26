import unittest
from can_diagnostics import *
class Tests(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(decode(Frame(0,0x180,bytes.fromhex("2ee0fc1800fa")))["current_A"],-1)
    def test_alerts(self):
        counts, alerts=monitor(read_csv("example.csv"))
        self.assertEqual(counts[0x180],3);self.assertEqual(len(alerts),3)
    def test_bad(self):
        with self.assertRaises(ValueError): decode(Frame(0,0x180,b""))
    def test_timestamp(self):
        with self.assertRaises(ValueError): monitor([Frame(5,1,b""),Frame(4,1,b"")])
if __name__=="__main__": unittest.main()
