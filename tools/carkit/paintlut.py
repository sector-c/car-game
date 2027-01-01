"""Paint finishes that change with the angle of light and view: the tables a car's paint reads in the game.

A car names its finish in SPEC["paint"]: "standard", "solid", "metallic", "pearl" or "matte", or a dict such as
{"type": "pearl", "face": (1, .94, .86), "edge": (.70, .80, 1)} that starts from a preset and changes some of its numbers.
"standard" is the satin clear coat the kit has always exported and needs no table.

The table is one RGBA image, WIDTH texels wide:

- Rows 0 to 4*SIZE-1 are the reflection, four layers of SIZE rows each. Across a layer, u is sin(angle between N and H)
  from 0 to 1. Down it, v is H.L from 0 to 1. H is the half vector between the light and the view. The value is how much
  light the paint under the clear coat sends back, per unit of N.L, and may be above 1, so it is stored as RGB*A with
  A = 1/max(1, brightest channel). Divide RGB by A to read it.
- Rows 4*SIZE to 4*SIZE+3 are the scattering, one row per layer. Across a row, u is N.V from 0 to 1. The value multiplies
  the livery color, so a metallic paint darkens towards the edges of the car and a pearl changes hue.
- Row 4*SIZE+4 holds numbers per layer. Texel k: R coat weight, G coat roughness, B how much of the reflection takes the
  livery's own color (1 for metal flakes, 0 for a white sheen), A metallic for the mirrored surroundings. Texel 4+k:
  R roughness without a coat.

A texel's centre is the exact value: texel i of N stands for i/(N-1).

The layer for each pixel of the livery comes from the finish map that paint.py draws next to the colors, stored in the
livery's alpha as 255 - 64*layer. Layer 0 is the car's paint, 1 sticker vinyl, 2 rubber and black plastic, 3 bare metal.
In a shader: layer = 4*(1 - alpha), and the layer's centre in a four-layer stack is layer*0.25 + 0.125.

Every number here is our own, chosen by eye from how such paints behave. No table comes from another game.

    python3 paintlut.py OUTDIR              # the four presets as PNG and as Godot .tres, plus a swatch sheet
"""
import math
import os
import sys

import numpy as np
from PIL import Image

SIZE, WIDTH = 64, 64
LAYERS = ("paint", "vinyl", "rubber", "metal")
TYPES = ("standard", "solid", "metallic", "pearl", "matte")

# Layer 0 of each paint type. coat: clear coat weight. coat_rough: its roughness. flake: strength of the lobe under the coat.
# spread: that lobe's roughness. f0: its reflectance head-on. tint: how much of it takes the livery color.
# flop: how much darker the paint gets towards grazing views. face, edge: color multipliers head-on and at grazing.
# metal: metallic for mirrored surroundings. rough: roughness when there is no coat.
PRESETS = {
    "solid": dict(coat=1.0, coat_rough=.05, flake=0.0, spread=.5, f0=.04, tint=1.0, flop=.12, face=(1, 1, 1), edge=(1, 1, 1), metal=0.0, rough=.35),
    "metallic": dict(coat=1.0, coat_rough=.04, flake=1.2, spread=.36, f0=.5, tint=1.0, flop=.55, face=(1.1, 1.1, 1.1), edge=(1, 1, 1), metal=.35, rough=.3),
    "pearl": dict(coat=1.0, coat_rough=.05, flake=1.0, spread=.42, f0=.3, tint=.85, flop=.2, face=(1.0, .95, .85), edge=(.72, .82, 1.0), metal=.15, rough=.3),
    "matte": dict(coat=0.0, coat_rough=.5, flake=.18, spread=.75, f0=.04, tint=0.0, flop=-.12, face=(.95, .95, .95), edge=(1, 1, 1), metal=0.0, rough=.9),
}
# Layers 1 to 3 are the same on every car.
FIXED = {
    "vinyl": dict(coat=.3, coat_rough=.15, flake=.15, spread=.5, f0=.04, tint=0.0, flop=.05, face=(1, 1, 1), edge=(1, 1, 1), metal=0.0, rough=.45),
    "rubber": dict(coat=0.0, coat_rough=.5, flake=.06, spread=.7, f0=.04, tint=0.0, flop=0.0, face=(1, 1, 1), edge=(1, 1, 1), metal=0.0, rough=.8),
    "metal": dict(coat=0.0, coat_rough=.5, flake=1.0, spread=.25, f0=.9, tint=1.0, flop=.75, face=(1, 1, 1), edge=(1, 1, 1), metal=.9, rough=.25),
}


class PaintError(ValueError):
    pass


