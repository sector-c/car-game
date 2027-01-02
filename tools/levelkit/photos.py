"""Free photo textures: fetches them, prepares them, and hands them to the painters.

    python3 photos.py            # only to add or change one; the prepared pictures are kept in photos/

Every picture comes from ambientCG (https://ambientcg.com) or Poly Haven (https://polyhaven.com). Both give their
textures to the public domain under CC0 1.0: they may be used, changed and passed on, also in a product that is sold.
"""
import io
import os
import sys
import urllib.parse
import urllib.request
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photos")

# Building fronts: asset, size, bays of 3.2 m across and storeys up in one picture, how far to roll it so a storey starts at the top
FACADES = {
    "glass": ("Facade001", 1, 8, 5, 0), "ribbon": ("Facade006", 1, 7, 8, 0), "punched": ("Facade018A", 1, 6, 6, .5), "stone": ("Facade019A", 1, 6, 6, .5),
    "brick": ("Facade020A", 1, 6, 6, .5), "fins": ("Facade021A", 2, 16, 12, 0), "piers": ("Facade022A", 2, 12, 12, 0), "office": ("Facade023A", 2, 16, 8, 0),
    "slab": ("Facade024A", 2, 8, 12, 0), "flats": ("Facade025A", 2, 12, 12, 0),
}
CG = dict(asphalt="Asphalt015", concrete="Concrete034", stained="Concrete031", tiles="Tiles107", rock="Rock051", grass="Grass004", moss="Ground037", earth="Ground103",
          gravel="Gravel022", snow="Snow014", bark="Bark012", blocks="PavingStones131")
HAVEN = dict(paving="concrete_pavement_02", yard="asphalt_02", litter="forest_leaves_03",
             boards="weathered_brown_planks", shakes="grey_roof_01", plaster="white_plaster_02", cliff="marble_cliff_02", rock_face="rock_face_03", sand="gravelly_sand")
# Walls for the fronts that fronts.py puts together, kept small because a front shows them at 53 pixels per metre
WALLS = dict(tile_small="rounded_square_tiled_wall", tile_tall="rectangular_facade_tiles", tile_band="rectangular_facade_tiles_02", tile_stripe="square_tiled_wall",
             siding="exterior_wall_cladding_03", brick_tile="exterior_wall_cladding_02", brick_grey="brick_wall_13", profile="box_profile_metal_sheet",
             stone_tile="stone_tile_wall", granite="granite_tile_03", brick_red="red_brick_03", brick_old="brick_wall_006")
RELIEF = ("rock", "blocks")                                # these keep their surface relief
LEAVES = dict(broad="LeafSet024", oak="LeafSet016", maple="LeafSet027", sprig="LeafSet019")
SKIES = dict(fair="kloofendal_48d_partly_cloudy_puresky", dull="kloofendal_overcast_puresky")


def load(name, mode="RGB"):
    path = os.path.join(HERE, name)
    for end in (".jpg", ".png"):
        if os.path.exists(path + end):
            return Image.open(path + end).convert(mode)
    raise FileNotFoundError(f"{path}: run photos.py to fetch it")


def toned(name, tone, n=None, contrast=1.0, colour=.5):
    """A photo brought to the average colour the palette asks for. colour is how much of its own tint it keeps."""
    im = load(name)
    if n and im.size != (n, n):
        im = im.resize((n, n), Image.LANCZOS)
    a = np.asarray(im, float)
    grey = a.mean(2, keepdims=True)
    a = a*colour + grey*(1 - colour)
    mean = a.mean((0, 1))
    return np.clip((1 + (a/mean - 1)*contrast), 0, None)*np.array(tone, float)


# ---------------------------------------------------------------- fetching
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "levelkit"}), timeout=120) as r:
        return r.read()


def ambient(asset, size=1):
    """The maps of one ambientCG material by name: Color, NormalGL, Opacity and so on."""
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={asset}_{size}K-JPG.zip")))
    return {n.rsplit("_", 1)[1][:-4]: Image.open(io.BytesIO(z.read(n))) for n in z.namelist() if n.endswith(".jpg")}


