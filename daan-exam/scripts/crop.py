#!/usr/bin/env python3
"""裁切放大圖片，用來讀小字、公式和電路圖，或把原稿與成品並排比對。

用法：
  python3 crop.py out.png 圖.png x0 y0 x1 y1                裁一塊並放大
  python3 crop.py out.png 圖A.png x0 y0 x1 y1 圖B.png x0 y0 x1 y1   左右並排
  python3 crop.py --strips 資料夾 圖.png 欄數 列數           切成有重疊的放大區塊，用來逐區重讀
座標是佔整頁寬高的比例（0 到 1，左上為原點）。
"""
import sys
from PIL import Image

Image.MAX_IMAGE_PIXELS = None   # 高解析度掃描檔會超過預設上限


def cut(path, box, width=1000):
    im = Image.open(path).convert("RGB")
    x0, y0, x1, y1 = map(float, box)
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        sys.exit("座標要是 0 到 1 的比例，而且 x0<x1、y0<y1")
    im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    return im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)


a = sys.argv[1:]
if a[:1] == ["--strips"] and len(a) == 5:
    import pathlib
    out, src, cols, rows = pathlib.Path(a[1]), a[2], int(a[3]), int(a[4])
    out.mkdir(parents=True, exist_ok=True)
    for c in range(cols):
        for r in range(rows):
            box = (max(0, c / cols - .03), max(0, r / rows - .03), min(1, (c + 1) / cols + .03), min(1, (r + 1) / rows + .03))
            f = out / f"{pathlib.Path(src).stem}_{c + 1}{r + 1}.png"
            cut(src, box, 1200).save(f)
            print(f)
    sys.exit()
if len(a) not in (6, 11):
    sys.exit(__doc__)
parts = [cut(a[i], a[i + 1:i + 5]) for i in range(1, len(a), 5)]
w = sum(p.width for p in parts) + 20 * (len(parts) - 1)
sheet = Image.new("RGB", (w, max(p.height for p in parts)), "red")
x = 0
for p in parts:
    sheet.paste(p, (x, 0))
    x += p.width + 20
sheet.save(a[0])
print(a[0], sheet.size)
