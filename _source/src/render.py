"""RMJSC 28. Run from project root. Caption and drawing helpers adapted from mathreel2."""

from physics import *
from math import exp, atan2
import skia, os, subprocess, sys, matplotlib, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, HGT, FPS = 1080, 1920, 60
INK = (17, 17, 20)
PAPER = (253, 253, 251)
GREY = (224, 225, 229)
RED = (210, 23, 33)
BLUE = (28, 95, 175)


def pop(t, t0, dur=0.28):
    """0 -> 1 with an overshoot."""
    u = clamp((t - t0) / dur)
    return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2 if u < 1 else 1.0


def col(rgb, a=1.0):
    return skia.Color4f(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, clamp(a)).toColor()


def fill(rgb, a=1.0, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=col(rgb, a))
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def line(rgb, width, a=1.0, dash=None):
    p = skia.Paint(
        AntiAlias=True,
        Color=col(rgb, a),
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=width,
        StrokeCap=skia.Paint.kRound_Cap,
        StrokeJoin=skia.Paint.kRound_Join,
    )
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(dash, 0))
    return p


def path_of(pts, close=False):
    p = skia.Path()
    p.moveTo(float(pts[0][0]), float(pts[0][1]))
    for x, y in pts[1:]:
        p.lineTo(float(x), float(y))
    if close:
        p.close()
    return p


SAMPLING = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def make_caption():
    """The on-video caption, with real Apple emoji."""
    txt = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 69)
    txt.set_variation_by_name("Bold")
    emo = ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160)
    im = Image.new("RGBA", (W, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lines = [("allat for ONE mark ", "😭🙏🥀")]
    for i, (s, e) in enumerate(lines):
        wt = d.textlength(s, font=txt)
        glyphs = None
        we = 0
        if e:
            g = Image.new(
                "RGBA",
                (
                    int(
                        ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(
                            e, font=emo
                        )
                    )
                    + 8,
                    200,
                ),
            )
            ImageDraw.Draw(g).text((0, 10), e, font=emo, embedded_color=True)
            g = g.crop(g.getbbox())
            k = 67 / g.height
            glyphs = g.resize((int(g.width * k), 67), Image.LANCZOS)
            we = glyphs.width
        x = (W - wt - we) / 2
        y = 18 + i * 78
        d.text((x, y), s, font=txt, fill=(255, 255, 255, 255))
        if glyphs:
            im.alpha_composite(glyphs, (int(x + wt), y + 4))
    arr = np.ascontiguousarray(np.array(im))
    return skia.Image.fromarray(
        arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType
    )


def draw_img(cv, img, x, y, scale=1.0, a=1.0, tint=None, center=False):
    w, h = img.width() * scale, img.height() * scale
    if center:
        x, y = x - w / 2, y - h / 2
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(a))
    if tint:
        p.setColorFilter(skia.ColorFilters.Blend(col(tint), skia.BlendMode.kSrcIn))
    cv.drawImageRect(img, skia.Rect.MakeXYWH(x, y, w, h), SAMPLING, p)


def font(p):
    return skia.Typeface.MakeFromFile(str(p))


cm = font(Path(matplotlib.get_data_path()) / "fonts/ttf/cmr10.ttf")
hand = font("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf")
tex = {
    p.stem: skia.Image.open(str(p)).withDefaultMipmaps()
    for p in Path("out/tex").glob("*.png")
}
caption = make_caption()


def clip(path, w, h):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            path,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgba",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return [
        skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
        for a in np.frombuffer(raw, np.uint8).reshape(-1, h, w, 4)
    ]


gifs = {
    "shoulder": [skia.Image.open("assets/shoulder.png")],
    "over": clip("assets/its-over.mp4", 480, 392),
    "throw": clip("assets/throw.mp4", 498, 374),
}
# Leave the green punchline below the crop until the bass hit.
gifs["long-story"] = [im.makeSubset(skia.IRect.MakeWH(480, 318)) for im in gifs["over"]]
track = build()


def stroke(a, b, w=3, color=INK, alpha=1, dash=None):
    cv.drawLine(*a, *b, line(color, w, alpha, dash))


def poly(points, w=3, color=INK, alpha=1, dash=None):
    cv.drawPath(path_of(points), line(color, w, alpha, dash))


def disk(x, y, r, color=INK, border=0, a=1):
    cv.drawCircle(x, y, r, fill(color, a))
    if border:
        cv.drawCircle(x, y, r, line(INK, border))


def rectangle(x, y, w, h, color=GREY, border=0):
    r = skia.Rect.MakeXYWH(x, y, w, h)
    cv.drawRect(r, fill(color))
    if border:
        cv.drawRect(r, line(INK, border))


def label(key, x, y, s=1, back=True):
    im = tex[key]
    z = s * 0.43
    w, h = im.width() * z, im.height() * z
    if back:
        cv.drawRoundRect(
            skia.Rect.MakeXYWH(x - w / 2, y - h * 0.39, w, h * 0.78),
            h / 3,
            h / 3,
            fill(PAPER, 0.86),
        )
    draw_img(cv, im, x, y, z, center=True)


def arrow(a, b, w=3.5, color=INK, alpha=1):
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = min(5 * w, 0.5 * hypot(dx, dy)) / max(1, hypot(dx, dy))
    dx *= k
    dy *= k
    x, y = b
    stroke(a, (x - 0.75 * dx, y - 0.75 * dy), w, color, alpha)
    cv.drawPath(
        path_of(
            [
                b,
                (x - dx - 0.43 * dy, y - dy + 0.43 * dx),
                (x - dx + 0.43 * dy, y - dy - 0.43 * dx),
            ],
            True,
        ),
        fill(color, alpha),
    )


