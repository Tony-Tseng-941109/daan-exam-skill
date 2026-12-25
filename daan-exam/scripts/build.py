#!/usr/bin/env python3
"""編譯考卷、檢查常見問題、輸出預覽圖與交付檔。

用法：
  python3 build.py exam_Q.tex                編譯並檢查，預覽圖在 preview/
  python3 build.py exam_S.tex --deliver DIR  檢查通過後，把 PDF 和 .tex 放進 DIR
exam_Q.tex 是題目卷，exam_S.tex 是詳解，exam_A.tex 是 sheet.py 產生的空白答案紙。範本與套件檔會自動複製到同一個資料夾，每次都用標準版覆蓋。
題目卷要有通過比對的 recheck.txt（見 verify.py）才能 --deliver。
"""
import argparse, datetime, hashlib, pathlib, re, shutil, subprocess, sys, zipfile

import overlap
import sheet
import verify

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets" / "tex"
CLS_SHA = "3db33b2e770a09b790fb7cdac0127faca53fee1702b2e07ba231bdc6482a60f4"   # daanexam.cls 的指紋，用來確認範本沒有被改寫
VARS = ["ExamYear", "ExamSemester", "ExamTurn", "ExamSubject", "ExamClasses", "nExamClasses", "ExamSubmit"]
SUBMIT = {"paper", "card", "sheet", "card+sheet", "exam+card", "exam+sheet"}


