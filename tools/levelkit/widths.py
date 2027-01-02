"""Where the road gets narrower or wider, and why. A change needs a reason the driver can see, or the road only looks wobbly."""
import numpy as np

from route import STEP

OPEN = ("verge", "alp", "runoff", "street")             # roadsides that leave room: nothing there squeezes a road
NAMES = dict(rail="guardrail", bank="bank", rock="rock", wall="wall", drop="low wall", bridge="bridge", cutting="tiled wall",
             event="concrete blocks", panel="sound wall", twin="second carriageway", fence="fence")
LEAST, SHARE = .75, .08                                 # metres, and share of the width, that a driver notices
SAME = 1.0                                              # metres from the road's usual width that still count as usual
RANGE = 2.5                                             # metres between the narrowest and the widest place a level should have
NEAR = 80                                               # metres after a wide spot has begun in which its bend or junction must come
OFTEN, SELDOM = 5.5, 1000                               # most changes in a kilometre, and the longest way without one


def changes(route):
    """Every stretch where the width keeps going one way, and by enough to notice, in driving order."""
    w, out = route.width, []
    way = np.sign(np.where(np.abs(np.diff(w)) < .004, 0, np.diff(w)))
    i = 0
    while i < len(way):
        j = i + 1
        while j < len(way) and way[j] == way[i]:
            j += 1
        if way[i] and abs(w[j] - w[i]) >= max(LEAST, SHARE*w[i]):
            out.append(dict(at=i*STEP, end=j*STEP, kind="widens" if way[i] > 0 else "narrows", before=float(w[i]), after=float(w[j])))
        i = j
    return out


def reason(lv, q, until):
    """What a driver sees there that explains the new width, which holds until `until`. None if nothing does."""
    r, spec = lv.route, lv.spec
    usual = float(np.median(r.width))
    i = np.arange(int(q["end"]/STEP), max(int(until/STEP), int(q["end"]/STEP) + 1) + 1)
    i = i % (r.n - 1) if r.loop else np.minimum(i, r.n - 1)
    sides = [max(set(k), key=list(k).count) for k in (lv.kind["left"][i], lv.kind["right"][i])]
    if sides == ["bridge", "bridge"]:
        return "a bridge"
    if spec.get("place") == "city" and any(c["radius"] < 40 and c["degrees"] > 60 and q["at"] - 40 < c["end"] and c["start"] < q["end"] + 40 for c in lv.corners):
        return "another street, round the corner"
    if q["kind"] == "narrows":
        for a, b, _ in spec.get("galleries", []):
            if a < q["end"] < b:
                return "a gallery"
        for a, b, _ in spec.get("villages", []):
            if a - 30 < q["end"] < b:
                return "houses on both sides"
        if "tunnel" in sides:
            return "a tunnel"
        shut = [NAMES.get(k, k) for k in sides if k not in OPEN]
        if len(shut) == 2 and q["after"] < usual - SAME:
            return f"between {shut[0]} and {shut[1]}" if shut[0] != shut[1] else f"{shut[0]} on both sides"
        if set(sides) & {"rock", "wall"} and q["after"] < usual - SAME:
            return f"{'rock' if 'rock' in sides else 'a wall'} on one side"
    else:
        if q["after"] <= usual + SAME:
            return "back to the usual width"
        a, b = q["at"] - 20, min(until, q["end"] + NEAR)  # a bend far down the road explains nothing here
        bends = [c for c in lv.corners if max(a, c["start"]) < min(b, c["end"] + 30)]
        if bends:
            c = min(bends, key=lambda c: c["radius"])
            return f"room in the {c['side']} bend at {c['start']:.0f}"
        for v in lv.roads[1:]:
            if any(name == "main" and a - 30 < s < b + 30 for name, s, _ in (v.route.start, v.route.end)):
                return "a junction"
    if abs(q["after"] - usual) <= SAME:
        return "back to the usual width"
    if r.loop and (q["end"] < 60 or until > r.length) or not r.loop and until > r.length - 90:
        return "the start and finish"
    if lv.surface[i[0]] != lv.surface[(i[0] - 30) % (r.n - 1)]:
        return f"{lv.surface[i[0]].rstrip('2').lower()} begins"
    return None


def checks(lv):
    """What the widths of a level must respect. A road of one width is dull, and one that swells and shrinks for no reason is worse."""
    r, out, found = lv.route, [], changes(lv.route)
    span, km = float(np.ptp(r.width)), r.length/1000
    out.append((span >= RANGE, f"the road varies by {span:.1f} m, {RANGE} or more needed"))
    out.append((len(found) <= max(3, OFTEN*km), f"{len(found)} changes of width, {max(3, int(OFTEN*km))} at most, or it wobbles"))
    marks = [0.0, *(x for q in found for x in (q["at"], q["end"])), r.length]
    calm = [b - a for a, b in zip(marks[::2], marks[1::2])]
    if r.loop and found:
        calm[0] += calm.pop()
    out.append((max(calm) <= SELDOM, f"longest way at one width {max(calm):.0f} m, limit {SELDOM}"))
    for n, q in enumerate(found):
        until = found[n + 1]["at"] if n + 1 < len(found) else r.length + (found[0]["at"] if r.loop else 0)
        why = reason(lv, q, until)
        out.append((why, f"{q['kind']} from {q['before']:.1f} to {q['after']:.1f} m at {q['at']:.0f}: " + (why or "nothing beside the road explains it")))
    return out