def put(im, name, quality=84, side=1024):
    if max(im.size) > side:
        im = im.resize((side*im.width//max(im.size), side*im.height//max(im.size)), Image.LANCZOS)
    im.save(os.path.join(HERE, name + ".jpg"), quality=quality, optimize=True)


def rgbe(data):
    """Reads a Radiance HDR picture."""
    at = data.index(b"\n\n") + 2
    end = data.index(b"\n", at)
    _, h, _, w = data[at:end].split()
    h, w, at = int(h), int(w), end + 1
    raw = np.frombuffer(data, "u1")
    out = np.zeros((h, 4, w), "u1")
    for y in range(h):
        at += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(raw[at])
                if n > 128:
                    out[y, c, x:x + n - 128] = raw[at + 1]
                    x, at = x + n - 128, at + 2
                else:
                    out[y, c, x:x + n] = raw[at + 1:at + 1 + n]
                    x, at = x + n, at + 1 + n
    out = out.transpose(0, 2, 1).astype(float)
    return out[..., :3]*np.exp2(out[..., 3:] - 136)


def sky(name, asset):
    """The upper half of a sky, with its sun turned to the middle and the glare taken down to what a screen can show."""
    a = rgbe(get(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/{asset}_4k.hdr"))
    a = a[:a.shape[0]//2]
    lum = a.mean(2)
    a = np.roll(a, a.shape[1]//2 - int(np.median(np.argsort(lum.max(0))[-9:])), 1)
    a = a/np.percentile(lum, 60)*.34
    a = a*(1 + a/9)/(1 + a)                                 # bright parts bend toward white
    put(Image.fromarray((255*np.clip(a, 0, 1)**(1/2.2)).astype("u1")), "sky_" + name, 88, 4096)


def main():
    from snaps import SNAPS
    os.makedirs(HERE, exist_ok=True)
    only = sys.argv[1:]
    for name, (asset, size, *_, roll) in FACADES.items():
        if only and name not in only:
            continue
        m = ambient(asset, size)
        turn = lambda im: Image.fromarray(np.roll(np.asarray(im), int(roll*im.height/FACADES[name][3]), 0))
        put(turn(m["Color"].convert("RGB")), "facade_" + name, 82, 1024*size)
        put(turn(m["NormalGL"].convert("RGB")), f"facade_{name}_relief", 82)
        put(turn(m["Roughness"].convert("L")), f"facade_{name}_rough", 80)
        print(name, {k: round(float(np.asarray(v.convert("L")).mean())) for k, v in m.items()})
    for name, asset in CG.items():
        if not only or name in only:
            m = ambient(asset)
            put(m["Color"].convert("RGB"), name)
            if name in RELIEF:
                put(m["NormalGL"].convert("RGB"), name + "_relief")
    for name, asset in HAVEN.items():
        if not only or name in only:
            put(Image.open(io.BytesIO(get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_diff_1k.jpg"))).convert("RGB"), name)
    for name, asset in WALLS.items():
        if not only or name in only:
            put(Image.open(io.BytesIO(get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_diff_1k.jpg"))).convert("RGB"), "wall_" + name, 84, 512)
    for name, asset in LEAVES.items():
        if not only or name in only:
            m = ambient(asset)
            im = m["Color"].convert("RGB")
            im.putalpha(m["Opacity"].convert("L"))
            im.resize((512, 512), Image.LANCZOS).save(os.path.join(HERE, f"leaf_{name}.png"), optimize=True)
    for name, asset in SKIES.items():
        if not only or name in only:
            sky(name, asset)
    with open(os.path.join(HERE, "SOURCES.md"), "w") as f:
        f.write("# Where these pictures come from\n\nAll of them are CC0 1.0, public domain. `photos.py` fetched and prepared them, except where the line says otherwise.\n\n| Picture | Source |\n|---|---|\n")
        for name, asset in [("facade_" + k, v[0]) for k, v in FACADES.items()] + list(CG.items()) + [("leaf_" + k, v) for k, v in LEAVES.items()]:
            f.write(f"| {name} | [ambientCG {asset}](https://ambientcg.com/a/{asset}) |\n")
        for name, q in SNAPS.items():
            f.write(f"| facade_{name} | part of [{q['title'][5:]}](https://commons.wikimedia.org/wiki/{urllib.parse.quote(q['title'].replace(' ', '_'), ':')}) on Wikimedia Commons, straightened by `snaps.py` |\n")
        for name, asset in list(HAVEN.items()) + [("wall_" + k, v) for k, v in WALLS.items()] + [("sky_" + k, v) for k, v in SKIES.items()]:
            f.write(f"| {name} | [Poly Haven {asset}](https://polyhaven.com/a/{asset}) |\n")


if __name__ == "__main__":
    main()
