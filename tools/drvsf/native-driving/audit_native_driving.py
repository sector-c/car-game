#!/usr/bin/env python3
"""Read-only aggregate audit of user-supplied decoded PS3 vehicle spool.
Uses resolved defaults for the specifically examined native solver parameters.
No raw vehicle profiles or original game files are written.
"""
import argparse
import hashlib
import mmap
from pathlib import Path
import statistics
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_collision_shapes import chunks

# Subset of verified PPU defaults, 0x5809C0–0x581E9C, config+0x2D50.
# Other config parameters are not assumed zero.
DEFAULTS={40:2383,42:13000,275:-.35,276:.38,355:.0035,356:.003,
          367:9000,368:1080,369:9000,379:1,380:1,381:2,382:.05,383:10,
          384:30,385:1.5,386:3,387:2.5,388:1,389:7,390:3,391:1,
          494:0,495:0,497:1,514:2,515:2,517:1,525:1,569:1,570:4}

def audit(path):
    records={}
    with path.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        digest=hashlib.sha256(data).hexdigest()
        for trail,a,length in chunks(data):
            if trail[-1]!="VO3D": continue
            vid,tag,version,count=struct.unpack_from(">4I",data,a)
            if tag!=0x564f3344 or 16+8*count>length or vid in records:
                raise ValueError(f"Invalid or duplicate VO3D record: {vid}")
            records[vid]={k&0xffff:v for k,v in struct.iter_unpack(">If",data[a+16:a+16+8*count])}
    print("Decoded spool SHA-256:",digest)
    print("VO3D records:",len(records))
    print("Param  overrides  min  median  max")
    for p,default in DEFAULTS.items():
        vals=[r.get(p,default) for r in records.values()]
        print(p,sum(p in r for r in records.values()),min(vals),statistics.median(vals),max(vals))
    print("Negative-blend path p497>1:",sum(r.get(497,1)>1 for r in records.values()))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("decoded_spool",type=Path)
    audit(ap.parse_args().decoded_spool)
