#!/usr/bin/env python3
"""找出圖上的文字壓到線、元件或其他文字的地方。

用法：python3 overlap.py exam_Q.pdf [放大圖輸出資料夾]

用 pdftocairo 把每頁轉成向量，直接比對字的外框和線條的位置。白底標籤會蓋住下面的線，不算壓線；
分數線、底線是文字的一部分，也不算。build.py 會自動執行，並把有問題的地方放大存成 preview/exam_Q_overlap-N.png。
"""
import math, pathlib, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

CELL = 6
HIT, TIGHT = .15, 1.1     # 線的邊緣和字的距離（pt）：小於 HIT 是壓到，小於 TIGHT 是太近
SIDE = 2.5                # 選項編號和左邊那張圖的字相距小於這個距離（pt）是太近
NEAR = 1.6                # 兩個標籤上下相距小於這個距離（pt）是太近


def flatten_path(d):
    """SVG 路徑（pdftocairo 只輸出 M L C Z 絕對座標）轉成線段。"""
    segs, p, start = [], (0, 0), (0, 0)
    for c, args in re.findall(r"([MLCHVZ])([^MLCHVZ]*)", d):
        n = [float(x) for x in re.findall(r"-?[\d.]+(?:e-?\d+)?", args)]
        if c == "M":
            p = start = (n[0], n[1])
            n, c = n[2:], "L"
        if c == "L":
            for i in range(0, len(n), 2):
                segs.append((p, (n[i], n[i + 1])))
                p = (n[i], n[i + 1])
        elif c == "H":
            segs.append((p, (n[-1], p[1])))
            p = (n[-1], p[1])
        elif c == "V":
            segs.append((p, (p[0], n[-1])))
            p = (p[0], n[-1])
        elif c == "C":
            for i in range(0, len(n), 6):
                a, b, e = n[i:i + 2], n[i + 2:i + 4], n[i + 4:i + 6]
                q = p
                for k in range(1, 7):
                    t = k / 6
                    u = 1 - t
                    r = tuple(u**3 * p[j] + 3 * u * u * t * a[j] + 3 * u * t * t * b[j] + t**3 * e[j] for j in (0, 1))
                    segs.append((q, r))
                    q = r
                p = tuple(e)
        elif c == "Z":
            if p != start:
                segs.append((p, start))
            p = start
    return segs


def matrix(s):
    m = re.match(r"matrix\((.*)\)", s or "")
    return [float(x) for x in re.split(r"[ ,]+", m[1].strip())] if m else [1, 0, 0, 1, 0, 0]


def mul(a, b):
    return [a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5]]


def move(segs, m):
    f = lambda p: (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])
    return [(f(a), f(b)) for a, b in segs]


def bbox(segs):
    xs = [p[0] for s in segs for p in s]
    ys = [p[1] for s in segs for p in s]
    return min(xs), min(ys), max(xs), max(ys)


def hit(b, c, g=0):
    return b[0] <= c[2] + g and c[0] <= b[2] + g and b[1] <= c[3] + g and c[1] <= b[3] + g


def pdist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = dx * dx + dy * dy
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)) if l else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def sdist(s, t):
    (a, b), (c, d) = s, t
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0:
        return 0
    return min(pdist(a, c, d), pdist(b, c, d), pdist(c, a, b), pdist(d, a, b))


def light(color):
    """顏色淺到像底色（白色或淡色填色）。"""
    v = [float(x) for x in re.findall(r"([\d.]+)%", color)]
    return len(v) >= 3 and min(v[:3]) > 60


def inside(p, segs):
    n = 0
    for a, b in segs:
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            n += 1
    return n % 2 == 1