def wall(x, y, w):
    stroke((x, y), (x + w, y), 4.3)
    for i in range(6, int(w), 16):
        stroke((x + i, y - 1), (x + i - 11, y - 14), 2.3)


def pin(x, y):
    disk(x, y, 7, PAPER, 3.4)


def spring(a, b, r=16, n=10, lw=3.5):
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    length = hypot(dx, dy)
    cv.save()
    cv.translate(x, y)
    cv.rotate(atan2(dy, dx) * 180 / pi)
    lead = min(length * 0.14, 24)
    p = skia.Path().moveTo(0, 0).lineTo(lead, 0)
    step = (length - 2 * lead) / n
    for i in range(n):
        f = lead + step * i
        p.cubicTo(f, -r * 1.37, f + step + r, -r * 1.37, f + step * 0.5, 0)
        p.cubicTo(f - r, r * 1.37, f + step, r * 1.37, f + step, 0)
    cv.drawPath(p.lineTo(length, 0), line(INK, lw))
    cv.restore()


def wheel(x, y, r, an, gear=False):
    cv.save()
    cv.translate(x, y)
    cv.rotate(an * 180 / pi)
    if gear:
        pts = []
        teeth = 20 if r > 60 else 13
        for i in range(teeth):
            for ofs, rad in [
                (-0.5, r),
                (-0.28, r),
                (-0.21, r + 9),
                (0.21, r + 9),
                (0.28, r),
            ]:
                a = (i + ofs) * 2 * pi / teeth
                pts.append((rad * cos(a), rad * sin(a)))
        pa = path_of(pts, True)
        cv.drawPath(pa, fill(GREY))
        cv.drawPath(pa, line(INK, 3))
    else:
        disk(0, 0, r, GREY, 4)
    disk(0, 0, r - 8, PAPER, 2.6)
    for _ in range(3 if gear else 2):
        stroke((9 - r, 0), (r - 9, 0), 5 if gear else 3.8)
        cv.rotate(60 if gear else 90)
    disk(0, 0, 11, GREY, 3)
    cv.restore()


def meme(name, n, x, y, size, angle=0, frame=True):
    im = gifs[name][n % len(gifs[name])]
    cv.save()
    cv.translate(x, y)
    cv.rotate(angle)
    s = size / im.width()
    h = s * im.height()
    if frame:
        box = skia.Rect.MakeXYWH(-size / 2 - 10, -h / 2 - 10, size + 20, h + 20)
        cv.drawRect(box, fill((0, 0, 0), 0.39, 21))
        cv.drawRect(box, fill((255, 255, 255)))
    draw_img(cv, im, 0, 0, s, center=True)
    cv.restore()


def formula(key, x, y, width, alpha=1.0):
    im = tex[key]
    draw_img(cv, im, x, y, width / im.width(), alpha, center=True)


GREEN = (11, 144, 73)
WATER = (178, 218, 254)
STEEL = (206, 211, 219)


def local(p, a=0):
    cv.save()
    cv.translate(*p)
    cv.rotate(a * 180 / pi)


def face(points, color=PAPER, w=3.4):
    p = path_of(points, True)
    cv.drawPath(p, fill(color))
    if w:
        cv.drawPath(p, line(INK, w))


def mech(a, b, w=12, c=STEEL):
    stroke(a, b, w + 5)
    stroke(a, b, w, c)
    pin(*a)
    pin(*b)


def pts(c, r, a, b, n=23):
    return [
        (c[0] + r * cos(a + (b - a) * i / n), c[1] + r * sin(a + (b - a) * i / n))
        for i in range(n + 1)
    ]


def sheave(x, y, r, angle):
    disk(x, y, r + 1, STEEL, 3)
    disk(x, y, r - 6, PAPER, 2.3)
    local((x, y), angle)
    for j in range(5):
        stroke((0, 0), (r - 6, 0), 3.7)
        cv.rotate(72)
    cv.restore()
    pin(x, y)


def tag(name, x, y, w, colour=INK, alpha=1):
    im = tex[name]
    draw_img(cv, im, x, y, w / im.width(), alpha, tint=colour, center=True)


def redline(x, y0, y1, t):
    stroke((x, y0), (x, y1), 6, RED)
    label_y = (y0 + y1) / 2 if t < 4.2 else min(156, (y0 + y1) / 2)
    tag("capA", x - 38, label_y, 32, RED)


def mass(p, w, h, key, angle=0):
    local(p, angle)
    rectangle(-w / 2, -h / 2, w, h, GREY, 3.6)
    for i in range(6, int(w), 12):
        stroke((i - w / 2, h / 2 - 2), (i + 5 - w / 2, h / 2 - 8), 1.7, INK, 0.49)
    label(key, 0, -2, 1.2 if w > 120 else 0.98, False)
    cv.restore()


def start(t):
    if t < 2.7:
        wall(302, 90, 476)
        redline(540, 90, 462, t)
        pin(540, 90)
        mass((540, 531), 217, 138, "kg")
        arrow((540, 452), (540, 321), 5.1, BLUE)
        tag("T", 589, 365, 48, BLUE)
        arrow((540, 605), (540, 734), 5.1)
        tag("fall", 607, 682, 59)
        arrow((851, 160), (851, 274), 5)
        label("gravity", 888, 221, 1.3)
    else:
        u = (t - 2.7) / 1.5
        d = 258 * (1 - u * u) - 143
        wall(381, 57, 318)
        mech((540, 57), (540, 204))
        sheave(540, 204, 122, -d / 122)
        redline(418, 204, 507 + d, t)
        stroke((662, 204), (662, 507 - d), 4)
        mass((418, 559 + d), 157, 105, "one")
        mass((662, 575 - d), 180, 137, "capB")
        arrow((277, 580 + d), (277, 495 + d), 4, BLUE)
        arrow((810, 522 - d), (810, 612 - d), 4, BLUE)
    im = "basic" if t < 2.7 else "atwood"
    z = pop(t, 1.48 if t < 2.7 else 2.91)
    if z:
        formula(im, 540, 826, 435 * (0.8 + 0.2 * z), min(1, 2 * z))


