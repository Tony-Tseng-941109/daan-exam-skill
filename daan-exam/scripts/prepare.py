#!/usr/bin/env python3
"""把老師上傳的考卷轉成可閱讀的圖片與文字。

用法：python3 prepare.py <工作資料夾> <檔案> [檔案…]
支援 doc docx odt rtf pdf jpg jpeg png webp heic。輸出：
  <工作資料夾>/source/pNN.png   逐頁圖片（150 dpi，照片會先轉正）
  <工作資料夾>/source/text.txt  文字層（掃描檔與照片沒有文字層）
  <工作資料夾>/source/media/    docx 內嵌的原始圖片
Word 方程式（含舊式的 EQ 功能變數）轉成圖片時可能整個消失，所以 docx 會另外直接讀出文字、方程式、
插入符號和上下標，寫在 text.txt。build.py 會拿裡面的分數和根號核對題目卷。
"""
import pathlib, re, shutil, subprocess, sys, zipfile
import unicodedata
import xml.etree.ElementTree as ET

WORD = {".doc", ".docx", ".odt", ".rtf"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp", ".tif", ".tiff"}


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"失敗：{' '.join(map(str, cmd))}\n{r.stdout[-800:]}{r.stderr[-800:]}")
    return r.stdout


# Symbol 字型的字碼對應
SYMBOL = {**dict(zip(range(0x41, 0x5B), "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ")), **dict(zip(range(0x61, 0x7B), "αβχδεφγηιϕκλμνοπθρστυϖωξψζ")),
          0x2D: "−", 0x5E: "⊥", 0xA3: "≤", 0xA5: "∞", 0xAE: "→", 0xB0: "°", 0xB1: "±", 0xB3: "≥", 0xB4: "×", 0xB6: "∂", 0xB7: "·",
          0xB8: "÷", 0xB9: "≠", 0xBB: "≈", 0xD0: "∠", 0xD1: "∇", 0xD6: "√", 0xD7: "·", 0xDE: "⇒", 0xE5: "∑", 0xF2: "∫"}

BOXES = {"wingdings": {0x6C: "●", 0x6E: "■", 0x6F: "□", 0x71: "□", 0xA8: "□", 0xFC: "✓", 0xFD: "☒", 0xFE: "☑"},
         "wingdings 2": {0x50: "✓", 0x52: "☑", 0x54: "☒", 0xA2: "■", 0xA3: "□"}}


def symbol(code):
    return SYMBOL.get(code & 0xFF, chr(code & 0xFF) if 0x20 <= code & 0xFF < 0x7F else "⟦符號？⟧")


def plain(s):
    """數學斜體字母換回一般字母，Symbol 字型的私用字碼換成對應符號。"""
    out = ""
    for c in s:
        n = ord(c)
        if 0x1D400 <= n <= 0x1D7FF:
            c = unicodedata.normalize("NFKC", c)
        elif 0xF020 <= n <= 0xF0FF:
            c = symbol(n)
        out += c
    return out


def eq_field(s):
    """把 Word 的 EQ 功能變數（\\F 分數、\\R 根號、\\S 上下標、\\X 框線、\\B 括號…）轉成接近 LaTeX 的文字。"""
    out, i = "", 0
    while i < len(s):
        if s[i] == "⟦":                                  # 裡層已經轉好
            j = s.find("⟧", i)
            out, i = out + s[i + 1:j], j + 1
            continue
        m = re.match(r"\\([a-zA-Z])((?:\s*\\(?:[a-zA-Z]+\d*|[^\w\s,;]))*)\s*\(", s[i:])
        if not m:
            if s[i] == "\\" and i + 1 < len(s) and not s[i + 1].isalnum():
                i += 1                                   # \, \( 是文字
            out, i = out + s[i], i + 1
            continue
        args, cur, depth, i = [], "", 1, i + m.end()
        while i < len(s):
            c = s[i]
            if c == "⟦":
                j = s.find("⟧", i) + 1
                cur, i = cur + s[i:j], j
                continue
            if c == "\\" and i + 1 < len(s) and not s[i + 1].isalnum():
                cur, i = cur + s[i:i + 2], i + 2
                continue
            depth += (c == "(") - (c == ")")
            i += 1
            if not depth:
                break
            if c in ",;" and depth == 1:
                args.append(cur)
                cur = ""
            else:
                cur += c
        args = [eq_field(a).strip() for a in args + [cur]]
        k, opt = m[1].upper(), m[2].upper()
        if k == "F" and len(args) == 2:
            out += f"\\frac{{{args[0]}}}{{{args[1]}}}"
        elif k == "R":
            out += f"\\sqrt[{args[0]}]{{{args[-1]}}}" if len(args) > 1 and args[0] else f"\\sqrt{{{args[-1]}}}"
        elif k == "S":
            out += ("_" if "\\DO" in opt else "^") + f"{{{args[0]}}}" if len(args) == 1 else f"^{{{args[0]}}}_{{{args[-1]}}}"
        elif k == "X" and "\\TO" in opt:
            out += f"\\overline{{{args[0]}}}"
        elif k == "B":
            out += "(" + ",".join(args) + ")"
        elif k == "I" and len(args) == 3:
            out += f"∫_{{{args[0]}}}^{{{args[1]}}}{{{args[2]}}}"
        elif k == "A":
            out += "[" + "; ".join(args) + "]"
        else:
            out += ",".join(args)
    return out.strip()


