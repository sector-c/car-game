#!/usr/bin/env python3
"""Read-only audit of a user-supplied decoded PS3 vehicle spool.

Reports aggregate collision geometry and material assignments; optional local
JSON contains full shape records and should not be distributed with our game.
All numeric fields in UPVH are big endian; outer CHNK directory is little endian.
Requires Python 3 standard library only.
"""
import argparse
import collections
import hashlib
import json
import math
import mmap
import struct
from pathlib import Path

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def chunks(data, start=0, end=None, trail=()):
    end = len(data) if end is None else end
    require(data[start:start+4] == b"CHNK", f"CHNK signature at {start:#x}")
    _, size, count, version = struct.unpack_from("<4s3I", data, start)
    require(start + size <= end and 16 * (count + 1) <= size, "chunk bounds")
    for i in range(count):
        tag, offset, _, length = struct.unpack_from("<4s3I", data, start+16*(i+1))
        require(offset + length <= size, "child bounds")
        address = start+offset
        path = trail+(tag.decode("ascii", "replace"),)
        yield path, address, length
        if data[address:address+4] == b"CHNK":
            yield from chunks(data, address, address+length, path)

def parse_upvh(data, address, length):
    block = data[address:address+length]
    u32 = lambda offset: struct.unpack_from(">I", block, offset)[0]
    _, parts, vehicle_id, collision_bytes = struct.unpack_from(">4I", block, 0xc)
    start = length-collision_bytes
    require(collision_bytes <= length and start >= 0x60+0x50*parts, "UPVH bounds")
    fmt, count, size, offset = struct.unpack_from(">4I", block, start)
    require(fmt==1 and offset==16 and start+offset+size==length, "shape section header")
    base = start+offset
    wrappers, q = {}, base
    max_error = 0.0
    for _ in range(count):
        wrapper_bytes, part_bytes, bounding_radius, n = struct.unpack_from(">IIfB", block, q)
        require(wrapper_bytes==part_bytes+16 and n>0 and q+wrapper_bytes<=length, "compound bounds")
        shapes, s = [], q+16
        for j in range(n):
            values = struct.unpack_from(">16fIBBH", block, s)
            m, stride, shape_type, material, flags = values[:16], *values[16:]
            require(stride==0x60 and s+stride<=q+wrapper_bytes and shape_type in (0,1,2), "shape stride/type")
            require(all(map(math.isfinite,m)) and abs(m[15]-1)<1e-3 and
                    max(abs(m[k]) for k in (3,7,11))<1e-3, "homogeneous transform")
            axes = [m[4*k:4*k+3] for k in range(3)]
            error = max(abs(sum(a*b for a,b in zip(axes[i],axes[j]))-(i==j))
                        for i in range(3) for j in range(3))
            require(error<1e-3, "orthonormal local basis")
            max_error=max(max_error,error)
            dims=struct.unpack_from(">4f", block, s+0x50)
            require(all(map(math.isfinite,dims)) and all(x>0 for x in dims[:3-shape_type]), "primitive extents")
            shapes.append(dict(index=j, bound=n>1 and j==0, type=shape_type,
                               material=material, flags=flags, center=m[12:15],
                               dims=dims, matrix=m))
            s+=stride
        require(s==q+wrapper_bytes, "compound length")
        wrappers[q-base]=shapes
        q+=wrapper_bytes
    require(q==length, "shape section length")
    refs=[]
    for i in range(parts):
        p=0x60+i*0x50
        category, code=struct.unpack_from(">HH", block,p+8)
        off=u32(p+0x20)
        link=struct.unpack_from(">h",block,p+0x1c)[0]
        if off==0xffffffff:
            continue
        off&=0xffffff # native resolver 0x62380c
        require(off in wrappers, f"vehicle {vehicle_id}, part {i}: unmapped offset")
        refs.append(dict(part=i, category=category, code=code, link=link, offset=off, shapes=wrappers[off]))
    return dict(id=vehicle_id, wrappers=len(wrappers), max_Basis_error=max_error,
                parts=parts, refs=refs, all_shapes=[s for w in wrappers.values() for s in w])

def audit(filename):
    with filename.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        vehicles=[]; names=collections.defaultdict(set)
        for path, address,length in chunks(data):
            if path[-1]=="UPVH":
                vehicles.append(parse_upvh(data,address,length))
            elif path[-1]=="VSCT":
                count=struct.unpack_from(">H",data,address+6)[0]
                require(8+28*count==length, "VSCT length")
                for i in range(count):
                    p=address+8+i*28
                    vid=struct.unpack_from(">H",data,p)[0]
                    name=data[p+6:p+22].split(b"\0")[0].decode("ascii")
                    names[vid].add(name)
        ids={v["id"] for v in vehicles}
        require(len(ids)==len(vehicles) and ids<=names.keys(), "vehicle ID reconciliation")
        for v in vehicles:
            v["model_keys"]=sorted(names[v["id"]])
        return vehicles, hashlib.sha256(data).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_spool", type=Path)
    parser.add_argument("--private-json", type=Path, help="Optional local-only detailed export")
    args=parser.parse_args()
    vehicles, digest=audit(args.decoded_spool)
    shapes=[s for v in vehicles for s in v["all_shapes"]]
    counts=collections.Counter((s["bound"],s["type"],s["material"]) for s in shapes)
    print("Decoded SHA-256:",digest)
    print("Vehicles:",len(vehicles), "wrappers:",sum(v["wrappers"] for v in vehicles),
          "part references:",sum(len(v["refs"]) for v in vehicles), "shapes:",len(shapes))
    print("Maximum basis orthonormality error:",max(v["max_Basis_error"] for v in vehicles))
    print("Bound, shape type, material ID, count:")
    for k,n in sorted(counts.items()):print(*k,n)
    print("Non-bound shapes not using Car:")
    for v in vehicles:
        for p in v["refs"]:
            for s in p["shapes"]:
                if not s["bound"] and s["material"]!=9:
                    print(v["id"],v["model_keys"],"part",p["part"],"category",p["category"],
                          "code",p["code"],"shape",s["index"],"type",s["type"],"material",s["material"])
    print("Primary compound shapes histogram (includes preliminary bound where present):",
          dict(sorted(collections.Counter(len(p["shapes"]) for v in vehicles for p in v["refs"] if p["category"]==4).items())))
    if args.private_json:
        args.private_json.write_text(json.dumps(vehicles,indent=2))
if __name__=="__main__":
    main()