def platform(t, f):
    angle = f["theta"]
    C, P, B = f["C"], f["P"], f["B"]
    q = f["q"]
    O = (683, 554)
    # Roller guides mounted on a hinged second incline.
    if t >= 8.7:
        face([(683, 554), (649, 616), (717, 616)], PAPER)
        wall(642, 620, 78)
        stroke((683, 554), (965, 554), 2, INK, 0.6, [7, 8])
        poly(pts(O, 200, 0, angle), 2.3)
        label("a", 971, 533, 0.83)
    local(O, angle)
    rectangle(-349, -7, 698, 19, GREY, 3.3)
    if t < 8.7:
        wall(-357, 14, 714)
    if t >= 7.2:
        for side in [-1, 1]:
            rectangle(side * 337 - 7, -73, 14, 66, STEEL, 3.4)
            spring((side * 337, -40), (side * 211 + q, -40), 11, 7, 2.8)
            label("k1" if side < 0 else "k2", side * 291 + q * 0.39, -85, 0.85)
    if t >= 14.4:
        # A magnet rides with the trolley above a fixed field coil.
        for i, side in enumerate([-1, 1]):
            rectangle(
                q - 65 + i * 65,
                -45,
                65,
                31,
                (249, 205, 202) if not i else (183, 216, 250),
                2.6,
            )
            tag(
                "N" if not i else "capS", q + side * 33, -29, 19, RED if not i else BLUE
            )
        rectangle(36, 25, 184, 24, STEEL, 3)
        for i in range(16):
            x = 48 + 10.6 * i
            cv.drawOval(skia.Rect.MakeXYWH(x - 8, 14, 17, 46), line(INK, 2.7))
        for j in range(4):
            v = 40 + j * 18
            path = [
                (q + 35, v * 0.1 - 15),
                (q + 53 + v * 0.25, -42 - v * 0.64),
                (q - 53 - v * 0.25, -42 - v * 0.64),
                (q - 35, v * 0.1 - 15),
            ]
            p = skia.Path().moveTo(*path[0]).cubicTo(*path[1], *path[2], *path[3])
            cv.drawPath(p, line(BLUE, 2, 0.6, [7, 4]))
        direction = 56 * math.tanh(f["i"] / 3)
        arrow((q, -112), (q + direction, -112), 3.5, BLUE)
    if t >= 5.7:
        for dx in [-127, 127]:
            wheel(q + dx, -28, 21, q / 21)
    if t >= 8.7:
        pin(0, 0)
    if t >= 11.7:
        pin(-281 / cos(angle), 0)
    cv.restore()
    # Main wedge, with a fixed angle and a sliding mass on its upper face.
    local(C, angle)
    face([(-212, 0), (187, -234), (187, 0)], PAPER, 4)
    face([(-106, -21), (162, -180), (162, -21)], (243, 244, 246), 2.2)
    rectangle(-213, 0, 427, 12, STEEL, 3.6)
    poly(pts((-210, 0), 71, -0.53, 0), 2.6)
    label("theta", -119, -25, 0.88)
    if t < 11.7:
        label("capM", 119, -68, 1.13, False)
    if t >= 11.7:
        # Flywheel inside the truss turns a spring-loaded piston.
        z = f["phase"] * 1.42
        wheel(98, -85, 42, z, True)
        wheel(18, -73, 31, -z * 20 / 13 + 0.21, True)
        pin1 = (18 + 20 * cos(-z * 20 / 13), -73 + 20 * sin(-z * 20 / 13))
        stroke((18, -73), pin1, 5)
        spring(pin1, (-72, -15), 6, 6, 2.4)
        pin(*pin1)
    cv.restore()
    if t >= 14.4:
        a = angle - 0.53
        dx = 74 * math.tanh(f["i"] / 3)
        if abs(dx) > 12:
            arrow(add(B, 0, -52, a), add(B, dx, -52, a), 3.7, BLUE)
    if t >= 5.7:
        anchor = add(P, -430, 35, angle - 0.53)
        stroke(anchor, add(anchor, 0, 41, angle - 0.53), 4)
        spring(anchor, add(B, -44, 0, angle - 0.53), 11, 10, 3)
    else:
        stroke(add(C, -212, 12, angle), add(C, -212, 46, angle), 5)
        stroke(add(C, 187, 12, angle), add(C, 187, 46, angle), 5)
    mech(add(C, 187, -234, angle), P, 9)
    mass(B, 86, 78, "capB", angle - 0.53)
    if 5.7 <= t < 10.2:
        # Normal force and weight in the moving frame.
        a = angle - 0.53
        n = add(B, 0, -122, a)
        arrow(add(B, 0, -40, a), n, 3.9, BLUE)
        tag("N", n[0] - 15, n[1] - 15, 24, BLUE)
        arrow(add(B, 0, 33), add(B, 0, 108), 3.7)
        label("fall", B[0] + 35, B[1] + 89, 0.84)
    if t < 5.7:
        a = angle - 0.53
        arrow(add(B, 52, -73, a), add(B, -36, -73, a), 4, BLUE)
        label("s", *add(B, 0, -97, a), 0.97)


