"""The countries a city can stand in, and everything that changes with them.

A level picks one with `country`, and gets Japan when it says nothing. To add a country, fill in one more Country here. What
it shares with another one it can take from there, and what it needs of its own goes into a file like usa.py.
"""
from dataclasses import dataclass, field

import numpy as np

import ads
import citytex as ct
import stores
import usa


@dataclass(frozen=True)
class Country:
    keeps: str                          # the side of the road that traffic drives on
    words: dict                         # road paint: slow before a bend, sharp before a tight one, stop, limit, and how large (wide, long) each is
    marks: tuple                        # the road paint in the picture, one cell each
    plates: tuple                       # the traffic signs in the picture, one cell each
    draw_plates: object
    draw_routes: object
    stores: tuple                       # the businesses, always stores.ACROSS x stores.DOWN of them
    shop_words: dict                    # what is stuck on the windows
    billboards: tuple
    blades: tuple                       # upright signs
    styles: tuple                       # building fronts a level gets when it names none
    towers: tuple                       # and those its towers pick from
    walls: dict = field(default_factory=dict)          # wall colours of the photographed fronts
    lots: dict = field(default_factory=dict)           # how wide and high each style is built, for the grid district
    paints: np.ndarray = None           # parked cars
    yellow: str = "bend"                # the middle line is yellow in bends only, or "always"
    signals: str = "lying"              # "lying": three lamps in a row on an arm. "standing": red on top, on a mast arm
    blade_share: int = 2                # upright signs on this many of three buildings
    wires: bool = True                  # power poles along the streets
    fence: bool = True                  # a pipe fence between pavement and road
    canopy: bool = True                 # a slab over the shop fronts
    ads: dict = field(default_factory=dict)            # billboards with pictures, by brand: see ads.py
    blade_looks: dict = field(default_factory=dict)    # and upright signs with pictures, pictograms, bulbs or neon
    steps: bool = False                 # fire escapes, cornices, water tanks and what else usa_parts.py builds

    @property
    def near(self):
        """-1 where the own lane is left of the middle, 1 where it is on the right."""
        return -1 if self.keeps == "left" else 1

    @property
    def far_side(self):
        return "right" if self.keeps == "left" else "left"


TOWERS = ("glass", "ribbon", "fins", "piers", "office", "curtain", "louvres", "bands_dark", "bands_grey", "bank",
          "blue_bands", "steel_bands", "square", "hotel")
COUNTRIES = {
    "japan": Country(
        keeps="left", words=dict(slow=("スピード落せ", 2.0, 11), sharp=("急カーブ", 2.0, 8), stop=("止まれ", 1.8, 4.8), limit=("40", 1.5, 4.5), cross=("diamond", 1.5, 5)),
        marks=ct.MARKS, plates=ct.PLATES, draw_plates=ct.plates, draw_routes=ct.route_signs, stores=stores.STORES, shop_words=stores.WORDS,
        billboards=ct.BILLBOARDS, blades=ct.BLADES, styles=ct.STYLES, towers=TOWERS),
    "us": Country(
        keeps="right", words=dict(slow=("SLOW", 2.5, 4.4), sharp=("SLOW", 2.5, 4.4), stop=("STOP", 2.4, 4.2)),
        marks=usa.MARKS, plates=usa.PLATES, draw_plates=usa.plates, draw_routes=usa.route_signs, stores=usa.STORES, shop_words=usa.WORDS,
        billboards=usa.BILLBOARDS, blades=usa.BLADES, styles=tuple(usa.LOTS), towers=("glass", "deco", "curtain", "office", "deco_brick"),
        walls=usa.WALLS, lots=usa.LOTS, paints=usa.PAINTS, yellow="always", signals="standing", blade_share=1, wires=False, fence=False, canopy=False, steps=True, ads=ads.ADS, blade_looks=ads.LOOKS),
}
DISTRICTS = ("loose", "grid")            # how the buildings stand: with yards between them, or in closed blocks


def of(spec):
    return COUNTRIES[spec.get("country", "japan")]
