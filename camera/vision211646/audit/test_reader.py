"""Use the pinned luxorparts tools on PYTHONPATH with KDC_PENGUIN_REPO set."""
import flsim,reader
flsim.ALLOWED={0x03,0x9f}
mem=bytes(range(256))*256
blob=reader.build()
assert len(blob)<0x1200
cpu=flsim.Sim(mem,blob)
for cmd in [0,1,2,3,4,255]:
    status,data,tx,steps=flsim.run_cmd(cpu,cmd,0x9000,480)
    if cmd==0:assert status==0 and tx==[0,159,255,255,255]
    if cmd==1:assert status==0 and tx[:4]==[3,0,144,0] and data==mem[:480]
    if cmd>1:assert status!=0 and not tx
assert not cpu.flash.ops and not cpu.flash.wel
print('ID and data read tests passed. Other opcodes refused, no flash modifications.')