def ropes(t, f):
    y, P = f["y"], f["P"]
    x = 157
    dist = f["tank"]
    beta = atan2(P[1] - 82, P[0] - 850)
    ang = f["theta"] - 0.53
    n = beta - pi / 2
    stroke((192, 47), (850, 47), 3.6)
    if t >= 5.7:
        rectangle(415, 42, 154, 10, PAPER)
        for side in [-1, 1]:
            stroke((492 + 35 * side, 82), (492 + 35 * side, y), 3.7)
            sheave(492 + 70 * side, 82, 35, side * y / 35 - dist / 35)
        spring((492, 19), (492, y - 35), 12, 10, 2.8)
        wall(466, 19, 52)
        sheave(492, y, 35, (dist + 2 * y) / 35)
    for X in [192, 422, 562, 850] if t >= 5.7 else [192, 850]:
        wall(X - 57, 19, 114)
        stroke((X, 19), (X, 82), 5)
        pin(X, 82)
    stroke(add((850, 82), 35, 0, n), add(P, 35, 0, n), 4)
    stroke(add(P, 0, 35, ang), add(f["B"], 43, 0, ang), 4)
    for X in [192, 850]:
        sheave(X, 82, 35, -dist / 35)
    sheave(*P, 35, -f["s"] / 35)
    if 5.7 <= t < 10.2:
        label("k3", 527, 110, 0.78)
    if t < 10.2:
        redline(x, 82, dist - 62, t)
        mass((x, dist), 161, 124, "one")
        arrow((42, dist - 53), (42, dist + 58), 4)
        label("gravity", 63, dist, 1)
    else:
        redline(x, 82, dist - 88, t)
        tank(t, f, dist)


def tank(t, f, d):
    x = 157
    h = f["h"]
    slope = f["wave"]
    base = d + 77
    poly([(42, d - 67), (157, d - 88), (272, d - 67)], 3.4)
    pin(157, d - 88)
    samples = []
    for i in range(61):
        j = i / 60
        v = (
            base
            - h
            + slope * (j - 0.5)
            + 6.8 * sin(j * 8 + 6 * t)
            + 4 * sin(14 * j - t * 11)
        )
        samples.append((42 + 230 * j, v))
    face(samples + [(272, base), (42, base)], WATER, 0)
    poly(samples, 3.3, BLUE)
    for k in range(26):
        a = (k * 0.618 + 0.09 * sin(t * 3 + k)) % 1
        y = base - 4 - (h - 21) * ((t * 0.8 + k * 0.236) % 1)
        cv.drawCircle(48 + 218 * a, y, 1.5 + k % 4, line(BLUE, 1.4, 0.53))
    poly([(42, d - 67), (42, base), (272, base), (272, d - 67)], 5)
    label("rho", 81, base - 23, 0.92, False)
    label("mt", 157, d - 28, 1.2)
    x = 206
    poly([(x, base), (x, base + 29), (184, base + 42)], 19)
    poly([(x, base), (x, base + 29), (184, base + 42)], 12, WATER)
    if t >= 11.7:
        arrow((49, base + 11), (49, base + 67), 3, BLUE)
        label("speed", 76, base + 40, 0.85)
    if 15.6 <= t:
        poly([(311, 379), (311, base + 19), (221, base + 19)], 2.6)
        for a in [-1, 1]:
            face(
                [
                    (193, base + 19 + a * 10),
                    (219, base + 19 + a * 10),
                    (206, base + 19),
                ],
                GREY,
                2.6,
            )
        stroke((224, base + 9), (224, base + 30), 3.5)
        stroke((224, base + 19), (239 + 10 * f["gate"], base + 19), 4)
    # Integrate the trajectory of each parcel using its actual release height.
    for j in range(50):
        u = (j / 50 + t * 2.35) % 1 * 0.427
        old = track[max(0, round((t - u) * 60))]
        sy = old["tank"] + 119
        if t - u < 10.2:
            continue
        xx = 184 - u * 202 + 4 * sin(j * 10.7)
        yy = sy + u * 280 + u * u * 1220
        if yy > 632 and t >= 11.7:
            continue
        disk(xx, yy, 2.5 + (j % 5) * old["gate"] * 1.6, BLUE, 0, 0.59)
    if t < 11.7:
        arrow((222, base + 62), (222, base + 157), 4, BLUE)
        label("speed", 250, base + 110, 1.1)


def pressure(f):
    y = f["P"][1]
    x = f["P"][0]
    u = (x - 680) * 0.43
    py = 146 + u - 85 + (y - 232) * 0.28
    piston = (681, py)
    wall(646, 19, 78)
    stroke((681, 19), (681, 76), 4)
    rectangle(647, 76, 68, py - 76, (222, 237, 250))
    poly([(647, 201), (647, 76), (715, 76), (715, 201)], 3.6)
    rectangle(648, py - 7, 66, 14, STEEL, 3)
    # Rolling follower in the piston rod and connecting link.
    mech(piston, (681, py + 78), 7)
    d = hypot(x - 681, y - py - 78)
    local((681, py + 78), atan2(y - py - 78, x - 681))
    stroke((0, 0), (d, 0), 6)
    rectangle(9, -9, 66, 18, GREY, 3)
    stroke((75, 0), (d, 0), 3, GREY)
    pin(0, 0)
    cv.restore()
    for i in range(9):
        u = (0.618 * i + f["t"] * 0.2) % 1
        disk(
            655 + 52 * u,
            82 + (py - 98) * (0.5 + 0.44 * sin(f["t"] * 6 + i * 3.81)),
            2.4,
            BLUE,
            0,
            0.72,
        )
    stroke((715, 92), (748, 92), 4)
    disk(770, 98, 33, PAPER, 3)
    for a in np.linspace(2.39, 7.04, 14):
        stroke(
            add((770, 98), 22, 0, a),
            add((770, 98), 28, 0, a),
            2.2,
            RED if a > 6.2 else INK,
        )
    arrow((770, 98), add((770, 98), 24, 0, 4.6 - (py - 145) * 0.038), 3.1, RED)
    disk(770, 98, 3)
    tag("p", 769, 112, 13)
    label("p", 629, 129, 0.75)
    spring((607, 60), (607, py + 78), 8, 10, 2.7)
    stroke((607, 60), (607, 19), 3)
    wall(593, 19, 40)
    mech((607, py + 78), (681, py + 78), 6)


