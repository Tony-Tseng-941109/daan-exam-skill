#!/usr/bin/env python3
"""編譯考卷、檢查常見問題、輸出預覽圖與交付檔。

用法：
  python3 build.py exam_Q.tex                編譯並檢查，預覽圖在 preview/
  python3 build.py exam_S.tex --deliver DIR  檢查通過後，把 PDF 和 .tex 放進 DIR
exam_Q.tex 是題目卷，exam_S.tex 是詳解，exam_A.tex 是 sheet.py 產生的空白答案紙。缺少的範本與套件檔會自動複製到同一個資料夾。
"""
import argparse, pathlib, re, shutil, subprocess, sys, zipfile

import sheet

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets" / "tex"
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
    if v["ExamSubmit"] and v["ExamSubmit"] not in SUBMIT:
        bad.append(f"\\ExamSubmit 只能是 {sorted(SUBMIT)}")
    if is_q and re.search(r"\\documentclass\[[^\]]*answer", t):
        bad.append("題目卷用到了 answer 選項")
    if not is_q and not is_a and not re.search(r"\\documentclass\[[^\]]*answer", t):
        bad.append("詳解沒有加 answer 選項")
    body = t.split(r"\begin{document}", 1)[-1]
    if is_q and re.search(r"【答案|詳解|原稿有誤", body):
        bad.append("題目卷正文出現「答案／詳解／原稿有誤」")

    rules = [
        (r"\\underline\{[^{}]*[\u4e00-\u9fff]", "中文底線請用 \\uline，不用 \\underline"),
        (r"to\[battery(?!1)", "直流電源請用 battery1"),
        (r"to\[sV(?![^\]]*fill)", "交流電源少了 fill=cyan!20"),
        (r"\\vec\b|\\overrightarrow", "向量請用 \\vect{}，下標寫在外面"),
        (r"[\u4e00-\u9fff][?,;:](?!\d)", "中文句子出現半形標點"),
        (r"(?<![\w$\\{.])\d+(?:\.\d+)?\s?(?:k|M|m|\\mu|μ)?(?:V|A|W|Hz|F|H|Ω|VA|VAR|rpm)(?![\w}])", "數值與單位可能沒放進數學環境"),
    ]
    lines = strip_comments(raw).split("\n")
    for pat, msg in rules:
        hit = [str(i) for i, l in enumerate(lines, 1) if re.search(pat, l) and not l.lstrip().startswith("\\renewcommand")]
        if hit:
            warn.append(f"{msg}：第 {', '.join(hit[:8])} 行")
    return bad, warn


def structure(raw):
    """列出大題與格數，供人工和原稿核對。"""
    t = strip_comments(raw).split(r"\begin{document}", 1)[-1]
    out = []
    parts = re.split(r"\\subsection\*\s*\{", t)
    for p in parts[1:]:
        title = braces("{" + p, 0)
        out.append(f"  {title}｜\\item {len(re.findall(r'\\item\b(?!\s*\[)', p))}、\\task {len(re.findall(r'\\task\b', p))}、選項組 {len(re.findall(r'\\(?:auto)?options\b', p))}")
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
        m = re.search(r"共(\d+)(小題|題|格)", title)
        if m and int(m[1]) != n[m[2]]:
            out.append(f"  ！標題寫共 {m[1]} {m[2]}，實際 {n[m[2]]} {m[2]}：{title}")
        e = re.search(r"每(小題|題|格)(\d+(?:\.\d+)?)分", title)
        s = re.search(r"共(\d+(?:\.\d+)?)分", title)
        if e and s and title.count("每") == 1 and abs(n[e[1]] * float(e[2]) - float(s[1])) > 1e-6:
            out.append(f"  ！{n[e[1]]} {e[1]} × {e[2]} 分 = {n[e[1]] * float(e[2]):g} 分，標題寫 {s[1]} 分：{title}")
    heads = " ".join(re.findall(r"\\subsection\*\{.*", t)).replace("$", "").replace("\\", "")
    total = re.findall(r"共\s*(\d+(?:\.\d+)?)\s*分", heads) or re.findall(r"(\d+(?:\.\d+)?)\s*[%％]", heads)
    if total:
        out.append(f"  各大題小計 {' + '.join(total)} = {sum(map(float, total)):g} 分")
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
        if not (d / f.name).exists():
            shutil.copy(f, d / f.name)

    raw = tex.read_text(encoding="utf-8")
    bad, warn = lint(raw, is_q, is_a)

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
    for m in re.finditer(r"Overfull \\vbox \(([\d.]+)pt", log):
        if float(m[1]) > 3:
            bad.append(f"有內容超出頁面底部 {m[1]}pt")
    pages = int(re.search(r"\((\d+) pages?", flat.split("Output written")[-1])[1])
    remain = re.findall(r"LASTPAGE remaining: (-?[\d.]+)pt", flat)

    prev = d / "preview"
    prev.mkdir(exist_ok=True)
    for f in prev.glob(f"{stem}-*.png"):
        f.unlink()
    subprocess.run(["pdftoppm", "-png", "-r", "110", str(pdf), str(prev / stem)], check=True)

    print(f"✓ 編譯成功：{pages} 頁" + (f"，最後一頁剩 {float(remain[-1]):.0f}pt（整頁約 890pt）" if remain else ""))
    if not is_a:
        print("\n".join(structure(raw)))
    print("  預覽圖：" + "、".join(str(f.relative_to(d)) for f in sorted(prev.glob(f"{stem}-*.png"))))
    tags = re.findall(r"%\s*(\[(?:待確認|原稿疑誤|答案存疑|已更正)\].*)", raw)
    if tags:
        print("註記（交付時要告訴老師）：")
        print("\n".join("  " + x for x in tags))
    if not is_q and (d / "exam_Q.tex").exists():
        q = variables(strip_comments((d / "exam_Q.tex").read_text(encoding="utf-8")))
        diff = [k for k, x in variables(strip_comments(raw)).items() if x != q[k]]
        if diff:
            bad.append("和題目卷的卷頭不一致：" + "、".join(diff))
        if is_a:
            m = re.search(r"^% 內容：(.*?)( --work)?$", raw, re.M)
            if not m or m[1] != sheet.signature((d / "exam_Q.tex").read_text(encoding="utf-8"), bool(m[2])):
                bad.append("題目卷的題號或格數改過，請重新執行 sheet.py")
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
        print(f"已輸出：{out / name}.pdf、{name}_LaTeX原始檔.zip")
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