def read(svg):
    """回傳 (字, 線與色塊)。字：外框線段；線：(線段, 半寬)。"""
    root = ET.fromstring(svg)
    tag = lambda e: e.tag.split("}")[-1]
    shapes = {}
    for e in root.iter():
        if e.get("id", "").startswith("glyph"):
            shapes[e.get("id")] = [s for p in e.iter() if tag(p) == "path" for s in flatten_path(p.get("d", ""))]
    glyphs, marks = [], []

    def walk(e, m, ink):
        nonlocal marks
        if tag(e) in ("defs", "clipPath", "mask", "symbol"):
            return
        m = mul(m, matrix(e.get("transform")))
        ink = e.get("fill") or (re.search(r"fill:([^;]+)", e.get("style", "")) or [0, ink])[1]
        if tag(e) == "use":
            ref = next((v for k, v in e.attrib.items() if k.endswith("href")), "")[1:]
            if shapes.get(ref):
                s = move(shapes[ref], mul(m, [1, 0, 0, 1, float(e.get("x", 0)), float(e.get("y", 0))]))
                glyphs.append((s, bbox(s), float(e.get("y", 0)), light(ink)))
        elif tag(e) == "path":
            style = dict(x.split(":", 1) for x in e.get("style", "").replace(" ", "").split(";") if ":" in x)
            get = lambda k, d: e.get(k) or style.get(k) or d
            s = move(flatten_path(e.get("d", "")), m)
            if not s:
                return
            b = bbox(s)
            fill, stroke = get("fill", "black"), get("stroke", "none")
            if fill != "none":
                if light(fill):       # 白底或淡色底會蓋住先畫的線
                    marks = [x for x in marks if not (b[0] <= x[2][0] and b[1] <= x[2][1] and b[2] >= x[2][2] and b[3] >= x[2][3])]
                    whites.append((b, len(marks)))
                elif min(b[2] - b[0], b[3] - b[1]) > 1.2:
                    marks.append((s, 0, b, True))
            # 分數線、根號線、底線、表格線直接畫在頁面座標（原點在紙張左上 1 吋），圖的線有自己的原點
            rule = len(s) == 1 and abs(m[4] - 72) < .3 and abs(m[5] - 72) < .3
            if stroke != "none" and not light(stroke) and not rule:
                w = float(get("stroke-width", "1")) * math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) / 2
                marks.append((s, w, b, False))
        for c in e:
            walk(c, m, ink)

    whites = []
    walk(root, [1, 0, 0, 1, 0, 0], "black")
    return glyphs, marks, whites


def page(svg):
    glyphs, marks, whites = read(svg)
    grid = {}
    cells = lambda b, g: ((x, y) for x in range(int((b[0] - g) // CELL), int((b[2] + g) // CELL) + 1) for y in range(int((b[1] - g) // CELL), int((b[3] + g) // CELL) + 1))
    for i, (segs, w, b, solid) in enumerate(marks):
        for s in segs:
            for c in cells(bbox([s]), w + TIGHT):
                grid.setdefault(c, []).append((i, s, w))
    out = []
    rings = [b for _, _, b, _ in marks if 8 < b[2] - b[0] < 45 and abs((b[2] - b[0]) - (b[3] - b[1])) < 1]
    for segs, b, _, pale in glyphs:
        # 深色底的白字，以及圓圈正中央的字（電表、圈號），本來就會和圖形重疊
        if pale or any(math.dist(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)) < 2 for c in rings):
            continue
        near = {id(s): (i, s, w) for c in cells(b, 0) for i, s, w in grid.get(c, [])}.values()
        covered = [k for wb, k in whites if wb[0] <= b[0] + .5 and wb[1] <= b[1] + .5 and wb[2] >= b[2] - .5 and wb[3] >= b[3] - .5]
        near = [x for x in near if hit(b, bbox([x[1]]), x[2] + TIGHT) and not any(x[0] < k for k in covered)]
        gap = min((sdist(s, t) - w for i, t, w in near for s in segs), default=9)
        if any(solid and hit(b, mb) and min(mb[2] - mb[0], mb[3] - mb[1]) < 30 and inside(segs[0][0], ms) for ms, _, mb, solid in marks):
            gap = 0
        if gap < TIGHT:
            out.append((b, gap < HIT))
    # 圖上兩個不同的標籤太近。連續輸出、位置相接的字是同一個標籤
    label, k = [], 0
    for i, (_, b, y, _) in enumerate(glyphs):
        if i:
            p, py = glyphs[i - 1][1], glyphs[i - 1][2]
            k += not (abs(y - py) <= 6.5 and -8 < b[0] - p[2] < 4.5)
        label.append(k)
    lines = [m[2] for m in marks]
    boxes = {}
    for (_, b, _, _), k in zip(glyphs, label):
        o = boxes.get(k, b)
        boxes[k] = (min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]))
    # 單獨一個字（電壓值旁的 + −、接腳名稱）本來就靠得近，不算
    tags = [b for k, b in boxes.items() if label.count(k) > 1 and b[2] - b[0] < 110 and any(hit(b, m, 14) for m in lines)]
    for i, a in enumerate(tags):
        for b in tags[i + 1:]:
            if min(a[2], b[2]) - max(a[0], b[0]) > 3 and 0 <= max(a[1], b[1]) - min(a[3], b[3]) < NEAR:
                out += [(a, False), (b, False)]
    # 字和字重疊：外框互相穿過。≠、⟹ 這類符號由同一行相鄰的兩個字疊成，不算
    order = sorted(range(len(glyphs)), key=lambda i: glyphs[i][1][0])
    for n, i in enumerate(order):
        a, ab, ay, _ = glyphs[i]
        for j in order[n + 1:]:
            c, cb, cy, _ = glyphs[j]
            if cb[0] > ab[2]:
                break
            if abs(ay - cy) < .01 and abs(i - j) == 1:
                continue
            if hit(ab, cb) and min(ab[2], cb[2]) - max(ab[0], cb[0]) > .6 and min(ab[3], cb[3]) - max(ab[1], cb[1]) > .6:
                if any(sdist(s, t) == 0 for s in a if hit(bbox([s]), cb) for t in c if hit(bbox([t]), bbox([s]))):
                    out += [(ab, True), (cb, True)]
    # 相近的合成一處
    spots = []
    for b, bad in out:
        for k in spots:
            if hit(k, b, 12):
                k[:] = [min(k[0], b[0]), min(k[1], b[1]), max(k[2], b[2]), max(k[3], b[3]), k[4] or bad]
                break
        else:
            spots.append([*b, bad])
    return spots