def braces(text, start):
    """回傳從 text[start]=='{' 開始的大括號內容。"""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{" and text[i - 1] != "\\":
            depth += 1
        elif text[i] == "}" and text[i - 1] != "\\":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
    return ""


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def variables(t):
    out = {}
    for v in VARS:
        m = re.search(r"\\renewcommand\{?\\" + v + r"\}?\s*\{", t)
        out[v] = braces(t, m.end() - 1).strip() if m else ""
    return out


def lint(raw, is_q, is_a=False):
    """回傳 (必修, 提醒)。"""
    bad, warn = [], []
    t = strip_comments(raw)
    v = variables(t)
    for k in ("ExamYear", "ExamSemester", "ExamTurn", "ExamSubject"):
        if not v[k]:
            bad.append(f"還沒設定 \\{k}")
    if not v["ExamClasses"] and not v["nExamClasses"]:
        bad.append("適用班級與不適用班級都沒填")
    if v["ExamClasses"] and v["nExamClasses"]:
        bad.append("適用班級與不適用班級只能擇一填寫，另一欄要留空")
    if "\\hspace" in v["ExamClasses"] + v["nExamClasses"]:
        bad.append("班級裡不要加 \\hspace，頁首會自動左右填滿；沒用到的那一欄留空")
    if v["ExamSubmit"] and v["ExamSubmit"] not in SUBMIT:
        bad.append(f"\\ExamSubmit 只能是 {sorted(SUBMIT)}")
    if is_q and re.search(r"\\documentclass\[[^\]]*answer", t):
        bad.append("題目卷用到了 answer 選項")
    if not is_q and not is_a and not re.search(r"\\documentclass\[[^\]]*answer", t):
        bad.append("詳解沒有加 answer 選項")
    body = t.split(r"\begin{document}", 1)[-1]
    if is_q and re.search(r"【答案|詳解|原稿有誤", body):
        bad.append("題目卷正文出現「答案／詳解／原稿有誤」")

    for x in re.findall(r"%\s*(\[(?:已更正|老師同意|待確認|原稿疑誤|答案存疑)\].*)", raw):
        if not re.search(r"\d+\s*(?:\.|題|格|頁|\()|大題|全卷|卷頭|卷末|頁首|標題|說明", x):
            bad.append(f"註記沒有寫是哪一題，請補上題號，例如「選擇第 7 題」：{x[:40]}")

    m = re.search(r"\\renewcommand\{?\\sblank\}?\s*\{(?:\\par)?\s*\\vspace\{(\d+)", t)
    if is_q and m and int(m[1]) < 10:
        warn.append(f"\\sblank 基本值只有 {m[1]}pt，題目會擠在一起、左右欄疏密不同，改回 12pt，要省空間就先減 \\vblank")
    if is_q:
        fill = re.sub(r"\\begin\{enumerate\}\[.*?\](?=\s)", "", body)
        if re.search(r"\\underline\{\s*\\hspace|(?<!_)_{4,}", fill) and "[免格號]" not in raw:
            bad.append("有答案線沒有格號，請改用 \\blank{1}、\\blank{2}…連續編號（答案另寫在答案紙、以題號對應的考卷，加註 % [免格號]）")
        if re.search(r"\\(?:newpage|pagebreak|clearpage|columnbreak)", body):
            warn.append("用了強制換頁或換欄，確認不是為了湊版面，並看前一頁或前一欄下方有沒有空白")
        m = re.search(r"%\s*\[原稿頁數\]\s*收到\s*(\d+)\s*，\s*標示\s*(\d+|無)(.*)", raw)
        if not m:
            bad.append("沒有填寫「% [原稿頁數] 收到 2，標示 3」，原稿沒印總頁數時標示寫「無」")
        elif m[2] != "無" and int(m[1]) < int(m[2]):
            if "老師確認：題目完整" in m[3]:
                pass
            elif "老師確認：先做部分" not in m[3]:
                bad.append(f"原稿標示 {m[2]} 頁，只收到 {m[1]} 頁。先問老師，再於同一行註明「老師確認：題目完整」或「老師確認：先做部分」")
            elif "試題結束" in body:
                bad.append("題目還沒收齊，不能放【試題結束】")

    # 選項是座標圖時，四張要用相同外框才會對齊
    flat_t = strip_comments(raw)
    for m in re.finditer(r"\\(?:auto)?options\s*(?:\{\d\}\s*)?(?=\{)", flat_t):
        figs, j = [], m.end()
        for _ in range(4):
            j = flat_t.find("{", j)
            if j < 0:
                break
            figs.append(braces(flat_t, j))
            j += len(figs[-1]) + 2
        if len(figs) == 4 and all(r"\begin{tikzpicture}" in x and "->" in x for x in figs):
            box = {re.sub(r"\s", "", (re.search(r"\\useasboundingbox([^;]*);", x) or [0, "無"])[1]) for x in figs}
            line = flat_t[:m.start()].count("\n") + 1
            if len(box) > 1 or "無" in box:
                warn.append(f"第 {line} 行的四張選項圖要用相同的 \\useasboundingbox，座標軸才會對齊，見 circuits.md 第 8 節")
            if not all("current bounding box.center" in x for x in figs):
                warn.append(f"第 {line} 行的選項圖要加 baseline=(current bounding box.center)，編號才會在圖的旁邊")
    n = [str(i) for i, l in enumerate(flat_t.split("\n"), 1) if re.search(r"\+\+?\(\s*-?[\d.]+\s*,\s*0(?:\.0*)?\s*\)\s*node\s*\[(?![^\]]*rotate)[^\]]*\btlground\b", l)]
    if n:
        bad.append(f"接地符號直接黏在橫線末端，先往下畫一小段再接地，例如 -- ++(0, -0.3) node[tlground] {{}}：第 {', '.join(n)} 行")

    hop = [str(i) for i, l in enumerate(flat_t.split("\n"), 1) for m in re.finditer(r"arc\s*(?:\[\s*start angle\s*=\s*(-?\d+)\s*,\s*end angle\s*=\s*(-?\d+)\s*,\s*radius\s*=\s*([\d.]+)|\(\s*(-?\d+)\s*:\s*(-?\d+)\s*:\s*([\d.]+))", l)
           if abs(int(m[1] or m[4]) - int(m[2] or m[5])) == 180 and float(m[3] or m[6]) < .12 and "\\coil" not in l]
    if hop:
        warn.append(f"半圓的半徑太小，跨線會看成直接交叉，用 radius=0.15：第 {', '.join(dict.fromkeys(hop))} 行")
    if is_q:
        warn += [f"{x}，確認是不是原稿漏字或寫法不一致，加註 % [原稿疑誤] 並告訴老師" for x in odd_option(raw)]

    rules = [
        (r"\\underline\{[^{}]*[\u4e00-\u9fff]", "中文底線請用 \\uline，不用 \\underline"),
        (r"to\[battery(?!1)", "直流電源請用 battery1"),
        (r"to\[sV(?![^\]]*fill)", "交流電源少了 fill=cyan!20"),
        (r"\\vec\b|\\overrightarrow", "向量請用 \\vect{}，下標寫在外面"),
        (r"[\u4e00-\u9fff][?,;:](?!\d)", "中文句子出現半形標點"),
        (r"(?<![\w$\\{.])\d+(?:\.\d+)?\s?(?:k|M|m|\\mu|μ)?(?:V|A|W|Hz|F|H|Ω|VA|VAR|rpm)(?![\w}])", "數值與單位可能沒放進數學環境"),
    ]
    rules.append((r"[A-Za-z]_[a-zA-Z]\((?:\\text\{)?(?:rms|dc|ac|av|max|min|p-p|on|off|sat)", "括號內的說明也是下標，寫成 $V_{r(\\text{rms})}$"))
    rules.append((r"(?:公斤|公克|千克|仟克|牛頓|達因|瓦|伏|安|庫侖|磅)\s*(?:[－—–―−]|\$-\$)\s*[\u4e00-\u9fff]", "單位中間的橫線用短的「-」，例如「公斤-米」，長的會看成「一」"))
    if not is_q:
        rules.append((r"\\mathbf\{", "粗體答案請用 \\boldsymbol{}，\\mathbf 會漏掉 π、根號，也會讓 x 變直立"))
    lines = strip_comments(raw).split("\n")
    for pat, msg in rules:
        hit = [str(i) for i, l in enumerate(lines, 1) if re.search(pat, l) and not l.lstrip().startswith("\\renewcommand")]
        if hit:
            warn.append(f"{msg}：第 {', '.join(hit[:8])} 行")
    return bad, warn


def odd_option(raw):
    """四個選項只有一個開頭不同，例如三個都是「若…」，只有 (D) 沒有。已經加註的題目不列。"""
    out, tags = [], " ".join(re.findall(r"%\s*\[(?:原稿疑誤|老師同意|已更正|待確認)\](.*)", raw))
    for title, qs in verify.from_tex(raw):
        name = verify.head(title)[0]
        for n, v in qs.items():
            opts = [verify.norm(o) for o in v[1]]
            if len(opts) < 4 or min(map(len, opts)) < 6:
                continue
            first = [o[0] for o in opts]
            top = max(first, key=first.count)
            if first.count(top) == len(opts) - 1 and "\u4e00" <= top <= "\u9fff":
                k = next(i for i, c in enumerate(first) if c != top)
                # 拿掉開頭那個字後，後面的寫法要相同，才是漏字；敘述本來就不同的不算
                rest = [o[1:3] for i, o in enumerate(opts) if i != k]
                kind = re.sub(r"^[一二三四五六七八九十]+、", "", name)[:2]
                if opts[k][:2] in rest and not re.search(rf"{kind}[^\[]*第\s*{n}\s*題", tags):
                    out.append(f"{name}第 {n} 題只有 ({'ABCDEFGH'[k]}) 開頭沒有「{top}」")
    return out


def solution_items(raw_s):
    """詳解逐題的文字：[(大題名稱, 題號, 內容)]。"""
    body = strip_comments(raw_s).split(r"\begin{document}", 1)[-1]
    out = []
    for p in re.split(r"\\subsection\*\s*(?=\{)", body)[1:]:
        name, text, n = verify.head(braces(p, 0))[0], p.split(r"\subsubsection", 1), 0
        for c in re.split(r"(\\setcounter\{enumi\}\{\d+\}|\\item(?![a-zA-Z])(?!\s*\[))", sheet.flatten(text[-1])):
            m = re.match(r"\\setcounter\{enumi\}\{(\d+)\}", c)
            if m:
                n = int(m[1])
            elif c == r"\item":
                n += 1
            elif n:
                out.append((name, n, c))
    return out


def untold(raw_s, raw_q):
    """老師同意改過、詳解卻沒有說明原稿內容的題目。"""
    items, out = solution_items(raw_s), []
    for tag in re.findall(r"%\s*\[老師同意\](.*)", raw_q):
        for title, qs in verify.from_tex(raw_q):
            name = verify.head(title)[0]
            if re.sub(r"^[一二三四五六七八九十]+、", "", name)[:2] not in tag:
                continue
            m = re.search(r"第\s*([\d、～~-]+)\s*題", tag)
            g = re.search(r"第\s*([\d、～~-]+)\s*格", tag)
            nums = {int(x) for x in re.findall(r"\d+", m[1])} if m else {k for k, v in qs.items() if g and any(f"blank{{{x}}}" in v[0] for x in re.findall(r"\d+", g[1]))}
            for k in sorted(nums):
                text = [c for a, n, c in items if a == name and n == k]
                if text and not any("原稿" in c or "原題" in c for c in text):
                    out.append(f"{name}第 {k} 題")
    return list(dict.fromkeys(out))


def renamed(raw_s, raw_q):
    """同一個外文名詞，詳解和題目卷的譯名不同。"""
    names = lambda t: {(a, b) for a, b in re.findall(r"([A-Za-z]{3,})\s*[（(]([\u4e00-\u9fff]{2,8})[)）]", strip_comments(t))}
    q = names(raw_q)
    return [f"{a}：題目卷「{c}」、詳解「{b}」" for a, b in sorted(names(raw_s) - q) for x, c in sorted(q) if x == a and (a, b) not in q]


def unexplained(raw_s, raw_q):
    """詳解的選擇題裡，哪些題沒有提到全部選項。"""
    qs = [(t, {k: len(v[1]) for k, v in d.items() if v[1]}) for t, d in verify.from_tex(raw_q)]
    body = strip_comments(raw_s).split(r"\begin{document}", 1)[-1]
    out = []
    for p in re.split(r"\\subsection\*\s*(?=\{)", body)[1:]:
        title = braces(p, 0)
        opts = next((d for t, d in qs if verify.head(t)[0] == verify.head(title)[0]), {})
        text = p.split(r"\subsubsection", 1)
        if not opts or len(text) < 2:
            continue
        n = 0
        miss = []
        for c in re.split(r"(\\setcounter\{enumi\}\{\d+\}|\\item(?![a-zA-Z])(?!\s*\[))", sheet.flatten(text[1])):
            m = re.match(r"\\setcounter\{enumi\}\{(\d+)\}", c)
            if m:
                n = int(m[1])
            elif c == r"\item":
                n += 1
            elif n in opts and any(f"({x})" not in c for x in "ABCDEFGH"[:opts[n]]):
                miss.append(str(n))
        if miss:
            out.append(f"{verify.head(title)[0]}第 {'、'.join(dict.fromkeys(miss))} 題")
    return out


def mixed_case(raw):
    """圖上的符號只差下標大小寫、題目卻寫另一種的題目，例如題目 V_s、圖上 V_S。"""
    out = []
    sym = lambda s: {(m[1], m[2] or m[3]) for m in re.finditer(r"([A-Za-z])_(?:\{?(?:\\text\{)?([A-Za-z]{2,})|\{?(?:\\text\{)?([A-Za-z]))", s)}
    for title, items in verify.from_tex(raw):
        for n, (stem, opts, fig, *_) in items.items():
            text, pic = sym(stem + " " + " ".join(opts)), sym(fig)
            for a, b in sorted(pic - text):
                for c, d in sorted(text - pic):
                    if a == c and b != d and b.lower() == d.lower():
                        out.append(f"{verify.head(title)[0]}第 {n} 題：題目 {c}_{d}、圖上 {a}_{b}")
    return out


def structure(raw):
    """列出大題與格數，供人工和原稿核對。"""
    t = sheet.flatten(strip_comments(raw).split(r"\begin{document}", 1)[-1])
    out = []
    answer = bool(re.search(r"\\documentclass\[[^\]]*answer", strip_comments(raw)))
    parts = re.split(r"\\subsection\*\s*\{", t)
    for p in parts[1:]:
        title = braces("{" + p, 0)
        if answer:      # 詳解只數總表，後面的逐題詳解不重複計算
            out.append(f"  {title}｜總表 {len(re.findall(r'\\task\b', p.split(chr(92) + 'subsubsection')[0]))} 個答案")
            continue
        n_opt, n_task = len(re.findall(r"\\(?:auto)?options\b", p)), len(re.findall(r"\\task\b", p))
        out.append(f"  {title}｜{len(re.findall(r'\\item\b(?!\s*\[)', p))} 題" + (f"、{n_opt} 組選項" if n_opt else "") + (f"、條列 {n_task} 項" if n_task else ""))
    blanks = [int(x) for x in re.findall(r"\\(?:cell)?blank\{(\d+)\}", t)]
    if blanks:
        ok = blanks == list(range(1, len(blanks) + 1))
        out.append(f"  填充格號 {blanks[0]}～{blanks[-1]}，共 {len(blanks)} 格" + ("" if ok else "（！不連續或重複）"))
    # 標題宣告的題數、格數、小計和實際內容是否相符
    for p in parts[1:]:
        title = braces("{" + p, 0).replace("$", "").replace(" ", "")
        n = {"題": len(re.findall(r"\\item\b(?!\s*\[)", p)), "格": len(re.findall(r"\\(?:cell)?blank\{\d+\}", p))}
        # 小題：有子題的題目算子題數，沒有子題的算 1
        chunks = re.split(r"\\item\b(?!\s*\[)", p)[1:]
        n["小題"] = sum(max(1, len(re.findall(r"\\item\s*\[\(\d+\)\]", c))) for c in chunks)
        if answer:
            table = p.split(r"\subsubsection")[0]
            k = len(re.findall(r"\\task\b", table))
            if not k:
                continue
            # 總表用 (1)、(2) 編號時每個答案是一格，否則是一題；含子題時無法只靠數量判斷
            unit = "格" if re.search(r"label=\{?\(\\arabic", table) else "題"
            n = {"題": None, "格": None, "小題": None, unit: k}
        m = re.search(r"共(\d+)(小題|題|格)", title)
        if m and n[m[2]] is not None and int(m[1]) != n[m[2]]:
            out.append(f"  ！標題寫共 {m[1]} {m[2]}，實際 {n[m[2]]} {m[2]}：{title}")
        e = re.search(r"每(小題|題|格)(\d+(?:\.\d+)?)分", title)
        s = re.search(r"共(\d+(?:\.\d+)?)分", title)
        if e and s and n[e[1]] is not None and title.count("每") == 1 and not re.search(r"第[\d、～~-]+(?:小題|題|格)", title) and abs(n[e[1]] * float(e[2]) - float(s[1])) > 1e-6:
            out.append(f"  ！{n[e[1]]} {e[1]} × {e[2]} 分 = {n[e[1]] * float(e[2]):g} 分，標題寫 {s[1]} 分：{title}")
    heads = " ".join(re.findall(r"\\subsection\*\{.*", t)).replace("$", "").replace("\\", "")
    total = re.findall(r"共\s*(\d+(?:\.\d+)?)\s*分", heads) or re.findall(r"(\d+(?:\.\d+)?)\s*[%％]", heads)
    out = [re.sub(r"\\(?:textbf|uline|underline)\{([^{}]*)\}|\\\\\s*", lambda m: m[1] or "", x) for x in out]
    if total:
        out.append(f"  各大題小計 {' + '.join(total)} = {sum(map(float, total)):g} 分")
    return out


def blank_bottom(png, x0=0, x1=1):
    """頁尾頁碼上方連續空白佔整頁高度的比例，可只量 x0～x1 的範圍；沒有 Pillow 時回傳 None。"""
    try:
        from PIL import Image
    except ImportError:
        return None
    im = Image.open(png).convert("L").point(lambda v: 255 if v < 160 else 0)
    w, h = im.size
    box = im.crop((int(w * x0), int(h * .04), int(w * x1), int(h * .945))).getbbox()
    return .945 - (box[3] / h + .04) if box else .9


def spill(png):
    """內容是否超出版面下緣，印到頁碼那一帶；沒有 Pillow 時當作有。"""
    try:
        from PIL import Image
    except ImportError:
        return True
    im = Image.open(png).convert("L").point(lambda v: 255 if v < 160 else 0)
    w, h = im.size
    return any(im.crop((int(w * a), int(h * .956), int(w * b), int(h * c))).getbbox() for a, b, c in ((0, .62, .964), (.62, 1, .99)))


def inner_gap(png, x0=0, x1=1):
    """這一欄內容中間最長的一段空白，佔整頁高度的比例。"""
    try:
        from PIL import Image
    except ImportError:
        return 0
    im = Image.open(png).convert("L").point(lambda v: 255 if v < 160 else 0)
    w, h = im.size
    im = im.crop((int(w * x0), int(h * .04), int(w * x1), int(h * .945)))
    rows = [y for y in range(im.height) if im.crop((0, y, im.width, y + 1)).getbbox()]
    return max((b - a for a, b in zip(rows, rows[1:])), default=0) / h


def roomy_from(pdf, raw):
    """從第幾頁開始有需要作答空間的大題；都沒有就回傳很大的數字。"""
    t = sheet.ONSHEET.sub("", strip_comments(raw))
    heads = [re.sub(r"[\s$\\]", "", braces(p, 0)) for p in re.split(r"\\subsection\*\s*(?=\{)", t)[1:] if r"\vblank" in p]
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    return min((i for i, p in enumerate(text.split("\f"), 1) for x in heads if x[:6] in re.sub(r"\s", "", p)), default=99)


def cut_edges(png):
    """裁切圖有哪幾邊的線條碰到邊緣。整邊都深色的是照片或外框，不算。"""
    try:
        from PIL import Image
    except ImportError:
        return []
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(png).convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("L")
    w, h = im.size
    hist, n, paper = im.histogram(), 0, 255
    while n < w * h / 3 and paper > 0:        # 紙張底色：最亮的三分之一
        n += hist[paper]
        paper -= 1
    out = []
    for name, box in (("上", (0, 0, w, 2)), ("下", (0, h - 2, w, h)), ("左", (0, 0, 2, h)), ("右", (w - 2, 0, w, h))):
        e = im.crop(box).histogram()
        dark = sum(e[:max(0, paper - 90)]) / sum(e)
        if .003 < dark < .5:
            out.append(name)
    return out


def orphans(pdf, titles):
    """單獨留在頁尾的標題：[(頁, 標題)]。"""
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    flat = lambda s: re.sub(r"\s", "", s)
    out = []
    for i, p in enumerate(text.split("\f")[:-1], 1):
        lines = [flat(x) for x in p.split("\n") if x.strip() and not re.match(r"\s*第\s*\d+\s*頁", x)]
        if lines and lines[-1] in titles:
            out.append((i, lines[-1]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex")
    ap.add_argument("--deliver", metavar="DIR")
    a = ap.parse_args()
    tex = pathlib.Path(a.tex).resolve()
    if not tex.exists():
        sys.exit(f"找不到 {tex}")
    d, stem = tex.parent, tex.stem
    is_a = stem.upper().endswith("A")
    is_q = not is_a and not stem.upper().endswith("S")
    for f in ASSETS.iterdir():
        if (d / f.name).exists() and sha(d / f.name) != sha(f):
            print(f"注意：{f.name} 和標準版不同，已還原。範本不可修改，也不要自行改寫。")
        shutil.copy(f, d / f.name)

    raw = tex.read_text(encoding="utf-8")
    bad, warn = lint(raw, is_q, is_a)
    if sha(ASSETS / "daanexam.cls") != CLS_SHA:
        bad.append("skill 內的 daanexam.cls 被改過，請重新安裝 skill")

    pdf, log = d / f"{stem}.pdf", ""
    pdf.unlink(missing_ok=True)
    for i in range(3):
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-file-line-error", tex.name],
                           cwd=d, capture_output=True, text=True, errors="replace")
        lp = d / f"{stem}.log"
        log = lp.read_text(encoding="utf-8", errors="replace") if lp.exists() else r.stdout
        if re.search(r"^\S+\.(?:tex|cls|sty):\d+: ", log, re.M) or not pdf.exists():
            break
        if i and "Rerun to get" not in log:
            break

    errors = re.findall(r"^\S+\.(?:tex|cls|sty):\d+: .*(?:\n.*){0,2}", log, re.M)
    if errors or not pdf.exists():
        print("✗ 編譯失敗")
        print("\n".join(errors[:6]) or log[-1500:])
        if bad:
            print("先修正這些：\n" + "\n".join("  - " + x for x in bad))
        lost = re.findall(r"File `([^']+)' not found", log)
        if lost:
            print(f"這個環境缺少 {'、'.join(sorted(set(lost)))}。不要刪掉套件或改寫範本，請告訴老師目前的環境無法製作，改用 Claude 網頁並開啟程式執行功能。")
        sys.exit(1)

    flat = log.replace("\n", "")
    miss = sorted(set(re.findall(r"Missing character: There is no (\S+)", flat)))
    if miss:
        bad.append(f"字型缺字：{' '.join(miss)}")
    if "HEADER too long" in flat:
        bad.append("班級文字太長，頁首放不下，請縮寫班級")
    for m in re.finditer(r"Overfull \\hbox \(([\d.]+)pt too wide\)[^\n]*?lines? (\d+)", log):
        # 卷頭固定有約 20.6pt 的寬度警告，不影響外觀
        if not 20 < float(m[1]) < 21.5 and float(m[1]) > 3:
            warn.append(f"第 {m[2]} 行附近超出欄寬 {m[1]}pt")
    pages = int(re.search(r"\((\d+) pages?", flat.split("Output written")[-1])[1])
    remain = re.findall(r"LASTPAGE remaining: (-?[\d.]+)pt", flat)
    over = [float(x) for x in re.findall(r"Overfull \\vbox \(([\d.]+)pt", log) if float(x) > 3]

    prev = d / "preview"
    prev.mkdir(exist_ok=True)
    for f in [*prev.glob(f"{stem}-*.png"), *prev.glob(f"{stem}_overlap-*.png")]:
        f.unlink()
    subprocess.run(["pdftoppm", "-png", "-r", "110", str(pdf), str(prev / stem)], check=True)

    shots = sorted(prev.glob(f"{stem}-*.png"))
    # 平衡最後一頁的兩欄時也會報超出，所以要看頁面底部是不是真的有內容
    if over and any(spill(f) for f in shots):
        bad.append(f"有內容超出頁面底部 {max(over):g}pt" + ("" if is_q or is_a else "，在放不下的那個大題標題前加 \\newpage"))
    if is_q:
        base = re.search(r"\\renewcommand\{?\\vblank\}?\s*\{(?:\\par)?\s*\\vspace\{(\d+)", strip_comments(raw))
        two, first = "{multicols}{2}" in strip_comments(raw), roomy_from(pdf, raw)
        for i, f in enumerate(shots, 1):
            for side, x in ((("左欄", (0, .49)), ("右欄", (.51, 1))) if two else (("", (0, 1)),)):
                if i < first and (g := inner_gap(f, *x)) > .13:
                    warn.append(f"第 {i} 頁{side}題目之間空了 {g:.0%}，因為下一題太高放不下。縮小前後幾題的圖，或把同一題的兩張圖並排，讓題目補上來；能少一頁就少一頁")
            gap = blank_bottom(f)
            if gap is None:
                warn.append("缺少 Pillow，無法量測頁面空白，請看預覽圖確認")
                break
            if i < len(shots) and gap > .12:
                bad.append(f"第 {i} 頁下方空白 {gap:.0%}，移除強制換頁或加大留白，讓題目填滿")
            elif i < len(shots) and "{multicols}{2}" in strip_comments(raw):
                for side, x in (("左", (0, .49)), ("右", (.51, 1))):
                    g = blank_bottom(f, *x)
                    if g > .25:
                        bad.append(f"第 {i} 頁{side}欄下方空白 {g:.0%}，移除 \\columnbreak 或調整留白，讓兩欄都填滿")
            elif i == len(shots) > 1 and gap > .75:
                bad.append(f"最後一頁幾乎空白（{gap:.0%}），把內容收進前一頁：縮小 \\vblank 基本值或前面的圖；只剩【試題結束】時，把它移到 \\end{{multicols}} 前面，放在右欄最下面")
            elif i == len(shots) and gap > .3:
                roomy = r"\vblank" in raw.split(r"\begin{document}")[-1] and (not base or int(base[1]) < 45)
                if re.search(r"%\s*\[已調整\].*留白", raw):
                    roomy = False          # 老師選了較少的作答留白
                (bad if roomy else warn).append(f"最後一頁下方空白 {gap:.0%}" + ("，作答留白太小，請加大 \\vblank 基本值" if roomy else "，能加大留白就加大" if first < 99 else "，先縮小前面的圖，試著把內容收進前一頁"))
    # 印在答案紙上的題目，也要檢查圖上的標籤
    with_q = not is_a or bool(sheet.printed(raw))
    if with_q:
        spots = overlap.find(pdf, prev)
        show = lambda x: f"第 {x[0]} 頁「{x[1]}」附近，見 {x[2].relative_to(d)}"
        hits = [x for x in spots if x[4]]
        if len(hits) > len(re.findall(r"%\s*\[壓線無妨\]\s*\S", raw)):
            bad += [f"圖上的字壓到線或其他字：{show(x)}" for x in hits]
        warn += [f"圖上的字離線太近，看放大圖決定要不要移開：{show(x)}" for x in spots if not x[4]]
        warn += [f"題目和圖上的符號大小寫不同，照題目統一：{x}" for x in mixed_case(raw)]
    if with_q:
        for g in dict.fromkeys(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", strip_comments(raw))):
            if (d / g).is_file() and (e := cut_edges(d / g)):
                warn.append(f"裁切圖 {g} 的線條碰到{'、'.join(e)}邊，可能被切掉，對照原稿後把範圍裁大一點")
        heads = {"詳解"} | {re.sub(r"[\s$\\]", "", braces(x, 0)) for x in re.findall(r"\\subsection\*(\{.*)", strip_comments(raw))}
        bad += [f"第 {p} 頁最下面只剩標題「{x}」，內容在下一頁，" + ("加大前面幾題的 \\vblank，讓標題移到下一頁" if is_q else "在標題前加 \\newpage") for p, x in orphans(pdf, heads)]
    if not is_q and not is_a:
        n = [str(i) for i, l in enumerate(strip_comments(raw).split("\n"), 1) if re.search(r"[（(](?:只?取|僅)?(?:大小|絕對值|量值)[)）]", l)]
        if n:
            warn.append(f"答案只寫大小：第 {', '.join(n)} 行。題目的圖有標 + −、電流箭頭或方向時，答案要照標示寫出正負號")
    text = d / "source" / "text.txt"
    if is_q and text.exists():
        lost = verify.word_formulas(text.read_text(encoding="utf-8"), raw)
        ok = len(re.findall(r"%\s*\[公式無妨\]\s*\S", raw))
        if len(lost) > ok:
            bad += [f"Word 原稿的公式 {f} 有 {n} 個，題目卷只有 {k} 個，對照 source/text.txt 補上" for f, n, k in lost]
    checked = None
    if is_q and not (d / "recheck.txt").exists():
        (bad if a.deliver else warn).append("還沒有做二次判讀（recheck.txt），通過比對前不能交付")
    elif is_q:
        checked, wrong = verify.compare(raw, (d / "recheck.txt").read_text(encoding="utf-8"))
        if wrong or not checked:
            bad.append(f"二次判讀還有 {wrong} 處不同" if checked else "recheck.txt 沒有內容或格式不對")
    print(f"✓ 編譯成功：{pages} 頁" + (f"，最後一頁剩 {float(remain[-1]):.0f}pt（整頁約 890pt）" if remain and 0 <= float(remain[-1]) < 1000 else ""))
    if not is_a:
        print("\n".join(structure(raw)))
    print("  預覽圖：" + "、".join(str(f.relative_to(d)) for f in sorted(prev.glob(f"{stem}-*.png"))))
    tags = re.findall(r"%\s*(\[(?:待確認|原稿疑誤|答案存疑|已更正|老師同意|已調整)\].*)", raw)
    kinds = [("錯字更正", "已更正"), ("老師同意的改題", "老師同意"), ("配合繳交方式或格式的調整", "已調整"), ("還要請老師確認", "待確認|原稿疑誤|答案存疑")]
    tags = [y for name, pat in kinds for y in [name + "："] + ["  " + x for x in tags if re.match(rf"\[(?:{pat})\]", x)] if y[0] == " " or any(re.match(rf"\[(?:{pat})\]", x) for x in tags)]
    if tags:
        print("註記（交付時要告訴老師）：")
        print("\n".join("  " + x for x in tags))
    if not is_q and (d / "exam_Q.tex").exists():
        q = variables(strip_comments((d / "exam_Q.tex").read_text(encoding="utf-8")))
        diff = [k for k, x in variables(strip_comments(raw)).items() if x != q[k]]
        if diff:
            bad.append("和題目卷的卷頭不一致：" + "、".join(diff))
        if not is_a:
            miss = unexplained(raw, (d / "exam_Q.tex").read_text(encoding="utf-8"))
            q_raw = (d / "exam_Q.tex").read_text(encoding="utf-8")
            if x := untold(raw, q_raw):
                bad.append("題目改過，詳解末尾要用括號說明原稿內容和修正原因：" + "、".join(x))
            warn += ["譯名和題目卷不同，照題目卷統一：" + x for x in renamed(raw, q_raw)]
            if miss:
                warn.append("這些選擇題沒有說明每個選項，請補上其他選項錯在哪裡：" + "；".join(miss))
        if is_a:
            m = re.search(r"^% 內容：(.*?)( --work)?$", raw, re.M)
            if not m or m[1] != sheet.signature((d / "exam_Q.tex").read_text(encoding="utf-8"), bool(m[2])):
                bad.append("題目卷的題號、格數或印在答案紙上的題目改過，請重新執行 sheet.py")
            if sheet.printed(raw):
                rc = d / "recheck.txt"
                n, wrong = verify.compare((d / "exam_Q.tex").read_text(encoding="utf-8"), rc.read_text(encoding="utf-8")) if rc.exists() else (0, 0)
                if wrong or not n:
                    (bad if a.deliver or wrong else warn).append("答案紙上印有題目，題目卷要先通過二次判讀比對，才能交付答案紙")
            flat_ = lambda t: [re.sub(r"\s|(?<=\\vblank)\[2\]", "", x) for x in sheet.printed(t)]
            if flat_(raw) != flat_((d / "exam_Q.tex").read_text(encoding="utf-8")):
                bad.append("答案紙上的題目和題目卷不同。不要直接改 exam_A.tex，改 exam_Q.tex、通過比對後再執行 sheet.py")
    if is_q and "sheet" in variables(strip_comments(raw))["ExamSubmit"] and not (d / "exam_A.tex").exists():
        warn.append("繳交方式含答案紙，題目卷定稿後要用 sheet.py 產生答案紙")
    for title, items in (("必修", bad), ("提醒（逐項看過，合理就保留）", warn)):
        if items:
            print(f"{title}：")
            print("\n".join("  - " + x for x in items))
    if a.deliver:
        if bad:
            sys.exit("還有必修項目，沒有輸出交付檔。")
        v = variables(strip_comments(raw))
        name = "_".join([f"{v['ExamYear']}-{v['ExamSemester']}", v["ExamTurn"], v["ExamSubject"], "題目卷" if is_q else "答案紙" if is_a else "詳解"])
        name = re.sub(r"[\\/:*?\"<>|${}\s]+", "", name)
        out = pathlib.Path(a.deliver)
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy(pdf, out / f"{name}.pdf")
        # .tex 要搭配類別檔和圖片才能編譯，一起包成 zip
        with zipfile.ZipFile(out / f"{name}_LaTeX原始檔.zip", "w", zipfile.ZIP_DEFLATED) as z:
            z.write(tex, f"{name}.tex")
            z.write(d / "daanexam.cls", "daanexam.cls")
            for g in set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", raw)):
                if (d / g).is_file():
                    z.write(d / g, g)
        if is_q:
            note = [f"{name} 檢查紀錄", f"時間：{datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))):%Y-%m-%d %H:%M}（台灣時間）", f"頁數：{pages}", f"二次判讀：比對 {checked} 題與作答說明，全部相符" + ("（含印在答案紙上的題目）" if sheet.printed(raw) else ""),
                    f"範本：標準版 {CLS_SHA[:8]}", *structure(raw), *(["註記："] + ["  " + x for x in tags] if tags else [])]
            (out / f"{name}_檢查紀錄.txt").write_text("\n".join(note) + "\n", encoding="utf-8")
        print(f"已輸出：{out / name}.pdf、{name}_LaTeX原始檔.zip")
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
