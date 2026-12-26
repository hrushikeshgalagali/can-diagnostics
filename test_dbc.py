import importlib.util
import unittest
import struct
from can_diagnostics import Frame,decode

@unittest.skipUnless(importlib.util.find_spec("cantools"), "optional cantools dependency absent")
class DbcParity(unittest.TestCase):
    def test_numeric_and_fault_parity(self):
        import cantools
        db=cantools.database.load_file("illustrative_bms.dbc")
        for mv,ma,temp in ((12000,-1000,250),(8000,32767,-32768),(65535,-32768,32767)):
            raw=struct.pack(">Hhh",mv,ma,temp)
            a=decode(Frame(0,0x180,raw)); b=db.decode_message(0x180,raw)
            for k,v in (("Voltage","voltage_V"),("Current","current_A"),("Temperature","temp_C")):
                self.assertAlmostEqual(a[v],b[k])
        for bits in range(8):
            raw=bits.to_bytes(2,"big")
            a=decode(Frame(0,0x181,raw));b=db.decode_message(0x181,raw)
            for k,v in (("Overvoltage","overvoltage"),("Overtemperature","overtemperature"),("Comms","comms")):
                self.assertEqual(a[v],bool(b[k]))
