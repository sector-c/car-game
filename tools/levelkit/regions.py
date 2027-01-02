"""Mountain regions: what the rock, the ground, the trees and the roadside look like in one part of the world.

`region` in an alpine level file fills in everything here that the file does not set itself. Not all mountains are the
same. docs/valley/construction.md says where the differences come from.
"""
import copy

REGIONS = {
    # Grazed valleys: bright turf high above the woods, broad dark spruces down to the ground, jagged grey limestone with snow.
    "alps": dict(
        cliff="granite", spruce=1.5, forested=.02, woods=.34, treeline=520, snowline=660, mix=dict(conifer=10, larch=2, broadleaf=1), yellow_line=False,
        palette=dict(
            road=dict(Tarmac=(66, 66, 69), Gravel=(112, 110, 102), Dirt=(118, 106, 86)), shoulder=(114, 110, 98), earth=(96, 84, 60),
            grass=((52, 62, 33), (94, 106, 56)), rock=((62, 64, 66), (134, 134, 130)), concrete=(164, 162, 154), bark=(90, 74, 60), rail=(176, 180, 182), boards=(112, 70, 42),
            leaf=dict(conifer=((26, 38, 26), (74, 92, 54)), larch=((52, 66, 26), (132, 146, 68)), broadleaf=((34, 50, 20), (104, 126, 52)), bush=((38, 54, 26), (94, 112, 54)), tuft=((74, 92, 42), (132, 148, 78))),
            sky=(58, 118, 196), haze=(176, 200, 224), cloud=(250, 250, 250), clouds=.40, fog=.00008, shadow=.66)),
    # A granite valley: pale sheer walls and domes without layers, tall bare-trunked pines with sky between them, dry golden grass.
    "sierra": dict(
        cliff="granite", forested=.16, woods=.62, treeline=1150, snowline=2600, mix=dict(pine=7, conifer=3, oak=1), yellow_line=True,
        palette=dict(
            road=dict(Tarmac=(60, 59, 58), Gravel=(138, 130, 116), Dirt=(122, 104, 84)), shoulder=(126, 112, 92), earth=(104, 82, 58),
            grass=((72, 68, 38), (126, 114, 66)), rock=((92, 88, 82), (186, 178, 164)), concrete=(150, 144, 132), bark=(118, 78, 52), rail=(108, 82, 64), boards=(92, 62, 42),
            leaf=dict(pine=((40, 48, 28), (98, 106, 56)), conifer=((30, 40, 27), (76, 88, 50)), oak=((44, 48, 20), (118, 112, 48)), bush=((46, 50, 28), (96, 96, 54)), tuft=((92, 82, 44), (158, 142, 86))),
            sky=(62, 116, 190), haze=(190, 200, 212), cloud=(250, 250, 250), clouds=.15, fog=.00009, shadow=.68)),
    # Layered limestone standing in steps over unbroken spruce and pine, yellow aspens at the edge of the meadows, snow on the ledges.
    "rockies": dict(
        cliff="layered", spruce=1.5, forested=.14, woods=.66, treeline=640, snowline=880, mix=dict(conifer=9, pine=2, aspen=2), yellow_line=True,
        palette=dict(
            road=dict(Tarmac=(68, 68, 70), Gravel=(122, 118, 110), Dirt=(118, 108, 94)), shoulder=(120, 114, 102), earth=(96, 86, 70),
            grass=((62, 68, 40), (112, 112, 66)), rock=((70, 70, 72), (148, 142, 132)), concrete=(158, 156, 150), bark=(112, 100, 88), rail=(150, 152, 152), boards=(98, 72, 52),
            leaf=dict(conifer=((28, 40, 31), (70, 88, 60)), pine=((34, 46, 29), (84, 98, 56)), aspen=((104, 84, 26), (186, 150, 52)), bush=((52, 58, 32), (110, 104, 52)), tuft=((80, 84, 48), (142, 138, 86))),
            sky=(50, 108, 190), haze=(180, 198, 218), cloud=(250, 250, 250), clouds=.35, fog=.00008, shadow=.66)),
    # A plateau above a canyon: pale dust, grey-green scrub and low round junipers, a few tall pines, and red and cream rock in level beds.
    "desert": dict(
        cliff="layered", forested=.05, woods=.16, treeline=900, snowline=5000, mix=dict(juniper=8, pinyon=4, pine=1), yellow_line=True,
        palette=dict(
            road=dict(Tarmac=(78, 75, 73), Gravel=(160, 134, 108), Dirt=(158, 122, 94)), shoulder=(158, 134, 106), earth=(150, 116, 88),
            grass=((112, 92, 62), (158, 134, 94)), rock=((112, 92, 74), (192, 166, 134)), concrete=(170, 150, 126), bark=(112, 92, 74), rail=(124, 96, 74), boards=(112, 82, 58),
            leaf=dict(juniper=((36, 42, 26), (82, 86, 54)), pinyon=((32, 40, 27), (72, 80, 50)), pine=((40, 48, 28), (98, 106, 56)), bush=((56, 60, 42), (108, 108, 78)), tuft=((112, 90, 50), (172, 146, 90))),
            sky=(52, 108, 190), haze=(176, 190, 212), cloud=(250, 250, 250), clouds=.3, fog=.00008, shadow=.66)),
}


def settle(spec):
    """Fills a level file in with its region. What the file says itself stays."""
    if spec.get("region") not in REGIONS:
        return
    own = copy.deepcopy(REGIONS[spec["region"]])
    pal, mine = own.pop("palette"), spec.get("palette", {})
    for k, v in mine.items():
        pal[k] = {**pal[k], **v} if isinstance(v, dict) and k in pal else v
    for k, v in own.items():
        spec.setdefault(k, v)
    spec["palette"] = pal
