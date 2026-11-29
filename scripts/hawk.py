"""The red-tailed hawk that circles over the profile hero.

The bird is a small 3D model: ellipsoids for the body and head, a slab for the
beak, flat plates for the tail, and wings split into an arm and a fingered
hand. Every frame of the animation projects it to a filled 2D silhouette, seen
from a camera a little below the flight plane.

It flies a stadium-shaped circuit. Along the near and far straights we see it
in side profile, flapping in bouts. Through each turn it banks and glides, so
the view swings from belly to tail, then back, then head. CSS shows one frame
at a time, twelve per second, and slides the bird along the circuit.

World: X right, Y up, Z toward the camera. Bird: x forward, y up, z out along
the right wing.
"""

from __future__ import annotations

import math

EPS = math.radians(14)  # how far the camera sits below the flight plane
SCALE = 1.7  # px per model unit, before perspective
Q = 2  # path coordinates are whole numbers of 1/Q px

# ------------------------------------------------------------------ the bird

BODY = [((0.5, 0, 0), (5.5, 2.7, 2.8)), ((-4.4, 0.2, 0), (4.6, 2.3, 2.3))]  # centre, semi-axes
HEAD = ((6.0, 0.6, 0), (2.7, 2.3, 2.1))
NECK = ((4.0, 0.5, 0), (2.8, 2.4, 2.3))  # fills the pinch between head and chest
BEAK = [(8.3, 1.0), (9.7, .2), (9.4, -.9), (8.5, -.5)]  # x, y; a slab .5 either side of z=0
TAIL_FAN = [(-5.5, 1.3), (-10.4, 3.2), (-11.4, 2.4), (-11.9, 1.1), (-12, 0),
            (-11.9, -1.1), (-11.4, -2.4), (-10.4, -3.2), (-5.5, -1.3)]  # x, z at y=.2
TAIL_SIDE = [(-5, 1.7), (-10.4, 1.3), (-11.2, .8), (-11.5, 0), (-11.2, -.8), (-10.4, -1.2), (-5, -1.9)]  # x, y at z=0
SHOULDER = (1.2, 1.0, 2.2)
# Wing plates in (outward, forward) coordinates from the shoulder and the wrist.
ARM = [(0, 1.4), (4, 2.3), (8, 2.6), (11, 2.4), (11, -5.2), (8, -6.0), (4, -6.4), (0, -6.0)]
WRIST, ARM_LEAD, ARM_TRAIL = 11, 2.4, -5.2


def _hand() -> list[tuple[float, float]]:
    """The outer wing: five primaries splayed like fingers, then the trailing edge."""
    pts = [(0, 2.4), (3, 2.1), (5.8, 1.4)]
    roots, angles, lengths, w = [1.0, -0.1, -1.2, -2.3, -3.4], [0, 10, 22, 34, 46], [3.6, 4.2, 4.0, 3.4, 2.6], 0.45
    for i, (c0, a, ln) in enumerate(zip(roots, angles, lengths)):
        d = (math.cos(math.radians(a)), -math.sin(math.radians(a)))
        n = (-d[1], d[0])

        def at(t: float, k: float) -> tuple[float, float]:
            return 6.0 + t * d[0] + k * n[0], c0 + t * d[1] + k * n[1]
        pts += [at(0, w), at(ln, .25), at(ln + .35, 0), at(ln, -.25), at(0, -w)]
        if i < 4:
            pts.append((5.6, (c0 + roots[i + 1]) / 2))
    return pts + [(3, -4.6), (0, -5.2)]


HAND = _hand()

# Wing poses: arm dihedral, extra hand dihedral, arm sweep, extra hand sweep
# (degrees), and how far the body rides up or down.
POSES = {
    "G": (7, 3, -4, 12, 0),  # gliding
    "H": (50, -5, 8, 30, -.4),  # top of the upstroke
    "Hd": (28, 6, 0, 8, -.2),
    "D": (0, 8, 0, 6, .3),
    "L": (-32, 6, 4, 10, .5),  # bottom of the downstroke
    "Lu": (-12, -12, 10, 45, .2),  # hands folded back on the way up
    "Uu": (25, -18, 14, 55, -.2),
}
BEAT = ["H", "Hd", "D", "L", "Lu", "Uu"]  # one wingbeat, one frame each


def _add(a, b, k=1.0):
    return tuple(a[i] + k * b[i] for i in range(3))


def _area(pts) -> float:
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))


def _hull(pts):
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _xy(x: float, y: float) -> str:
    return f"{round(x * Q)} {round(y * Q)}"


