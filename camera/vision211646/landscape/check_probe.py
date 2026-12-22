"""Offline inspection of two backup passes before and after the settings test."""
import argparse
from pathlib import Path
from struct import unpack_from

BASE=0x1f8000
def read(pair):
    a,b=(p.read_bytes() for p in pair)
    if a!=b or len(a)!=0x200000:
        raise SystemExit("STOP. Expected identical 2 MiB backup passes.")
    h=2166136261
    for v in a[:0x7e600]:
        h=((h^v)*16777619)&0xffffffff
    if h!=0xd110cb1f:
        raise SystemExit("STOP. The stock application differs.")
    words=unpack_from('<128I',a,BASE)
    if not words[-1] or sum(words[:-1])&0xffffffff!=words[-1]:
        raise SystemExit("STOP. Unexpected factory checksum.")
    return a

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path,nargs=2)
    parser.add_argument("--after",type=Path,nargs=2)
    args=parser.parse_args()
    stock=read(args.before)
    if stock[BASE+512:BASE+4096]!=bytes([255])*3584:
        raise SystemExit("STOP. Settings tail already in use.")
    print("Matching backups, expected stock prefix, valid settings and blank tail.")
    if not args.after:return
    actual=read(args.after)
    expected=bytearray(stock)
    for bank,off in enumerate((0x1f8200,0x1f8900)):
        expected[off:off+7]=bytes((80,68,16+bank,0,255,165,90))
    if actual==stock:
        raise SystemExit("No markers retained. Both backups match the original.")
    if actual!=expected:
        first=next(i for i,v in enumerate(expected) if actual[i]!=v)
        raise SystemExit(f"STOP. Unexpected difference at 0x{first:06x}. Check stock saves before continuing.")
    print("Both markers retained. Factory settings and all other flash bytes match.")

if __name__=="__main__":main()