def fields(s, count):
    """處理功能變數：\x01 開始、\x02 結果開始、\x03 結束。EQ 轉成式子，其他留顯示結果。"""
    def one(m):
        code, result = m[1].strip(), m[2] or ""
        if re.match(r"EQ\b", code, re.I):
            count["EQ 功能變數公式"] += 1 - code.count("⟦")       # 裡層的併入外層，只算一個
            return f"⟦{eq_field(code[2:].strip())}⟧"
        return result or re.sub(r"^QUOTE\s*|\"", "", code) if code.upper().startswith("QUOTE") else result
    n = 1
    while n:
        s, n = re.subn("\x01([^\x01-\x03]*)(?:\x02([^\x01-\x03]*))?\x03", one, s)
    return re.sub("[\x01-\x03]", "", s)


def local(e):
    return e.tag.rsplit("}", 1)[-1]


def omml(e):
    """把 Word 方程式轉成接近 LaTeX 的一行文字。"""
    kids = {local(c): c for c in e}
    part = lambda k: omml(kids[k]) if k in kids else ""
    n = local(e)
    if n == "t":
        return plain(e.text or "")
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
    lines, count = [], {"方程式": 0, "EQ 功能變數公式": 0, "圖片": 0, "OLE 物件（多為 MathType 方程式）": 0}

    attr = lambda e, k: next((v for a, v in e.attrib.items() if a.rsplit("}", 1)[-1] == k), "")

    def walk(e):
        n = local(e)
        if n == "oMath":
            count["方程式"] += 1
            return f"⟦{omml(e)}⟧"
        if n == "t":
            return plain(e.text or "")
        if n == "instrText":
            return plain(e.text or "")
        if n == "fldChar":
            return {"begin": "\x01", "separate": "\x02", "end": "\x03"}.get(attr(e, "fldCharType"), "")
        if n == "fldSimple":
            return "\x01" + attr(e, "instr") + "\x02" + "".join(walk(c) for c in e) + "\x03"
        if n == "sym":
            code = int(attr(e, "char") or "0", 16)
            font = attr(e, "font").lower()
            return symbol(code) if "symbol" in font else BOXES.get(font, {}).get(code & 0xFF, "⟦符號？⟧")
        if n == "r":
            text = "".join(walk(c) for c in e)
            up = next((attr(v, "val") for p in e if local(p) == "rPr" for v in p if local(v) == "vertAlign"), "")
            mark = {"superscript": "^", "subscript": "_"}.get(up)
            return f"{mark}{{{text}}}" if mark and text.strip() and not re.search("[\x01-\x03⟦]", text) else text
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
            text = fields(walk(ET.fromstring(z.read(part))), count)
            lines.append(re.sub(r"([\^_])\{([^{}]*)\}(?:\1\{([^{}]*)\})+", lambda m: m[1] + "{" + re.sub(r"\}[\^_]\{", "", m[0][2:-1]) + "}", text))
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
                math = [l.strip() for l in body.split("\n") if re.search(r"⟦[^⟧]*\\(?:frac|sqrt)|⟦符號", l)]
                if math:
                    print("有分數、根號或讀不出的符號的地方（抄題時逐一核對）：\n" + "\n".join("  " + l[:160] for l in math))
            else:
                print(f"！{ext} 檔的公式無法直接讀出，轉成圖片時可能消失。題目讀起來像少了式子時，請老師另存成 PDF 再上傳。")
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