def silhouette(psi: float, bank: float, pose: str) -> str:
    """Path data for the bird heading psi degrees (0 flies right, 90 away from
    the camera) and banked into a left turn by `bank` degrees, centred on the
    body, in 1/Q px. Every piece winds the same way, so nonzero fill unions them."""
    p, b = math.radians(psi), math.radians(bank)
    f = (math.cos(p), 0.0, -math.sin(p))
    r0 = (math.sin(p), 0.0, math.cos(p))
    u = (-r0[0] * math.sin(b), math.cos(b), -r0[2] * math.sin(b))
    r = (r0[0] * math.cos(b), math.sin(b), r0[2] * math.cos(b))
    ce, se = math.cos(EPS), math.sin(EPS)
    px = [v[0] * SCALE for v in (f, u, r)]
    py = [-(v[1] * ce + v[2] * se) * SCALE for v in (f, u, r)]
    alpha, beta, sweep, hand_sweep, bob = POSES[pose]

    def pr(q):
        q = (q[0], q[1] + bob, q[2])
        return sum(px[i] * q[i] for i in range(3)), sum(py[i] * q[i] for i in range(3))

    parts = []

    def polygon(pts, three_d=True):
        q = [pr(v) for v in pts] if three_d else pts
        a = _area(q)
        if abs(a) < 0.4:
            return
        if a < 0:
            q.reverse()
        parts.append("M" + " ".join(_xy(*v) for v in q) + "Z")

    def ellipsoid(c, ax):
        # The outline of a projected ellipsoid is an ellipse; find its axes.
        cx, cy = pr(c)
        cols = [(px[i] * ax[i], py[i] * ax[i]) for i in range(3)]
        sxx = sum(v[0] * v[0] for v in cols)
        syy = sum(v[1] * v[1] for v in cols)
        sxy = sum(v[0] * v[1] for v in cols)
        m, d = (sxx + syy) / 2, math.hypot((sxx - syy) / 2, sxy)
        th = 0.5 * math.atan2(2 * sxy, sxx - syy)
        rx, ry = math.sqrt(m + d), math.sqrt(max(m - d, 1e-6))
        ex, ey = rx * math.cos(th), rx * math.sin(th)
        arc = f"A{max(1, round(rx * Q))} {max(1, round(ry * Q))} {round(math.degrees(th))} 0 1"
        parts.append(f"M{_xy(cx + ex, cy + ey)}{arc} {_xy(cx - ex, cy - ey)}{arc} {_xy(cx + ex, cy + ey)}Z")

    for c, ax in BODY:
        ellipsoid(c, ax)
    ellipsoid(*NECK)
    ellipsoid(*HEAD)
    polygon(_hull([pr((x, y, z)) for x, y in BEAK for z in (-.5, .5)]), three_d=False)
    polygon([(x, .2, z) for x, z in TAIL_FAN])
    polygon([(x, y, 0) for x, y in TAIL_SIDE])

    for side in (1, -1):
        def axes(dihedral, swept):
            a, s = math.radians(dihedral), math.radians(swept)
            out = (-math.sin(s), math.cos(s) * math.sin(a), side * math.cos(s) * math.cos(a))
            fwd = (math.cos(s), math.sin(s) * math.sin(a), side * math.sin(s) * math.cos(a))
            return out, fwd
        sh = (SHOULDER[0], SHOULDER[1], side * SHOULDER[2])
        oa, fa = axes(alpha, sweep)
        oh, fh = axes(alpha + beta, sweep + hand_sweep)
        polygon([_add(_add(sh, oa, s), fa, c) for s, c in ARM])
        wr = _add(sh, oa, WRIST)
        polygon([_add(_add(wr, oh, s), fh, c) for s, c in HAND])
        # Fill the gaps that open at the wrist when the hand folds.
        polygon([wr, _add(wr, fa, ARM_LEAD), _add(wr, fh, ARM_LEAD)])
        polygon([wr, _add(wr, fa, ARM_TRAIL), _add(wr, fh, ARM_TRAIL)])
    return "".join(parts).replace(" -", "-")


# --------------------------------------------------------------- the circuit

STRAIGHT, RADIUS = 150, 50
TURN = math.pi * RADIUS
LAP = 2 * STRAIGHT + 2 * TURN
PERIOD, FPS = 20, 12
SLOTS = PERIOD * FPS
SPEED = LAP / SLOTS  # model units per frame
RAMP, BANK = 20, 27  # the bank eases in over RAMP units either side of a turn
CENTER, DEPTH, LIFT = (822, 132), 362, 0.39  # screen centre, perspective depth, tilt
TURNS = [(STRAIGHT, STRAIGHT + TURN), (2 * STRAIGHT + TURN, LAP)]
PSI_STEP, BANK_STEP = 7.5, 3  # glide frames are shared within these steps


def place(s: float) -> tuple[float, float, float]:
    """Position (X, Z) and heading at distance s around the circuit."""
    s %= LAP
    half = STRAIGHT / 2
    if s < STRAIGHT:
        return -half + s, RADIUS, 0.0
    s -= STRAIGHT
    if s < TURN:
        th = s / RADIUS
        return half + RADIUS * math.sin(th), RADIUS * math.cos(th), math.degrees(th)
    s -= TURN
    if s < STRAIGHT:
        return half - s, -RADIUS, 180.0
    th = (s - STRAIGHT) / RADIUS
    return -half - RADIUS * math.sin(th), -RADIUS * math.cos(th), 180 + math.degrees(th)