def laser(t, f):
    mount = (492, f["y"])
    z, tip = f["z"], f["tip"]
    if t < 16.8:
        z = (492, mount[1] + 68)
        tip = (492, z[1] + 67)
    spot = (311, f["spot"])
    rectangle(302, 168, 19, 213, STEEL, 3.3)
    for k in range(16):
        y = 174 + k * 13
        stroke((305, y), (319, y + 4), 2.4)
    for target in [z, tip]:
        mech(mount, target, 7)
        mount = target
    disk(*z, 11, GREY, 3)
    pin(*z)
    if t >= 16.8:
        label("l1", z[0] - 29, z[1] - 27, 0.76)
    if t >= 16.8:
        stroke((492, f["y"] + 34), (492, f["y"] + 165), 2, INK, 0.42, [6, 8])
        label("l2", tip[0] + 32, tip[1] - 41, 0.76)
        for i in range(1, 19):
            j = round(t * 60) - i
            if j >= 1008:
                stroke(
                    track[j]["tip"],
                    track[j + 1]["tip"],
                    4 - i * 0.16,
                    BLUE,
                    0.6 - i * 0.032,
                )
    alpha = atan2(spot[1] - tip[1], spot[0] - tip[0])
    # Transmission grating in front of the photodiode strip. Off-axis
    # maxima move with incidence angle; only captured orders light cells.
    gx = 350
    slope = (tip[1] - spot[1]) / (tip[0] - spot[0])
    gy = spot[1] + (gx - spot[0]) * slope
    rectangle(346, 158, 8, 232, (211, 229, 245), 2)
    for j in range(28):
        stroke((344, 161 + 8 * j), (356, 161 + 8 * j), 1.6)
    for j in [-3, -2, -1, 1, 2, 3]:
        sn = -slope / sqrt(1 + slope * slope) + 0.255 * j
        if abs(sn) >= 0.96:
            continue
        yy = gy + (gx - 311) * sn / sqrt(1 - sn * sn)
        if 170 < yy < 376:
            stroke((gx, gy), (311, yy), 2.6, RED, 0.83 - 0.13 * abs(j))
            disk(311, yy, 3.4, RED, 0, 0.9)
    stroke(tip, spot, 10, RED, 0.11)
    stroke(tip, spot, 3.5, RED)
    disk(*spot, 11, RED, 0, 0.25)
    disk(*spot, 5, RED)
    local(tip, alpha)
    rectangle(-30, -13, 61, 26, GREY, 3)
    rectangle(18, -10, 19, 20, RED, 2)
    pin(0, 0)
    cv.restore()


def turbine(t, f):
    phase = pi - f["phase"]
    x, y = 145, 729
    # Pinion and crankshaft. The crank slides a vertical yoke against the tilting track.
    for p1, p2 in [((145, 729), (145, 904)), ((402, 749), (402, 904))]:
        mech(p1, p2, 8)
        wall(p2[0] - 36, p2[1], 72)
    # Belt to generator.
    if t >= 13.2:
        for j in (-1, 1):
            a = j * math.acos(21.5 / 111)
            left = add((402, 749), 43, 0, a)
            right = add((513, 749), 21.5, 0, a)
            stroke(left, right, 4)
            for k in range(4):
                u = (k / 4 - j * phase * 0.395) % 1

                def belt(v):
                    return tuple(l + v * (r - l) for l, r in zip(left, right))

                stroke(belt(u), belt(min(1, u + 0.092)), 4, BLUE)
        wheel(513, 749, 21.5, phase * 2)
    local((x, y), phase)
    for r in [86, 96]:
        cv.drawCircle(0, 0, r, line(INK, 3.5))
    for i in range(12):
        stroke((0, 0), (96, 0), 4.3)
        poly([(91, -7), (121, -7), (124, 11)], 6)
        cv.rotate(30)
    cv.restore()
    for k in range(28):
        u = (k * 0.618 + t * 1.6) % 1
        disk(
            80 - u * (37 + 39 * sin(k * 13)),
            626 - 82 * u + 233 * u * u,
            3 + k % 3,
            BLUE,
            0,
            0.68 * (1 - u),
        )
    wheel(145, 729, 80, phase, True)
    wheel(275, 739, 43, -phase * 20 / 13, True)
    wheel(402, 749, 77, phase + 0.08, True)
    wheel(402, 749, 43, phase)
    a = (402 + 37 * cos(phase), 749 + 37 * sin(phase))
    top = (402, 554 - 281 * math.tan(f["theta"]))
    for dx in [-14, 14]:
        stroke((402 + dx, 569), (402 + dx, 650), 4.3)
    mech(top, (402, a[1]), 8)
    rectangle(352, a[1] - 10, 100, 20, GREY, 3)
    stroke((361, a[1]), (443, a[1]), 7)
    pin(*a)
    label("omega", 255, 633, 1.13)
    arrow((282, 629), (294, 658), 3)


