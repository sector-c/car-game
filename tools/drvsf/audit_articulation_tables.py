#!/usr/bin/env python3
"""Read-only structural audit of supplied decoded PS3 UPVH joint/body tables."""
import argparse, collections, math, mmap, struct
from pathlib import Path
from audit_collision_shapes import chunks, require
def audit(path):
    stats=collections.Counter(); axis_error=0.0
    with path.open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        for trail,o,length in chunks(data):
            if trail[-1]!="UPVH": continue
            stats["vehicles"]+=1
            n=struct.unpack_from(">I",data,o+0x10)[0]
            jn,bn=data[o+0x2a],data[o+0x2b]
            a=o+0x60+0x50*n;b=a+0x30*jn
            require(b+0xb0*bn<=o+length,"table bounds")
            stats["joint descriptors"]+=jn;stats["body transform records"]+=bn
            js=set();bs=set()
            for i in range(n):
                p=o+0x60+i*0x50;cat,code=struct.unpack_from(">HH",data,p+8)
                j,k=struct.unpack_from(">hh",data,p+0x1c)
                if j>=0:
                    require(j<jn,"joint index")
                    js.add(j);stats[f"joint refs category {cat}"]+=1
                    axis=struct.unpack_from(">4f",data,a+0x30*j+16)
                    require(all(map(math.isfinite,axis)),"axis finite")
                    axis_error=max(axis_error,abs(sum(x*x for x in axis[:3])-1))
                    if code in (0x75,0x78):stats["prismatic enum references"]+=1
                if k>=0:
                    require(k<bn,"body index")
                    bs.add(k)
            require(len(js)==jn and len(bs)==bn,"unreferenced descriptor")
            for k in range(bn):
                inertia_mass=struct.unpack_from(">4f",data,b+0xb0*k+0x40)
                require(all(math.isfinite(x) and x>0 for x in inertia_mass),"nonpositive mass/inertia tuple")
                alt=struct.unpack_from(">4f",data,b+0xb0*k+0x90)
                stats["alternate mass/inertia tuple is all zero" if not any(alt) else "alternate tuple nonzero"]+=1
    print(dict(stats));print("Maximum joint axis squared-length error",axis_error)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("decoded_spool",type=Path)
    audit(parser.parse_args().decoded_spool)
