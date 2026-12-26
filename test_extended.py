import tempfile
import unittest
from pathlib import Path
from can_diagnostics import Frame, Monitor, CAN_FRAME, decode, parse_candump, read_candump, read_csv, unpack_socketcan

class Extended(unittest.TestCase):
    def test_candump_precision(self):
        f=parse_candump("(1700000000.123456) can0 180#2ee0fc1800fa")
        self.assertEqual(f.timestamp_ms,1700000000123)
        self.assertEqual(decode(f)["current_A"],-1)
    def test_reject_rtr_extended_fd(self):
        for s in ("(1.0) can0 180#R","(1.0) can0 00000180#00","(1.0) can0 180##100","(1.0) can0 800#00","(1.0) can0 180#0"):
            with self.subTest(s=s), self.assertRaises(ValueError):parse_candump(s)
    def test_socketcan_binary(self):
        self.assertEqual(unpack_socketcan(CAN_FRAME.pack(0x180,6,bytes.fromhex("2ee0fc1800fa0000")),42),
                         Frame(42,0x180,bytes.fromhex("2ee0fc1800fa")))
    def test_socketcan_errors(self):
        for canid,dlc in ((0x80000180,8),(0x40000180,0),(0x20000180,8),(0x180,9)):
            with self.subTest(canid=canid,dlc=dlc),self.assertRaises(ValueError):
                unpack_socketcan(CAN_FRAME.pack(canid,dlc,b"12345678"),0)
        with self.assertRaises(ValueError):unpack_socketcan(b"short",0)
    def test_poll_and_recovery(self):
        m=Monitor(500)
        data=bytes.fromhex("2ee003e800fa")
        m.ingest(Frame(0,0x180,data));m.poll(500)
        self.assertEqual(m.alerts,[])
        m.ingest(Frame(501,0x700,b""));m.poll(900)
        self.assertEqual(m.alerts,[(501,"BMS gap")])
        m.ingest(Frame(901,0x180,data));m.poll(1402)
        self.assertEqual(m.alerts,[(501,"BMS gap"),(1402,"BMS gap")])
        self.assertEqual(m.interval_stats()["0x180"]["interval_max_ms"],901)
    def test_bad_bms_not_recovery(self):
        m=Monitor(5);m.ingest(Frame(0,0x180,bytes.fromhex("2ee003e800fa")))
        m.ingest(Frame(6,0x180,b""));m.poll(100)
        self.assertEqual(m.alerts,[(6,"BMS gap"),(6,"BMS frame length")])
    def test_signed_boundaries(self):
        d=decode(Frame(0,0x180,bytes.fromhex("ffff80007fff")))
        self.assertEqual(d["voltage_V"],65.535)
        self.assertEqual(d["current_A"],-32.768)
        self.assertEqual(d["temp_C"],3276.7)
    def test_unknown_fault_bits(self):
        d=decode(Frame(0,0x181,bytes.fromhex("8005")))
        self.assertTrue(d["overvoltage"] and d["comms"])
        self.assertEqual(d["unknown_bits"],0x8000)
    def test_bad_csv_and_candump_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.csv";p.write_text("timestamp_ms,can_id,data_hex\n0,180,zz\n")
            with self.assertRaisesRegex(ValueError,"line 2"):list(read_csv(p))
            p.write_text("timestamp\n")
            with self.assertRaisesRegex(ValueError,"requires"):list(read_csv(p))
            p.write_text("(1.0) can0 180#00\nbad\n")
            with self.assertRaisesRegex(ValueError,"line 2"):list(read_candump(p))
    def test_negative_timestamp(self):
        with self.assertRaises(ValueError):Monitor().poll(-1)
