"""Free pictograms for shop signs: what a store sells, as one plain shape in one colour.

    from icons import icon, stamp
    icon("pizza", 96)                               # a mask, 96 pixels square
    stamp(im, "pizza", (x0, y0, x1, y1), (r, g, b))      # drawn onto a picture, as large as the box allows

    python3 icons.py pizza guitar                   # fetches more of them. Needs `pip install cairosvg`

They are the filled set of Phosphor Icons (https://phosphoricons.com), under the MIT licence in icons/LICENSE. Leave out the ones
that are company logos.
"""
import io
import os
import sys
import tarfile
import urllib.request

from PIL import Image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
SOURCE = "https://registry.npmjs.org/@phosphor-icons/core/-/core-2.1.1.tgz"


def icon(name, size):
    return Image.open(os.path.join(HERE, name + ".png")).convert("L").resize((size, size), Image.LANCZOS)


def stamp(im, name, box, ink):
    x0, y0, x1, y1 = box
    n = int(min(x1 - x0, y1 - y0))
    im.paste(Image.new("RGB", (n, n), ink), (int((x0 + x1 - n)/2), int((y0 + y1 - n)/2)), icon(name, n))


if __name__ == "__main__":
    import cairosvg
    with urllib.request.urlopen(SOURCE, timeout=60) as r:
        pack = tarfile.open(fileobj=io.BytesIO(r.read()))
    fetch = lambda path: pack.extractfile("package/" + path).read()
    os.makedirs(HERE, exist_ok=True)
    with open(os.path.join(HERE, "LICENSE"), "wb") as f:
        f.write(fetch("LICENSE"))
    for name in sys.argv[1:]:
        if name.endswith("-logo"):
            sys.exit(f"{name}: a company's logo")
        im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=fetch(f"assets/fill/{name}-fill.svg"), output_width=256, output_height=256)))
        im.getchannel("A").save(os.path.join(HERE, name + ".png"), optimize=True)
        print(name)