def gen(t, f):
    phi = -2 * f["phase"]
    # Rotating rectangular armature and two slip rings inside a horseshoe field.
    x = 644
    y = 749
    for j in [-1, 1]:
        rectangle(
            x - 89,
            y + j * 87 - 19,
            178,
            38,
            (247, 202, 202) if j == -1 else (184, 220, 251),
            3.7,
        )
        tag("N" if j < 0 else "capS", x, y + j * 87, 24, RED if j < 0 else BLUE)
    for k in range(5):
        u = x - 77 + 38 * k
        arrow((u, y - 63), (u, y + 64), 2.6, BLUE, 0.6)
    stroke((513, 749), (772, 749), 7)
    pin(513, 749)
    for j in range(5):
        g = 51 - j * 4
        dx = 13 * sin(phi)
        dy = g * cos(phi)
        poly(
            [
                (x - 63 - dx, y - dy),
                (x + 63 - dx, y - dy),
                (x + 63 + dx, y + dy),
                (x - 63 + dx, y + dy),
                (x - 63 - dx, y - dy),
            ],
            2.7,
        )
    disk(x, y, 12, GREY, 3)
    pin(x, y)
    for j in [0, 1]:
        cv.drawOval(skia.Rect.MakeXYWH(740 + j * 15, 719, 12, 60), line(INK, 4))
    if t >= 14.4:
        label("E", 645, 891, 1.1)
    if t < 14.4:
        for j in [-1, 1]:
            poly([(755, 749 + j * 27), (848, 749 + j * 27), (848, 749 + j * 59)], 3.5)
            pin(848, 749 + j * 59)
        return
    # RLC circuit, current meter, oscilloscope and the flexible leads back to the girder.
    start = add((683, 554), 36, 37, f["theta"])
    end = add((683, 554), 220, 37, f["theta"])
    poly([start, (start[0], 627), (773, 627), (773, 718), (745, 718)], 3.2)
    poly([end, (1017, end[1]), (1017, 889), (755, 889), (755, 779)], 3.4)
    poly(
        [(773, 685), (800, 685)]
        + [(805 + 7 * i, 685 + (-1) ** i * 10) for i in range(12)]
        + [(889, 685), (1017, 685)],
        3,
    )
    label("R", 844, 709, 0.74)
    rectangle(906, 675, 64, 21, PAPER)
    for j in [-1, 1]:
        x = 938 + j * 9
        stroke((x, 664), (x, 706), 4.5)
        stroke((x, 685), (938 + j * 34, 685), 3.6)
    label("C", 967, 708, 0.75)
    label("L", *add((683, 554), 233, 36, f["theta"]), 0.85)
    # Scope connected across the two leads.
    stroke((773, 710), (818, 745), 3)
    stroke((988, 745), (1017, 710), 3)
    rectangle(795, 728, 203, 124, GREY, 4)
    rectangle(805, 738, 181, 103, PAPER, 2)
    for k in range(1, 9):
        stroke((805 + k * 20, 738), (805 + k * 20, 841), 1, INK, 0.25)
    for k in range(1, 5):
        stroke((805, 738 + k * 20), (985, 738 + k * 20), 1, INK, 0.25)
    for key, m, col in [("i", 3.6, BLUE), ("emf", 0.48, RED)]:
        poly(
            [
                (810 + j * 2, 789 - track[round(60 * t) - 85 + j][key] * m)
                for j in range(86)
            ],
            3.2,
            col,
        )
    label("I", 906, 871, 0.87)
    for k in range(10):
        u = (k * 0.1 + f["charge"] * 0.05) % 1
        disk(767 + u * 245, 889, 4.8, BLUE)


def machine(t, cold):
    f = track[round(t * 60)]
    if t < 4.2:
        start(t)
        return
    k = 1 if cold else ease(t, 17.8, 18.12)
    zoom = 1 - (0.195 if cold else 0.313) * k - 0.205 * ease(t, 20.17, 20.5)
    if t < 11.7:
        zoom = 1.01
    punch = (ease(t, 13.16, 13.41) - ease(t, 13.98, 14.39)) * 1.26
    cv.save()
    cv.translate(540, 0)
    cv.scale(zoom, zoom)
    cv.translate(-540, 0)
    if punch:
        cv.translate(540, 470)
        cv.scale(1 + punch, 1 + punch)
        cv.translate(-540 - 80 * punch, -470 - 207 * punch)
    if t >= 11.7:
        turbine(t, f)
    if t >= 7.2:
        pressure(f)
    if t >= 13.2:
        gen(t, f)
    platform(t, f)
    ropes(t, f)
    if t >= 15.6:
        laser(t, f)
    cv.restore()
    if 4.2 <= t < 11.7:
        key, width = (
            ("incline", 571) if t < 5.7 else ("lag", 844) if t < 10.2 else ("jet", 590)
        )
        if t < 8.7 or t >= 10.2:
            formula(key, 540, 824, width)
    if 13.38 < t < 14.24:
        alpha = ease(t, 13.38, 13.58) - ease(t, 14.11, 14.24)
        cv.drawRect(skia.Rect.MakeXYWH(151, 790, 778, 135), fill(PAPER, 0.95 * alpha))
        formula("rlc", 540, 858, 718, alpha)
    if cold or 18 <= t < 20.4:
        cv.save()
        cv.clipRect(
            skia.Rect.MakeXYWH(6, 766 if cold and t < 18.61 else 652, 1068, 302)
        )
        if not cold and t >= 19.40:
            z = pop(t, 19.40, 0.17)
            if z > 0:
                formula("matrix", 540, 721, 812 * (0.81 + 0.19 * z), min(1, z * 2))
                formula("dae", 540, 880, 1010 * (0.81 + 0.19 * z), min(1, z * 2))
        else:
            scroll = (t - 18) * 7.32 if not cold else (t - 17) * 7
            for j in range(26):
                cy = 693 + (j - scroll) * 68.8
                if 605 < cy < 1010:
                    formula("eq" + str(j % 12), 540, cy, 990)
        cv.restore()