def finish(paint):
    """The numbers of layer 0 for SPEC["paint"]. None for "standard", which uses the kit's old material."""
    if paint is None or paint == "standard":
        return None
    if isinstance(paint, str):
        paint = {"type": paint}
    kind = paint.get("type")
    if kind == "standard":
        return None
    if kind not in PRESETS:
        raise PaintError(f"paint type {kind!r}: use one of {', '.join(TYPES)}")
    out = dict(PRESETS[kind])
    for k, v in paint.items():
        if k == "type":
            continue
        if k not in out:
            raise PaintError(f"paint key {k!r}: use {', '.join(out)}")
        out[k] = tuple(float(x) for x in v) if isinstance(out[k], tuple) else float(v)
    out["type"] = kind
    return out


def ggx(nh, a):
    a2 = a*a
    return a2/(math.pi*(nh*nh*(a2 - 1) + 1)**2)


def reflection(f, s, hl):
    """The lobe under the coat at sin(N,H) = s and H.L = hl, per unit of N.L, before any livery color.
    A microfacet lobe whose visibility term depends on H.L alone, 1/(4 (H.L)^2 + 1), so the table needs no other axis.
    The +1 keeps grazing light from blowing up, as shadowing between flakes does. The flakes sit at all angles inside
    the paint, so their Fresnel rise is weak."""
    nh = np.sqrt(np.clip(1 - s*s, 0, 1))
    hl = np.clip(hl, 0, 1)
    fresnel = f["f0"] + (1 - f["f0"])*.3*(1 - hl)**5
    value = f["flake"]*ggx(nh, f["spread"])*fresnel/(4*hl*hl + 1)
    face, edge = np.array(f["face"]), np.array(f["edge"])
    color = edge + (face - edge)*hl[..., None]**.7         # a pearl's hue turns with the angle between light and view
    return np.minimum(value[..., None]*color, 8.0)


def scattering(f, nv):
    """Multiplier on the livery color as the view goes from grazing (0) to head-on (1)."""
    face, edge = np.array(f["face"]), np.array(f["edge"])
    t = nv[..., None]**.6
    hue = edge + (face - edge)*t
    if f["flop"] >= 0:
        level = 1 - f["flop"]*(1 - nv)**1.3
    else:                                                 # a matte paint brightens a little at the edges
        level = 1 - f["flop"]*(1 - nv)**2
    return hue*level[..., None]


def encode(value):
    """RGB/A: A scales the value down when it is brighter than 1."""
    peak = value.max(-1, keepdims=True)
    a = 1/np.maximum(1, peak)
    rgba = np.concatenate([value*a, a], -1)
    return np.clip(np.round(rgba*255), 0, 255).astype(np.uint8)


def layers(paint):
    f = finish(paint)
    if f is None:
        return None
    return [f, FIXED["vinyl"], FIXED["rubber"], FIXED["metal"]]


def table(paint):
    """The table image for SPEC["paint"], or None for "standard"."""
    ls = layers(paint)
    if ls is None:
        return None
    t = np.linspace(0, 1, WIDTH)
    s, hl = np.meshgrid(t, np.linspace(0, 1, SIZE))
    out = np.zeros((4*SIZE + 5, WIDTH, 4), np.uint8)
    for k, f in enumerate(ls):
        out[k*SIZE:(k + 1)*SIZE] = encode(reflection(f, s, hl))
        sc = np.clip(scattering(f, t), 0, 1)              # kept at or under 1, so no encoding; the table says so with A = 255
        out[4*SIZE + k] = np.concatenate([np.round(sc*255), np.full((WIDTH, 1), 255)], -1).astype(np.uint8)
        row = 4*SIZE + 4
        out[row, k] = [round(f["coat"]*255), round(f["coat_rough"]*255), round(f["tint"]*255), round(f["metal"]*255)]
        out[row, 4 + k] = [round(f["rough"]*255), 0, 0, 255]
    return Image.fromarray(out, "RGBA")


def params(img):
    """Numbers per layer read back from a table: coat, coat_rough, tint, metal, rough."""
    a = np.asarray(img).astype(float)/255
    row = a[4*SIZE + 4]
    return [dict(coat=row[k, 0], coat_rough=row[k, 1], tint=row[k, 2], metal=row[k, 3], rough=row[4 + k, 0]) for k in range(4)]


def sample(img, layer, s, hl, nv):
    """Read a table the way the shader does, with the nearest texel: the reflection and the scattering at these angles."""
    a = np.asarray(img).astype(float)/255
    i = np.clip(np.round(np.asarray(s)*(WIDTH - 1)), 0, WIDTH - 1).astype(int)
    j = np.clip(np.round(np.asarray(hl)*(SIZE - 1)), 0, SIZE - 1).astype(int)
    r = a[layer*SIZE + j, i]
    refl = r[..., :3]/np.maximum(r[..., 3:], 1/255)
    n = np.clip(np.round(np.asarray(nv)*(WIDTH - 1)), 0, WIDTH - 1).astype(int)
    return refl, a[4*SIZE + layer, n][..., :3]


