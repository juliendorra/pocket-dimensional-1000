import contextlib
import io
import plistlib
import unittest
from unittest.mock import patch
import observe as o


def sample(*devices):
    return plistlib.dumps(list(devices))


class Passive(unittest.TestCase):
    def test_known(self):
        for vid,pid,name,kind in [
            (0x219,0x3280,'','stock storage'),(0x1908,0x3282,'','possible webcam ID'),
            (0x1908,0x3319,'BLDR v1.00','BLDR descriptor only'),
            (0x1908,0x3319,'JT5295 SDK Debug','SDK debug'),
            (0x1908,0x3319,'','unknown loader or SDK')]:
            data={'idVendor':vid,'idProduct':pid,'USB Product Name':name,'USB Serial Number':'PRIVATE'}
            raw=sample({'IORegistryEntryChildren':[data]})
            self.assertEqual(list(o.delta(o.Counter(),o.snapshot(raw))),[f'added {vid:04x}:{pid:04x} '+kind])

    def test_other_webcam(self):
        child={'bInterfaceClass':14}
        raw=sample({'idVendor':b'\x34\x12','idProduct':'0xabcd','IORegistryEntryChildren':[child]})
        self.assertEqual(list(o.delta(o.snapshot(raw,True),o.Counter())),['removed 1234:abcd USB Video class'])

    def test_identical_devices(self):
        node={'idVendor':123,'idProduct':321}
        self.assertEqual(len(list(o.delta(o.snapshot(sample(node)),o.snapshot(sample(node,node))))),1)

    def test_cli(self):
        node={'idVendor':78,'idProduct':92,'USB Product Name':'PRIVATE'}
        raw=sample(node)
        base=sample({'idVendor':11,'idProduct':12})
        out=io.StringIO()
        with patch.object(o.sys,'platform','darwin'),patch.object(o.time,'monotonic',side_effect=range(100)),patch.object(o.time,'sleep'),patch.object(o.subprocess,'check_output',side_effect=[base,base]+[raw]*100) as read,contextlib.redirect_stdout(out):
            self.assertEqual(o.main(),0)
        self.assertTrue(all(c.args[0] in [o.USB,o.SERVICE] for c in read.call_args_list))
        self.assertNotIn('PRIVATE',out.getvalue())
        self.assertIn('USB  added 004e:005c',out.getvalue())
        self.assertIn('Service  added 004e:005c',out.getvalue())
        self.assertIn('samples, 0 errors',out.getvalue())

    def test_no_access(self):
        with patch.object(o.sys,'platform','darwin'),patch.object(o.subprocess,'check_output',side_effect=OSError),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(o.main(),2)


if __name__=='__main__':
    unittest.main()
