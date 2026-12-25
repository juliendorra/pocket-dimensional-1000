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

    def test_load_guard(self):
        with patch.object(bridge,'execute',return_value='CHECKED'), patch.object(bridge,'authorize') as auth, \
             patch('bridge.Path.is_file',return_value=True), patch.object(bridge.sys,'argv',['app','load','Kit.zip','src']):
            self.media.clear()
            self.assertEqual(bridge.main(),'MANUAL')
            auth.assert_not_called()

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

    def test_manual_requires_separate_action(self):
        self.media.clear()
        with patch.object(bridge,'execute',return_value='CHECKED'), patch.object(bridge,'authorize',return_value='RAM_OK') as auth, \
             patch('bridge.Path.is_file',return_value=True), patch.object(bridge.sys,'argv',['app','manual','Kit.zip','src']):
            self.assertEqual(bridge.main(),'RAM_OK')
            self.assertEqual(auth.call_args.args[-1],'usb:34')
            self.assertEqual(bridge.prepare('usb:34'),'READY')
        self.run.assert_not_called()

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

    def test_verification(self):
        success='VERIFIED: First installer in RAM, build '+bridge.BUILD
        self.assertEqual(bridge.load_result(0,success),'RAM_OK')
        for code,log in [(1,success),(0,'starting the image'),(0,'VERIFIED')]:
            self.assertEqual(bridge.load_result(code,log),'UNCONFIRMED')
        self.assertEqual(bridge.load_result(1,'read-back mismatch'),'VERIFY_FAILED')
        self.assertEqual(bridge.load_result(1,'No launch attempted.'),'USB_FAILED')
        self.assertEqual(bridge.load_result(1,'the loader did not become usable'),'LOADER_FAILED')



class Transfer(unittest.TestCase):
    def test_failed_claim(self):
        for detail,status in (('[Errno 16] Resource busy','USB_BUSY'),
                              ('[Errno 13] Access denied (insufficient permissions)','USB_DENIED'),
                              ('[Errno 19] No such device','USB_FAILED')):
            log = f'PD_STEP DESCRIPTORS\nPD_STEP CLAIM\n{detail}\nnothing was changed on the camera'
            self.assertEqual(bridge.report_load(1,log),status+'|CLAIM · '+detail)

    def test_isolate_diagnostics(self):
        log = 'PD_STEP ENUM\nFile "/Users/private/secret.py"\nNo launch attempted.'
        self.assertEqual(bridge.report_load(1,log),'USB_FAILED|ENUM · USB_FAILED')
        log = 'PD_STEP ENUM\nMac cannot see a matching camera\nNo launch attempted.'
        self.assertTrue(bridge.report_load(1,log).startswith('USB_FAILED|ENUM'))
        log = 'PD_STEP ENUM\nlibusb • no matching USB IDs\nNo launch attempted.'
        self.assertTrue(bridge.report_load(1,log).startswith('USB_MISSING|ENUM'))

    def test_mode_changed_before_claim(self):
        for message,status in [('Multiple matching devices','MULTIPLE'),('Webcam mode','WEBCAM'),
                               ('Loader or running application','CHECK_SCREEN')]:
            self.assertEqual(bridge.load_result(1,message+'\nNo launch attempted.'),status)
        note='bad request for info: The device has no langid'
        self.assertIn(note,bridge.report_load(1,'PD_STEP DESCRIPTORS\n'+note+'\nnothing was changed on the camera'))

    def test_after_handoff_never_offer_second_attempt(self):
        for stage in ('PD_STEP HANDOFF','sending 0xDA','starting the image'):
            log=stage+'\n[Errno 16] Resource busy\nnothing was changed on the camera'
            self.assertTrue(bridge.report_load(1,log).startswith('UNCONFIRMED|'))

    def test_only_repeat_busy_claim_on_stock(self):
        from unittest.mock import Mock
        import types
        class Failure(Exception):
            def __init__(self,code):
                self.backend_error_code=code
        for codes,vid,pid,count in [([-6,-6,0],*bridge.STOCK,3),([-6]*5,*bridge.STOCK,4),
                                     ([-3],*bridge.STOCK,1),([-6],*bridge.OTHER,1)]:
            env={'IDS':{'stock':bridge.STOCK},'time':Mock(),'print':Mock()}
            exec(bridge.CLAIM_HELPER,env)
            dev=types.SimpleNamespace(idVendor=vid,idProduct=pid)
            util=Mock()
            util.claim_interface.side_effect=[Failure(c) if c else None for c in codes]
            try:
                env['claim_after_unmount'](dev,util,4,Failure)
            except Failure:
                self.assertNotEqual(codes[count-1],0)
            else:
                self.assertEqual(codes[count-1],0)
            self.assertEqual(util.claim_interface.call_count,count)
            self.assertEqual(env['time'].sleep.call_count,count-1)

    def test_terminal_requires_confirmation_and_reuses_camera_identity(self):
        from pathlib import Path
        with patch.object(bridge.sys,'platform','darwin'), patch.object(bridge.sys.stdin,'isatty',return_value=True), \
             patch.object(bridge.os,'geteuid',return_value=501), patch.object(bridge,'execute',return_value='CHECKED'), \
             patch.object(bridge,'snapshot',return_value=('READY','34:disk11')) as snapshot, \
             patch.object(bridge.subprocess,'call',return_value=0) as call, patch('builtins.print'), \
             patch('builtins.input',side_effect=['','RAM']):
            kit=Path('Kit.zip')
            self.assertEqual(bridge.terminal(kit),'CANCELLED')
            call.assert_not_called()
            snapshot.return_value=('MULTIPLE',None)
            self.assertEqual(bridge.terminal(kit),'MULTIPLE')
            call.assert_not_called()
            snapshot.return_value=('READY','34:disk11')
            bridge.terminal(kit)
            call.assert_called_once()
            self.assertEqual(call.call_args.args[0][-3:],['terminal-authorized','Kit.zip','34:disk11'])


if __name__ == '__main__':
    unittest.main()
