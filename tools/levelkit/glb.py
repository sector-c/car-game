"""Small GLB writer: triangle meshes with vertex colour, one or two UV sets, embedded textures and extras."""
import io
import json
import struct

import numpy as np


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.doc = {"asset": {"version": "2.0", "generator": "levelkit"}, "scene": 0, "scenes": [{"nodes": []}],
                    "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
        self._images, self._keep = {}, []

    def _view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.doc["bufferViews"].append(v)
        return len(self.doc["bufferViews"]) - 1

    def _accessor(self, a, kind, ctype, target, bounds=False, normalized=False):
        d = {"bufferView": self._view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": kind}
        if kind == "SCALAR":
            d["count"] = a.size
        if normalized:
            d["normalized"] = True
        if bounds:
            d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        self.doc["accessors"].append(d)
        return len(self.doc["accessors"]) - 1

    def texture(self, image, key=None, quality=90):
        """PIL image to a texture index. Opaque images are stored as JPEG, the rest as PNG."""
        key = key or id(image)
        self._keep.append(image)          # an id is only unique while the image is alive
        if key not in self._images:
            b = io.BytesIO()
            opaque = image.mode == "RGB"
            image.save(b, "JPEG", quality=quality) if opaque else image.save(b, "PNG", compress_level=6)
            view = self._view(b.getvalue())
            self.doc.setdefault("images", []).append({"bufferView": view, "mimeType": "image/jpeg" if opaque else "image/png"})
            self.doc.setdefault("samplers", [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}])
            self.doc.setdefault("textures", []).append({"source": len(self.doc["images"]) - 1, "sampler": 0})
            self._images[key] = len(self.doc["textures"]) - 1
        return self._images[key]

    def material(self, name, image=None, key=None, color=(1, 1, 1, 1), alpha="OPAQUE", cutoff=.5, rough=.95, double=False,
                 normal=None, emissive=None, glow=None, slick=None):
        m = {"name": name, "doubleSided": double, "alphaMode": alpha,
             "pbrMetallicRoughness": {"baseColorFactor": list(color), "metallicFactor": 0, "roughnessFactor": rough}}
        if alpha == "MASK":
            m["alphaCutoff"] = cutoff
        if image is not None:
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": self.texture(image, key)}
        if slick is not None:                      # roughness in green, metal in blue
            m["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": self.texture(slick)}
        if normal is not None:
            m["normalTexture"] = {"index": self.texture(normal), "scale": 1}
        if glow is not None:                       # a picture of the light the surface gives off
            m["emissiveTexture"] = {"index": self.texture(glow)}
        if emissive or glow is not None:
            m["emissiveFactor"] = list(emissive or (1, 1, 1))
        self.doc["materials"].append(m)
        return len(self.doc["materials"]) - 1

    def mesh(self, name, prims, extras=None, node=True):
        """prims: dicts with pos, tri, material and optionally nrm, uv, uv2, col (0..1 linear, RGB or RGBA)."""
        out = []
        for p in prims:
            n = len(p["pos"])
            at = {"POSITION": self._accessor(np.asarray(p["pos"], "<f4"), "VEC3", 5126, 34962, True)}
            if p.get("nrm") is not None:
                at["NORMAL"] = self._accessor(np.asarray(p["nrm"], "<f4"), "VEC3", 5126, 34962)
            for k, s in (("uv", "TEXCOORD_0"), ("uv2", "TEXCOORD_1")):
                if p.get(k) is not None:
                    at[s] = self._accessor(np.asarray(p[k], "<f4"), "VEC2", 5126, 34962)
            if p.get("col") is not None:
                c = np.clip(np.asarray(p["col"], float), 0, 1)
                if c.shape[1] == 3:
                    c = np.hstack([c, np.ones((n, 1))])
                at["COLOR_0"] = self._accessor((c*255 + .5).astype("u1"), "VEC4", 5121, 34962, normalized=True)
            t = np.asarray(p["tri"]).ravel()
            big = n > 65535
            idx = self._accessor(t.astype("<u4" if big else "<u2"), "SCALAR", 5125 if big else 5123, 34963)
            out.append({"attributes": at, "indices": idx, "material": p["material"]})
        self.doc["meshes"].append({"name": name, "primitives": out})
        return self.node(name, mesh=len(self.doc["meshes"]) - 1, extras=extras) if node else len(self.doc["meshes"]) - 1

    def node(self, name, mesh=None, extras=None, translation=None):
        d = {"name": name}
        if mesh is not None:
            d["mesh"] = mesh
        if extras:
            d["extras"] = extras
        if translation is not None:
            d["translation"] = [float(x) for x in translation]
        self.doc["nodes"].append(d)
        self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"]) - 1)
        return d

    def save(self, path):
        self.doc["buffers"] = [{"byteLength": len(self.bin)}]
        for k in ("meshes", "materials", "accessors", "bufferViews"):
            if not self.doc[k]:
                del self.doc[k]
        j = json.dumps(self.doc, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        b = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(b)))
            f.write(struct.pack("<I4s", len(j), b"JSON") + j)
            f.write(struct.pack("<I4s", len(b), b"BIN\0") + b)
