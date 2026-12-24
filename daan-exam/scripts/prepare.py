#!/usr/bin/env python3
"""把老師上傳的考卷轉成可閱讀的圖片與文字。

用法：python3 prepare.py <工作資料夾> <檔案> [檔案…]
支援 doc docx odt rtf pdf jpg jpeg png webp heic。輸出：
  <工作資料夾>/source/pNN.png   逐頁圖片（150 dpi，照片會先轉正）
  <工作資料夾>/source/text.txt  文字層（掃描檔與照片沒有文字層）
  <工作資料夾>/source/media/    docx 內嵌的原始圖片
Word 方程式轉成圖片時可能整個消失，所以 docx 會另外直接讀出文字與方程式，寫在 text.txt。
"""
import pathlib, shutil, subprocess, sys, zipfile
import xml.etree.ElementTree as ET

WORD = {".doc", ".docx", ".odt", ".rtf"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp", ".tif", ".tiff"}


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"失敗：{' '.join(map(str, cmd))}\n{r.stdout[-800:]}{r.stderr[-800:]}")
    return r.stdout


def local(e):
    return e.tag.rsplit("}", 1)[-1]


def omml(e):
    """把 Word 方程式轉成接近 LaTeX 的一行文字。"""
    kids = {local(c): c for c in e}
    part = lambda k: omml(kids[k]) if k in kids else ""
    n = local(e)
    if n == "t":
        return e.text or ""
    if n == "f":
        return f"\\frac{{{part('num')}}}{{{part('den')}}}"
    if n == "sSup":
        return f"{{{part('e')}}}^{{{part('sup')}}}"
    if n == "sSub":
        return f"{{{part('e')}}}_{{{part('sub')}}}"
    if n == "sSubSup":
        return f"{{{part('e')}}}_{{{part('sub')}}}^{{{part('sup')}}}"
    if n == "rad":
        return f"\\sqrt[{part('deg')}]{{{part('e')}}}".replace("[]", "")
    if n == "bar":
        return f"\\overline{{{part('e')}}}"
    if n in ("d", "acc", "nary", "groupChr"):
        chars = {local(c): next(iter(c.attrib.values()), "") for c in e.iter() if local(c) in ("begChr", "endChr", "chr")}
        body = ",".join(omml(c) for c in e if local(c) == "e")
        if n == "d":
            return f"{chars.get('begChr', '(')}{body}{chars.get('endChr', ')')}"
        mark = chars.get("chr", "∫" if n == "nary" else "^")
        return f"[{mark}]_{{{part('sub')}}}^{{{part('sup')}}}{{{body}}}" if n == "nary" else f"[{mark}]{{{body}}}"
    if n == "m":
        return "[" + "; ".join(" & ".join(omml(c) for c in r if local(c) == "e") for r in e if local(r) == "mr") + "]"
    return "".join(omml(c) for c in e)


def read_docx(src, media):
    """依段落順序讀出 docx 的文字，方程式標成 ⟦…⟧，圖片標成 ⟦圖⟧。"""
    lines, count = [], {"方程式": 0, "圖片": 0, "OLE 物件（多為 MathType 方程式）": 0}

    def walk(e):
        n = local(e)
        if n == "oMath":
            count["方程式"] += 1
            return f"⟦{omml(e)}⟧"
        if n == "t":
            return e.text or ""
        if n == "tab":
            return "\t"
        if n == "br":
            return "\n"
        if n == "OLEObject":
            count["OLE 物件（多為 MathType 方程式）"] += 1
            return "⟦OLE⟧"
        if n in ("blip", "imagedata"):
            count["圖片"] += 1
            return "⟦圖⟧"
        if n == "Fallback":      # 與 Choice 重複的舊版內容
            return ""
        text = "".join(walk(c) for c in e)
        if n == "p":
            return text + "\n"
        if n == "tc":
            return text.strip().replace("\n", " / ") + " | "
        if n == "tr":
            return text + "\n"
        return text

    with zipfile.ZipFile(src) as z:
        for part in ["word/document.xml"] + sorted(x for x in z.namelist() if x.startswith(("word/header", "word/footer")) and x.endswith(".xml")):
            lines.append(walk(ET.fromstring(z.read(part))))
        for x in z.namelist():
            if x.startswith("word/media/"):
                media.mkdir(exist_ok=True)
                (media / pathlib.PurePosixPath(x).name).write_bytes(z.read(x))
    return "\n".join(lines), {k: v for k, v in count.items() if v}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1]) / "source"
    out.mkdir(parents=True, exist_ok=True)
    pages, texts = 0, []
    for name in sys.argv[2:]:
        src = pathlib.Path(name)
        if not src.exists():
            sys.exit(f"找不到檔案：{src}")
        ext = src.suffix.lower()
        if ext in WORD:
            if not shutil.which("soffice"):
                sys.exit("這個環境沒有 soffice，請老師把 Word 另存成 PDF 再上傳。")
            run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out, src])
            pdf = out / (src.stem + ".pdf")
            if ext == ".docx":
                body, count = read_docx(src, out / "media")
                texts.append(f"===== {src.name}（直接讀自 Word，⟦⟧ 內是方程式或圖片位置） =====\n{body}")
                if count:
                    print("！Word 內有 " + "、".join(f"{k} {v} 個" for k, v in count.items())
                          + "。轉成圖片後可能消失或變形，請逐一確認圖片上看得到，看不到就以 text.txt 為準。")
        elif ext == ".pdf":
            pdf = src
        elif ext in IMAGE:
            pages += 1
            target = out / f"p{pages:02d}.png"
            try:
                from PIL import Image, ImageOps
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
                im.thumbnail((2400, 2400))
                im.save(target)
            except ImportError:
                target = target.with_suffix(ext)
                shutil.copy(src, target)
            except Exception as e:
                sys.exit(f"無法讀取 {src.name}（{e}），請老師改用 JPG、PNG 或 PDF 上傳。")
            print(f"{target}  ← {src.name}")
            continue
        else:
            sys.exit(f"不支援 {ext}，請上傳 Word、PDF 或照片。")

        tmp = out / "_tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        # 掃描檔的頁面尺寸常常很大，固定長邊像素比固定 dpi 可靠
        run(["pdftoppm", "-png", "-scale-to", "2200", pdf, tmp / "p"])
        for i, f in enumerate(sorted(tmp.glob("p*.png")), 1):
            pages += 1
            target = out / f"p{pages:02d}.png"
            f.replace(target)
            print(f"{target}  ← {src.name} 第 {i} 頁")
        shutil.rmtree(tmp)
        text = run(["pdftotext", "-layout", pdf, "-"]).strip()
        if text and ext != ".docx":
            texts.append(f"===== {src.name} =====\n{text}")
    (out / "text.txt").write_text("\n\n".join(texts), encoding="utf-8")
    print(f"共 {pages} 頁；文字層：{'有（text.txt）' if texts else '沒有，只能看圖判讀'}")


if __name__ == "__main__":
    main()