def godot(img, path):
    """A Godot 4 ImageTexture resource with the table's bytes as they are: no import step, no compression, no sRGB."""
    a = np.asarray(img.convert("RGBA"))
    data = ", ".join(str(v) for v in a.reshape(-1))
    with open(path, "w") as out:
        out.write('[gd_resource type="ImageTexture" load_steps=2 format=3]\n\n[sub_resource type="Image" id="Image_paint"]\n')
        out.write(f'data = {{\n"data": PackedByteArray({data}),\n"format": "RGBA8",\n"height": {a.shape[0]},\n"mipmaps": false,\n"width": {a.shape[1]}\n}}\n\n')
        out.write('[resource]\nimage = SubResource("Image_paint")\n')


# ---------------------------------------------------------------- swatches
def _sky(d, soft=.12):
    """A plain sky and ground for the swatches: light blue above, grey-brown below, blended over a soft horizon."""
    y = d[..., 1:2]
    top, low, ground = np.array((.22, .35, .62)), np.array((.62, .70, .80)), np.array((.20, .18, .16))
    sky = low + (top - low)*np.clip(y, 0, 1)**.5
    t = np.clip((y + soft)/(2*soft), 0, 1)
    return ground + (sky - ground)*t*t*(3 - 2*t)


def swatch(paint, color, size=220, light=(-.5, .65, .58)):
    """A sphere painted with this finish and livery color, lit by one light and the sky, as float RGB."""
    color = (np.array(color, float)/255)**2.2           # the livery is sRGB; light adds up in linear terms
    t = (np.arange(size) + .5)/size*2 - 1
    x, y = np.meshgrid(t, -t)
    r2 = x*x + y*y
    inside = r2 < 1
    n = np.dstack([x, y, np.sqrt(np.clip(1 - r2, 0, 1))])
    v = np.array((0, 0, 1.0))
    L = np.array(light, float)/np.linalg.norm(light)
    nl = np.clip(n @ L, 0, 1)
    nv = np.clip(n @ v, 1e-3, 1)
    hvec = (L + v)/np.linalg.norm(L + v)
    nh = np.clip(n @ hvec, 0, 1)
    s = np.sqrt(1 - nh*nh)
    hl = np.full_like(s, float(hvec @ L))
    refl_dir = 2*nv[..., None]*n - v
    env = _sky(refl_dir)
    ambient = _sky(n, 1.0)*.55
    sun = 1.5
    img = table(paint)
    if img is None:                                       # "standard": Lambert, a clear coat and the mirrored sky
        f = dict(coat=.6, coat_rough=.32)
        base = color*(nl[..., None]*sun + ambient)
        coat_w = f["coat"]
        lobe = ggx(nh, max(f["coat_rough"]**2, .0004))*(.04 + .96*(1 - hl)**5)/(4*np.clip(hl, .15, 1)**2)
        fres = .04 + .96*(1 - nv)**5
        out = base + coat_w*(lobe*nl*sun)[..., None] + coat_w*fres[..., None]*env*.35
    else:
        p = params(img)[0]
        refl, scat = sample(img, 0, s, hl, nv)
        albedo = color*scat
        base = albedo*(nl[..., None]*sun + ambient)
        mix = 1 - p["tint"] + p["tint"]*color
        spec = refl*mix*(nl*sun*math.pi)[..., None]
        coat_a = max(p["coat_rough"]**2, .0004)              # roughness squared, as Godot and Blender take it
        lobe = ggx(nh, coat_a)*(.04 + .96*(1 - hl)**5)/(4*np.clip(hl, .15, 1)**2)
        fres = .04 + .96*(1 - nv)**5
        mirror = p["coat"]*fres[..., None]*env + p["metal"]*albedo*env*.5
        out = base + spec + p["coat"]*(lobe*nl*sun)[..., None] + mirror
    return np.where(inside[..., None], out/(1 + out*.3), -1.0)   # a gentle roll-off so highlights don't clip flat; -1 outside


def sheet(path, colors=((32, 64, 140), (178, 30, 28), (236, 234, 228))):
    """Every paint type on a blue, a red and a white, one row per color."""
    from PIL import ImageDraw, ImageFont
    size, pad = 220, 36
    im = Image.new("RGB", (len(TYPES)*size, len(colors)*size + pad), (23, 30, 38))
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(22)              # labels on a preview only, never on a livery
    for i, kind in enumerate(TYPES):
        d.text((i*size + 14, 8), kind, (230, 236, 244), font=font)
        for j, c in enumerate(colors):
            a = swatch(kind, c, size)
            rgb = np.where(a < 0, np.array((23, 30, 38))/255, np.clip(a, 0, None)**(1/2.2))
            im.paste(Image.fromarray(np.clip(rgb*255, 0, 255).astype(np.uint8)), (i*size, pad + j*size))
    im.save(path)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for kind in PRESETS:
        img = table(kind)
        img.save(os.path.join(out, f"{kind}.png"))
        godot(img, os.path.join(out, f"{kind}.tres"))
    sheet(os.path.join(out, "paint_swatches.png"))
    print("wrote", ", ".join(f"{k}.png, {k}.tres" for k in PRESETS), "and paint_swatches.png in", out)


if __name__ == "__main__":
    main()
