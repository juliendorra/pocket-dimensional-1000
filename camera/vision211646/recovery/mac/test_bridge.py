"""Simulated macOS devices only. These tests never operate a real disk or USB."""
import plistlib
import subprocess
import unittest
from unittest.mock import patch
import bridge


class Camera(unittest.TestCase):
    def setUp(self):
        self.camera = dict(idVendor=0x219, idProduct=0x3280, IORegistryEntryID=34)
        self.usb = [self.camera]
        self.media = [{'BSD Name':'disk11'}, {'BSD Name':'disk11s1'}, {'BSD Name':'disk11s2'}]
        self.service = [{**self.camera, 'IORegistryEntryChildren':self.media},
                        {'IORegistryEntryID':47,'IORegistryEntryChildren':[{'BSD Name':'disk1'}]}]
        self.info = dict(DeviceIdentifier='disk11', BusProtocol='USB', Whole=True, Internal=False)
        self.mounts = b'/dev/disk1s2 on / (apfs)\n/dev/disk110 on /Volumes/Z (msdos)\n'
        self.identity = '34:disk11'
        self.read = self.enterContext(patch('bridge.subprocess.check_output', side_effect=self.query))
        self.run = self.enterContext(patch('bridge.subprocess.run'))

    def query(self, args, **kwargs):
        if args[0]=='/usr/sbin/ioreg':
            return plistlib.dumps(self.usb if 'IOUSB' in args else self.service)
        if args==['/sbin/mount']:
            return self.mounts
        self.assertEqual(args, ['/usr/sbin/diskutil', 'info', '-plist', '/dev/disk11'])
        return plistlib.dumps(self.info)

    def test_check_does_not_unmount(self):
        self.mounts+=b'/dev/disk11s1 on /Volumes/A B (msdos)\n'
        self.assertEqual(bridge.snapshot(),('MOUNTED',self.identity))
        self.run.assert_not_called()

    def test_exact_unmount(self):
        saved=self.mounts
        self.mounts+=b'/dev/disk11s2 on /Volumes/X (msdos)\n'
        self.run.side_effect=lambda *a, **kw: setattr(self,'mounts',saved)
        self.assertEqual(bridge.prepare(self.identity),'READY')
        self.run.assert_called_once_with(['/usr/sbin/diskutil','unmountDisk','/dev/disk11'],
                                         check=True,capture_output=True,timeout=30)

    def test_unrelated_usb_drive_stays_mounted(self):
        # Both drives share a hub. Even the camera disk number is a prefix
        # of the other disk number. Only the exact camera may be unmounted.
        other = dict(idVendor=0x4567, idProduct=0x2345, IORegistryEntryID=35,
                     IORegistryEntryChildren=[{'BSD Name':'disk110s1'}])
        self.usb = [{'IORegistryEntryChildren':[other,self.camera]}]
        self.service = [{'IORegistryEntryChildren':[other,self.service[0]]}]
        untouched = b'/dev/disk110s1 on /Volumes/Console (msdos)\n'
        self.mounts = untouched + b'/dev/disk11s1 on /Volumes/CAM (msdos)\n'
        def unmount(args, **kwargs):
            self.assertEqual(args, ['/usr/sbin/diskutil','unmountDisk','/dev/disk11'])
            self.mounts = untouched
        self.run.side_effect = unmount
        self.assertEqual(bridge.prepare(self.identity),'READY')
        self.assertEqual(self.mounts,untouched)
        self.assertEqual(bridge.prepare(self.identity),'READY')
        self.run.assert_called_once()

    def test_already_unmounted(self):
        self.assertEqual(bridge.prepare(self.identity),'READY')
        self.run.assert_not_called()

    def test_still_mounted_or_busy(self):
        self.mounts+=b'/dev/disk11 on /Volumes/CARD (msdos)\n'
        for exc in (None,subprocess.CalledProcessError(1,'mock'),subprocess.TimeoutExpired('mock',30)):
            self.run.side_effect=exc
            self.assertEqual(bridge.prepare(self.identity),'BUSY')

    def test_changed_during_prompt(self):
        self.assertEqual(bridge.prepare('33:disk11'),'CHANGED')
        self.run.assert_not_called()

    def test_changed_after_unmount(self):
        self.mounts+=b'/dev/disk11 on /Volumes/CARD (msdos)\n'
        self.run.side_effect=lambda *a,**kw: self.usb.clear()
        self.assertEqual(bridge.prepare(self.identity),'CHANGED')

    def test_bad_mapping(self):
        self.mounts+=b'/dev/disk11s1 on /Volumes/CAM (msdos)\n'
        for attr,value in [('Internal',True),('Whole',False),('BusProtocol','PCI'),('VirtualOrPhysical','Virtual')]:
            with patch.dict(self.info,{attr:value}):
                self.assertEqual(bridge.snapshot(),('MANUAL_MOUNTED',None))
        self.media.append({'BSD Name':'disk9'})
        self.assertEqual(bridge.snapshot(),('AMBIGUOUS',None))
        self.media.clear()
        self.assertEqual(bridge.snapshot(),('MANUAL','usb:34'))
        self.run.assert_not_called()

    def test_modes(self):
        for devices,status in [([], 'ABSENT'),([self.camera]*2,'MULTIPLE'),
                               ([dict(idVendor=0x1908,idProduct=0x3319)],'CHECK_SCREEN'),
                               ([dict(idVendor=0x1908,idProduct=0x3282)],'WEBCAM')]:
            self.usb=devices
            self.assertEqual(bridge.snapshot(),(status,None))
        self.run.assert_not_called()

    def test_unmounted_does_not_depend_on_diskutil_metadata(self):
        self.info.clear()
        self.assertEqual(bridge.prepare(self.identity),'READY')
        self.assertFalse(any(c.args[0][0].endswith('diskutil') for c in self.read.call_args_list))
        self.run.assert_not_called()

    def test_usb_plane_error_uses_host_devices(self):
        def query(args, **kw):
            if 'IOUSB' in args:
                raise plistlib.InvalidFileException()
            return self.query(args, **kw)
        self.read.side_effect=query
        self.assertEqual(bridge.snapshot(),('READY',self.identity))
        self.run.assert_not_called()

    def test_iokit_only(self):
        native = self.service[:1]
        self.service=[]
        self.usb=[dict(idVendor=0x219,idProduct=0x3280)]
        self.mounts+=b'/dev/disk11s1 on /Volumes/CAM (msdos)\n'
        with patch.object(bridge.sys,'platform','darwin'), patch.object(bridge,'kernel_media',return_value=native):
            self.assertEqual(bridge.snapshot(),('MOUNTED', self.identity))
            native.append(native[0])
            self.assertEqual(bridge.snapshot(),('MULTIPLE',None))
        self.run.assert_not_called()

    def test_missing_entry_id_matches_same_location_only(self):
        self.camera.pop('IORegistryEntryID')
        self.camera['locationID']=100
        self.service[0]['locationID']=101
        self.assertEqual(bridge.snapshot(),('MANUAL','usb:100'))
        self.service[0]['locationID']=100
        self.assertEqual(bridge.snapshot(),('READY','100:disk11'))

    def test_manual_cannot_unmount_or_ignore_visible_mount(self):
        self.assertEqual(bridge.prepare('usb:34'),'READY')
        self.mounts+=b'/dev/disk11s1 on /Volumes/CAM (msdos)\n'
        self.assertEqual(bridge.prepare('usb:34'),'BUSY')
        self.usb.clear()
        self.assertEqual(bridge.prepare('usb:34'),'CHANGED')
        self.run.assert_not_called()

    def test_usb_swap_during_manual_confirm(self):
        self.media.clear()
        self.camera['IORegistryEntryID']=99
        self.assertEqual(bridge.prepare('usb:34'),'CHANGED')
        self.run.assert_not_called()

    @patch('bridge.subprocess.call')
    def test_auth_cancel_does_not_unmount(self, call):
        self.mounts+=b'/dev/disk11 on /Volumes/CARD (msdos)\n'
        call.return_value = 1
        self.assertNotEqual(bridge.preflight(), 0)
        call.assert_called_once_with(['/usr/bin/sudo', '-v'])
        self.run.assert_not_called()

    @patch('bridge.subprocess.call')
    def test_disconnect_during_auth(self, call):
        def change(*args):
            self.camera['IORegistryEntryID']=793
            return 0
        call.side_effect=change
        self.assertNotEqual(bridge.preflight(), 0)
        self.run.assert_not_called()

    @patch('bridge.subprocess.call',return_value=0)
    def test_manual_cancellation(self, call):
        self.media.clear()
        with patch('builtins.input',return_value=''):
            self.assertNotEqual(bridge.preflight(), 0)
        call.assert_not_called()
        with patch('builtins.input',return_value='o'):
            self.assertEqual(bridge.preflight(), 0)
        call.assert_called_once()
        self.run.assert_not_called()

    @patch('bridge.subprocess.call',return_value=0)
    def test_no_password_for_wrong_device(self, call):
        for devices in ([], [self.camera]*2, [dict(idVendor=0x1908,idProduct=0x3319)]):
            self.usb=devices
            self.assertNotEqual(bridge.preflight(), 0)
        call.assert_not_called()
        self.run.assert_not_called()

    @patch('bridge.subprocess.call',return_value=0)
    def test_ready(self, call):
        self.assertEqual(bridge.preflight(),0)
        call.assert_called_once_with(['/usr/bin/sudo','-v'])
        self.run.assert_not_called()