def crowded(pdf, p):
    """選項編號 (B) 的左邊或上下緊貼著別的字，通常是左邊那張圖的座標軸標籤伸過來。"""
    raw = subprocess.run(["pdftotext", "-bbox", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    words = [(*map(float, m.groups()[:4]), m[5]) for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', raw)]
    out = []
    for a in words:
        if not re.fullmatch(r"\([B-D]\)", a[4]):
            continue
        for b in words:
            if b is not a and len(b[4]) < 9 and (b[0] + b[2]) / 2 < a[2] and hit(a[:4], b[:4], SIDE) and not re.fullmatch(r"\([A-H]\)", b[4]):
                out.append((min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), False))
                break
    return out


def find(pdf, out=None):
    """回傳 [(頁, 附近的字, 放大圖, 位置, 是否壓到)]，沒壓到的是太近。"""
    pdf = pathlib.Path(pdf)
    n = int(re.search(r"Pages:\s*(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, errors="replace").stdout)[1])
    res = []
    with tempfile.TemporaryDirectory() as t:
        for p in range(1, n + 1):
            f = pathlib.Path(t) / f"{p}.svg"
            subprocess.run(["pdftocairo", "-svg", "-f", str(p), "-l", str(p), str(pdf), str(f)], check=True)
            for x0, y0, x1, y1, bad in page(f.read_text(encoding="utf-8")) + crowded(pdf, p):
                box = ["-f", str(p), "-l", str(p)]
                r = ["-x", str(max(0, int(x0 - 3))), "-y", str(max(0, int(y0 - 2))), "-W", str(int(x1 - x0 + 6)), "-H", str(int(y1 - y0 + 4))]
                word = " ".join(subprocess.run(["pdftotext", "-enc", "UTF-8", *box, *r, str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace").split())
                shot = None
                if out:
                    shot = pathlib.Path(out) / f"{pdf.stem}_overlap-{len(res) + 1}"
                    z = 220 / 72
                    subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", *box, "-x", str(max(0, int((x0 - 70) * z))), "-y", str(max(0, int((y0 - 55) * z))),
                                    "-W", str(int((x1 - x0 + 140) * z)), "-H", str(int((y1 - y0 + 110) * z)), str(pdf), str(shot)], check=True)
                    shot = shot.with_suffix(".png")
                res.append((p, word[:20], shot, (round(x0), round(y0)), bad))
    return res


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p, word, shot, at, bad in find(*sys.argv[1:3]):
        print("壓到" if bad else "太近", f"第 {p} 頁 {at}「{word}」", shot or "")
