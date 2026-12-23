"""Check a successful vpcemu-rs --head-log and optional earlier paper PNG."""
from pathlib import Path
import sys
log=Path(sys.argv[1])
events=[line.split() for line in log.read_text().splitlines()]
power=[int(e[2]) for e in events if e[0]=='P']
pulses=[e for e in events if e[0]=='S']
assert power==[1,0] and not any(e[0]=='X' for e in events)
lines=int(sys.argv[3]) if len(sys.argv)>3 else 736
assert 1<=lines<=736 and len(pulses)==lines*64
on,off=[float(e[1]) for e in events if e[0]=='P']
assert 0 < off-on < 18
assert all(e[3:5]==['1','0'] for e in pulses)
assert not any(e[0]=='M' and e[2]=='0' and float(pulses[0][1]) < float(e[1]) < float(pulses[-1][1]) for e in events)
times=[float(e[1]) for e in pulses]
assert times[-1]-times[0]<lines*0.022
# Count actual motor phase changes after the last strobe. The last M 0
# releases the coils and does not advance the roller.
tail=[e for e in events if e[0]=='M' and times[-1]<float(e[1])<=off and e[2]!='0']
assert len(tail)==120*4, f'expected 480 final half-steps, got {len(tail)}'
assert off-times[-1]<3
gaps=[times[i]-times[i-1] for i in range(64,len(times),64)]
if gaps: assert max(gaps)<max(0.002,2*sorted(gaps)[len(gaps)//2])
if len(sys.argv)>2 and sys.argv[2]!='-':
    assert log.with_suffix('.png').read_bytes()==Path(sys.argv[2]).read_bytes()
print(f'{log.name}: one supply cycle, {len(pulses)} pulses, {off-on:.3f} s powered, {lines*22} ms print budget')