beats = [
    1.2,
    2.7,
    4.2,
    5.7,
    7.2,
    8.7,
    10.2,
    11.7,
    13.2,
    14.4,
    15.6,
    16.8,
    18.0,
    19.40,
    20.4,
]


def head(t, cold):
    left = (
        round(299 * (1 - clamp((t - 1.2) / 21.3)) ** 1.46)
        if not cold
        else round(6 - 4 * t)
    )
    draw_img(cv, tex["head"], 31, 475, 0.46)
    cv.drawString("time left", 884, 468, skia.Font(cm, 23), fill(INK))
    cv.drawString(
        f"{left // 60}:{left % 60:02}",
        884,
        521,
        skia.Font(cm, 63),
        fill(RED if left < 60 else INK),
    )
    stroke((34, 535), (1046, 535), 2.3)
    formula("main", 540, 579, 992)
    n = max(0, sum(t >= a - 0.00001 for a in beats) - 1)
    key = "part" + str(n) if n <= 11 else ["show", "exact", "choose"][n - 12]
    if cold:
        key = "show"
    im = tex[key]
    g = 1 if cold else pop(t, beats[n], 0.18)
    if g:
        draw_img(
            cv,
            im,
            106,
            621,
            min(0.595, 934 / im.width()) * (0.91 + 0.09 * g),
            min(1, 2 * g),
        )


def circle_ink(cx, cy, rx, ry, progress, tilt=-6):
    if progress <= 0:
        return
    poly(
        [
            (cx + rx * cos(a), cy + ry * sin(a) + tilt * cos(a))
            for a in np.linspace(-1.7, -1.7 + 6.68 * progress, 75)
        ],
        5.5,
        RED,
    )


def choices(t):
    for n in range(4):
        appear = 20.4 + 0.225 * n
        if t <= appear:
            continue
        x = 540
        y = 1222 + n * 99
        z = pop(t, appear, 0.14)
        formula("ans" + str(n), x, y, 602 * (0.78 + 0.22 * z), min(1, z * 2))
        progress = ease(t, 21.19 + 0.073 * n, 21.29 + 0.073 * n)
        if progress:
            cv.save()
            cv.clipRect(skia.Rect.MakeXYWH(712, y - 33, 42, 72 * progress))
            tag("ans" + str(n), x, y, 602, RED)
            cv.restore()
            stroke((714, y + 34), (714 + progress * 39, y + 32), 5, RED)
    if t >= 21.64:
        # Ink stamp enters on the single heavy downbeat.
        u = clamp((t - 21.64) / 0.113)
        local((540, 916), -0.128)
        k = 1 + (0.92 * (1 - u) ** 3)
        cv.scale(k, k)
        cv.saveLayerAlpha(None, int(255 * min(1, u * 2)))
        box = skia.Rect.MakeXYWH(-389, -70, 778, 140)
        cv.drawRoundRect(box, 6, 6, fill(PAPER, 0.96))
        cv.drawRoundRect(box, 6, 6, line(RED, 9))
        tag("ban", 0, -1, 717, RED)
        cv.restore()
        cv.restore()


def exam(t):
    head(t, t < 1.2)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, 690, 1080, 1642))
    cv.translate(0, 695)
    machine(t + 17.39 if t < 1.2 else t, t < 1.2)
    cv.restore()
    if t >= 20.4:
        choices(t)
    if 1.92 < t < 2.7:
        circle_ink(679, 1522, 115, 49, ease(t, 1.92, 2.19))
        if t > 2.17:
            cv.save()
            cv.translate(807, 1497)
            cv.rotate(-10)
            cv.drawString("easy", 0, 0, skia.Font(hand, 59), fill(RED))
            cv.restore()
    draw_img(cv, tex["foot"], 540, 1669, 0.28, center=True)


# Tray corner tracks keyed to the source video. The paper folds away
# from the camera as the back of the tray becomes visible at frame 16.
corners = {
    0: ((166, 241), (322, 260), (349, 361), (135, 347)),
    3: ((159, 245), (317, 265), (346, 365), (130, 352)),
    5: ((150, 246), (309, 266), (338, 369), (124, 354)),
    7: ((145, 248), (308, 265), (336, 370), (121, 357)),
    9: ((138, 251), (303, 264), (330, 371), (116, 361)),
    11: ((134, 253), (297, 261), (322, 371), (110, 364)),
    13: ((131, 253), (296, 261), (321, 371), (108, 364)),
    14: ((114, 257), (275, 236), (288, 322), (102, 325)),
    15: ((110, 257), (273, 236), (286, 320), (101, 324)),
}


def paper_corners(n):
    lo = max(k for k in corners if k <= n)
    hi = min(k for k in corners if k >= n)
    v = (n - lo) / max(1, hi - lo)
    return [
        (x + (a - x) * v, y + (b - y) * v)
        for (x, y), (a, b) in zip(corners[lo], corners[hi])
    ]


def projection(dst):
    m = skia.Matrix()
    assert m.setPolyToPoly([(0, 450), (1080, 450), (1080, 1690), (0, 1690)], dst)
    return m