def bank(s: float) -> float:
    s %= LAP
    cover = sum(max(0.0, min(s + RAMP, b + k) - max(s - RAMP, a + k))
                for a, b in TURNS for k in (-LAP, 0, LAP))
    return BANK * cover / (2 * RAMP)


def screen(x: float, z: float) -> tuple[float, float, float]:
    k = DEPTH / (DEPTH - z)
    return CENTER[0] + x * k, CENTER[1] - LIFT * z * k, k


def timeline() -> list[tuple]:
    """One frame key per slot: ("use", pose, mirrored) for side views on the
    straights, ("glide", heading, bank) for the banked frames."""
    state = []
    for i in range(SLOTS):
        s = (i + .5) * SPEED
        state.append((place(s)[2], bank(s)))
    keys: list[tuple] = [()] * SLOTS
    i = 0
    while i < SLOTS:
        psi, b = state[i]
        if b > 0:
            qpsi, qb = round(psi / PSI_STEP) * PSI_STEP % 360, round(b / BANK_STEP) * BANK_STEP
            keys[i] = ("use", "G", qpsi == 180) if qb == 0 and qpsi in (0, 180) else ("glide", qpsi, qb)
            i += 1
            continue
        j = i
        while j < SLOTS and state[j][1] == 0:
            j += 1
        # Flap through the near pass; on the far pass, break the bout with a glide.
        n, far = j - i, psi == 180
        beats = n // 6
        seq = BEAT * ((beats - 1) // 2) + ["G"] * 6 + BEAT * (beats - 1 - (beats - 1) // 2) if far else BEAT * beats
        lead = (n - len(seq)) // 2
        for k in range(n):
            pose = seq[k - lead] if 0 <= k - lead < len(seq) else "G"
            keys[i + k] = ("use", pose, far)
        i = j
    return keys


def _pct(i: int) -> str:
    return f"{i * 100 / SLOTS:.3f}".rstrip("0").rstrip(".") + "%"


def _keyframes(name: str, vis: list[bool]) -> str:
    on, off = [], []
    (on if vis[0] else off).append("0%")
    for i in range(1, SLOTS):
        if vis[i] != vis[i - 1]:
            (on if vis[i] else off).append(_pct(i))
    (on if vis[-1] else off).append("100%")
    rules = [f"{','.join(g)}{{opacity:{v}}}" for g, v in ((off, 0), (on, 1)) if g]
    return f"@keyframes {name}{{{''.join(rules)}}}"


def hawk_svg(fill: str, rim: str | None = None) -> tuple[str, str, str]:
    """Return (defs, body, css) for the circling hawk.

    `rim` adds a thin edge of that colour around the silhouette, as if the
    bird were catching the last of the sun against a dark sky.
    """
    keys = timeline()
    frames = list(dict.fromkeys(keys))
    poses = list(dict.fromkeys(k[1] for k in frames if k[0] == "use"))
    defs = "".join(f'<path id="hw-{p}" d="{silhouette(0, 0, p)}"/>' for p in poses)

    rest = frames.index(("use", "H", False))
    els, css = [], [".hk{opacity:0;animation:%ds steps(1,end) infinite}.hk.rest{opacity:1}" % PERIOD]
    for n, key in enumerate(frames):
        cls = f"hk h{n}" + (" rest" if n == rest else "")
        if key[0] == "use":
            flip = ' transform="scale(-1 1)"' if key[2] else ""
            els.append(f'<use href="#hw-{key[1]}" class="{cls}"{flip}/>')
        else:
            els.append(f'<path class="{cls}" d="{silhouette(key[1], key[2], "G")}"/>')
        css.append(f".h{n}{{animation-name:h{n}}}" + _keyframes(f"h{n}", [k == key for k in keys]))

    stops = []
    for i in list(range(0, SLOTS, 3)) + [SLOTS]:
        x, z, _ = place(i * SPEED)
        sx, sy, k = screen(x, z)
        stops.append(f"{_pct(i)}{{transform:translate({sx:.1f}px,{sy:.1f}px) scale({k:.3f})}}")
    css.append(f".orbit{{animation:orbit {PERIOD}s linear infinite}}@keyframes orbit{{{''.join(stops)}}}")

    glow = ""
    if rim:
        defs += ('<filter id="hw-rim" x="-20%" y="-20%" width="140%" height="140%">'
                 '<feMorphology in="SourceAlpha" operator="dilate" radius=".7" result="m"/>'
                 f'<feFlood flood-color="{rim}"/><feComposite operator="in" in2="m"/>'
                 '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        glow = ' filter="url(#hw-rim)"'
    x, y, k = screen(0, RADIUS)
    body = (f'<g class="orbit" transform="translate({x:.1f} {y:.1f}) scale({k:.3f})" fill="{fill}"{glow}>'
            f'<g transform="scale({1 / Q:g})">{"".join(els)}</g></g>')
    return defs, body, "\n    ".join(css)