THROW = 22.55
BLAST = 23.45


def finale(t):
    dt = t - THROW
    # Leave room for the viewer to recognize the actual paper before the toss.
    frame = min(
        102,
        int(max(0, dt) * 14 / 0.666667)
        if dt < 2 / 3
        else 14 + round((dt - 2 / 3) * 30),
    )
    video = gifs["throw"][frame]
    impulse = max(0, t - BLAST)
    kick = exp(-impulse * 11) if t >= BLAST else 0
    sc = 3.324 + 0.10 * max(0, dt) + 0.26 * kick
    ox = 540 - 236 * sc
    oy = 1070 - 187 * sc
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(0, 450, 1080, 1240))
    draw_img(cv, video, ox, oy, sc)
    if frame <= 15:
        v = ease(t, THROW - 0.266667, THROW)
        dst = [(x * sc + ox, y * sc + oy) for x, y in paper_corners(frame)]
        start = [(0, 450), (1080, 450), (1080, 1690), (0, 1690)]
        quad = [
            (x + (a - x) * v, y + (b - y) * v) for (x, y), (a, b) in zip(start, dst)
        ]
        cv.save()
        cv.concat(projection(quad))
        rectangle(0, 450, 1080, 1240, PAPER)
        exam(22.25)
        cv.restore()
    cv.restore()


def reaction(t):
    if 8.96 <= t < 10.16:
        # Start on the consoling hand and push into the stare.
        d = t - 8.96
        z = pop(d, 0, 0.16)
        w = (694 + 125 * d + 89 * ease(d, 0.59, 0.78)) * (0.75 + 0.25 * z)
        meme("shoulder", 0, 517 + 24 * d, 1142 + 32 * d, w, -4.2 + 2.9 * d)
    if 18.0 <= t < 19.4:
        d = t - 18.0
        frame = min(len(gifs["over"]) - 1, int(d / 0.07))
        reveal = t >= 18.6
        name = "over" if reveal else "long-story"
        width = (752 + 51 * d + 65 * pop(d, 0.6, 0.14)) * (0.8 + 0.2 * pop(d, 0, 0.14))
        height = width * gifs[name][frame].height() / 480
        meme(
            name,
            frame,
            540,
            698 + height / 2,
            width,
            2.2 - 2 * d - 1.9 * pop(d, 0.6, 0.15),
        )


def cut(t):
    cv.clear(skia.ColorBLACK)
    hits = [
        (0, 1.25),
        (0.63, 0.58),
        (2.7, 0.61),
        (4.2, 0.76),
        (5.7, 0.61),
        (7.2, 0.59),
        (8.7, 1.3),
        (8.97, 1),
        (10.2, 0.6),
        (11.7, 0.77),
        (13.2, 1.19),
        (14.4, 0.61),
        (15.6, 0.67),
        (16.8, 1.05),
        (18, 1.24),
        (18.6, 0.69),
        (19.4, 0.94),
        (20.4, 0.72),
        (21.73, 1.2),
        (BLAST, 2.06),
    ]
    shake = sum(a * exp(-14 * (t - at)) for at, a in hits if t >= at)
    cv.save()
    cv.translate(shake * 12 * sin(t * 120), shake * 10 * cos(t * 95))
    cv.translate(540, 1070)
    cv.scale(1 + shake * 0.033, 1 + shake * 0.033)
    cv.translate(-540, -1070)
    if t < THROW - 0.266667:
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(0, 450, 1080, 1240))
        rectangle(0, 450, 1080, 1240, PAPER)
        if t < 1.2:
            # The absurdity of the single mark should read on a phone.
            v = ease(t, 0.48, 0.71)
            cv.translate(958, 581)
            cv.scale(1 + 1.53 * v, 1 + 1.53 * v)
            cv.translate(-958 - 78 * v, -581 + 114 * v)
        exam(t)
        if t < 1.2:
            circle_ink(952, 578, 111, 44, ease(t, 0.63, 0.91))
        cv.restore()
        reaction(t)
        if 1.05 < t < 1.34:
            cv.drawRect(
                skia.Rect.MakeXYWH(0, 450, 1080, 1240),
                fill(PAPER, 1 - abs(t - 1.2) / 0.15),
            )
    else:
        finale(t)
    cv.restore()
    draw_img(cv, caption, 0, 263)


def draw(t):
    cut(t)
    return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)


def sheet(ts, file="out/test.jpg", w=324, n=4):
    h = round(w * 1920 / 1080)
    out = Image.new("RGB", (w * n, h * ((len(ts) + n - 1) // n)), (70, 70, 70))
    for i, t in enumerate(ts):
        f = Image.fromarray(draw(t)).convert("RGB").resize((w, h), Image.LANCZOS)
        out.paste(f, ((i % n) * w, (i // n) * h))
    out.save(file, quality=96)


surf = skia.Surface(W, HGT)
cv = surf.getCanvas()
if __name__ == "__main__":
    if "--render" not in sys.argv:
        sheet(
            [
                0.38,
                1.89,
                3.35,
                4.7,
                5.9,
                7.5,
                8.97,
                10.33,
                11.98,
                13.7,
                14.88,
                15.86,
                17.36,
                18.33,
                19.84,
                20.98,
                21.72,
                22.6,
                24.61,
                23.18,
            ]
        )
    else:
        p = subprocess.Popen(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgba",
                "-s",
                "1080x1920",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "fast",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "out/silent.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(round(DUR * FPS)):
            p.stdin.write(draw(i / FPS).tobytes())
            if i % 180 == 0:
                print(i, flush=True)
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg")
