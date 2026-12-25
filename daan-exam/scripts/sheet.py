#!/usr/bin/env python3
"""從題目卷產生空白答案紙 exam_A.tex，題號與格號直接讀自題目卷。

用法：python3 sheet.py exam_Q.tex [--work | --no-work]
  考卷上寫明計算題要寫在答案紙（或答案卷）時，自動加上計算題作答區。
  --work     沒有寫明，但老師要求加
  --no-work  有寫明，但老師不要
題目卷裡包在 \\begin{onsheet} … \\end{onsheet} 的題目會連同圖一起印在答案紙上，題目下方留作答空間。
選擇、是非用「題號／答案」兩列的表格，填充用格子。繳交方式含答案卡時，選擇題畫在答案卡上，不放進答案紙。
"""
import hashlib, pathlib, re, sys

HEAD = r"""\documentclass[sheet%s]{daanexam}
%% 由 sheet.py 產生。題目卷改過後要重新產生，不要手動改題號。
%% 內容：%s

%s

\begin{document}

\MakeExamHeader
"""
WORK = re.compile("計算|問答|證明|作圖|簡答|申論|設計|說明")
NAMES = ["ExamYear", "ExamSemester", "ExamTurn", "ExamSubject", "ExamClasses", "nExamClasses", "ExamSubmit"]


def group(t, i):
    depth = 0
    for j in range(i, len(t)):
        if t[j] == "{" and t[j - 1] != "\\":
            depth += 1
        elif t[j] == "}" and t[j - 1] != "\\":
            depth -= 1
            if not depth:
                return t[i + 1:j]
    return ""


def flatten(t):
    r"""把巢狀 enumerate 的子題改寫成 \item[(1)] 形式，讓各程式用同一種方式數題號。"""
    out, stack, pos = [], [], 0
    for m in re.finditer(r"\\begin\{enumerate\}(\[[^\]]*\](?=\s))?|\\end\{enumerate\}|\\item(?![a-zA-Z])(\s*\[)?", t):
        out.append(t[pos:m.start()])
        pos = m.end()
        s = m[0]
        if s.startswith("\\begin"):
            stack.append([m[1] or "", 0])
        elif s.startswith("\\end"):
            if stack:
                stack.pop()
        elif len(stack) > 1 and not m[2]:
            stack[-1][1] += 1
            n, style = stack[-1][1], stack[-1][0][1:-1] or "(a)"
            mark = {"1": str(n), "a": chr(96 + n), "A": chr(64 + n), "i": ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii"][min(n, 8) - 1]}
            label = re.sub(r"(?<![a-zA-Z])[1aAi](?![a-zA-Z])", lambda k: mark[k[0]], style, count=1)
            s = "\\item[(" + label.strip("().（） ") + ")]"
        out.append(s)
    return "".join(out) + t[pos:]


ONSHEET = re.compile(r"\\begin\{onsheet\}(.*?)\\end\{onsheet\}", re.S)


def printed(raw):
    """要印在答案紙上的題目原始碼，每個大題一段。"""
    return [re.sub(r"\n\s*\n(?:\s*\n)+", "\n\n", m).strip("\n") for m in ONSHEET.findall(re.sub(r"(?<!\\)%.*", "", raw))]


DRAW = re.compile("繪製|繪出|畫出|作圖|請畫|試畫|請繪|試繪")


def roomier(body):
    """要學生畫圖的題目，作答空間給兩份。"""
    parts = re.split(r"(\\item(?![a-zA-Z])(?!\s*\[))", body)
    return "".join(p.replace("\\vblank", "\\vblank[2]") if DRAW.search(p) else p for p in parts)


def helpers(raw):
    """題目卷導言區自訂的指令和設定，答案紙上的圖也會用到。"""
    t = re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[0]
    t = re.sub(r"\\documentclass(?:\[[^\]]*\])?\{[^}]*\}|\\ExamCode\{[^}]*\}|\\setlength\{?\\columnsep\}?\{[^}]*\}", "", t)
    for n in [*NAMES, "vblank", "sblank"]:
        while (m := re.search(r"\\renewcommand\{?\\" + n + r"\}?\s*\{", t)):
            t = t[:m.start()] + t[m.end() + len(group(t, m.end() - 1)) + 1:]
    return "\n".join(l.rstrip() for l in t.split("\n") if l.strip())


def variable(t, name):
    m = re.search(r"\\renewcommand\{?\\" + name + r"\}?\s*\{", t)
    return group(t, m.end() - 1).strip() if m else ""


def sections(raw):
    """回傳 [(標題, 種類, 題號清單)]，種類為 choice、blank、work、print（題目印在答案紙）。"""
    t = flatten(re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[-1])
    out, last = [], 0
    for m in re.finditer(r"\\subsection\*\s*\{", t):
        title = group(t, m.end() - 1).strip()
        nxt = t.find(r"\subsection*", m.end())
        body = t[m.end() + len(title):nxt if nxt > 0 else len(t)]
        title = re.sub(r"\\\\\s*", "", title)      # 標題內的強制換行
        n, items = 0, []
        for c in re.finditer(r"\\setcounter\{enumi\}\{(\d+)\}|\\item(?![a-zA-Z])\s*(?:\[\s*(\(\w+\))\s*\])?", body):
            if c[1]:
                n = int(c[1])
            elif c[2]:
                if items:
                    items[-1][1].append(c[2])
            else:
                n += 1
                items.append((n, []))
        blanks = re.findall(r"\\(?:cell)?blank\{(\d+)\}", body)
        mark = re.search(r"\\begin\{enumerate\}\[\(\\hspace", body)     # 題號前有作答括號
        if r"\begin{onsheet}" in body:
            out.append((title, "print", [str(a) for a, _ in items]))
        elif blanks:
            out.append((title, "blank", [f"({b})" for b in blanks]))
        elif mark or re.search(r"\\(?:auto)?options\b", body):
            out.append((title, "choice", [str(a) for a, _ in items]))
        elif WORK.search(re.split("[（(]", title)[0]) and not re.search(r"\\underline\{\s*\\hspace|\\AnsLine|_{4,}", body):
            out.append((title, "work", [str(a) for a, _ in items]))
        else:
            out.append((title, "blank", [x for a, sub in items for x in ([f"{a}.{s}" for s in sub] or [f"{a}."])]))
    return out


def wants_work(raw):
    """考卷說明是否寫明計算題要寫在答案紙。"""
    t = re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[-1]
    if any(WORK.search(c) and re.search("答案[紙卷]", c) and not re.search("不[必用需]", c) for c in re.split(r"[，,。；;\n]|\\\\", t)):
        return True
    # 說明寫在計算題大題下，例如「請填答案卷」
    for p in re.split(r"\\subsection\*\s*(?=\{)", t)[1:]:
        title = group(p, 0)
        head = re.split(r"\\item(?![a-zA-Z])", p)[0]
        if WORK.search(re.split("[（(]", title)[0]) and re.search("答案[紙卷]", head):
            return True
    return False


def sheet_title(title):
    """答案紙的大題標題：拿掉「答案請填至答案紙」這類說明，學生已經在答案紙上了。"""
    t = re.sub(r"\\(?:textbf|uline)\{([^{}]*)\}", r"\1", title)
    m = re.fullmatch(r"(.*?)[（(](.*)[)）](.*)", t, re.S)
    if not m:
        return t
    keep = [c for c in re.split(r"[，,；;]", m[2]) if not (re.search("答案|作答", c) and re.search("答案[紙卷卡欄]|試卷|試題", c))]
    return m[1] + (f"（{'，'.join(keep)}）" if keep else "") + m[3]


def plan(raw, work=False):
    """依繳交方式決定答案紙要放哪些大題，回傳 (放入, 略過說明)。"""
    card = "card" in variable(re.sub(r"(?<!\\)%.*", "", raw), "ExamSubmit")
    keep, skip = [], []
    for title, kind, labels in sections(raw):
        if kind == "choice" and card:
            skip.append(f"{title}：畫在答案卡")
        elif kind == "work" and not work:
            skip.append(f"{title}：考卷沒有寫明計算題寫在答案紙，所以沒有作答區。交付時要提醒老師，需要就加 --work")
        elif labels:
            keep.append((title, kind, labels))
    return keep, skip


def signature(raw, work=False):
    s = "；".join(f"{kind} {' '.join(labels)}" for _, kind, labels in plan(raw, work)[0])
    body = "".join(printed(raw))
    return s + (f"；題目 {hashlib.sha256(re.sub(chr(92) + 's', '', body + helpers(raw)).encode()).hexdigest()[:8]}" if body else "")


def main():
    a = [x for x in sys.argv[1:] if x not in ("--work", "--no-work")]
    if len(a) != 1:
        sys.exit(__doc__)
    src = pathlib.Path(a[0])
    raw = src.read_text(encoding="utf-8")
    clean = re.sub(r"(?<!\\)%.*", "", raw)
    work = "--work" in sys.argv or ("--no-work" not in sys.argv and wants_work(raw))
    keep, skip = plan(raw, work)
    if not sections(raw):
        sys.exit("讀不到大題，大題標題要用 \\subsection*{…}。")
    if not keep:
        sys.exit("沒有需要寫在答案紙上的題目。" + ("\n略過 " + "\n略過 ".join(skip) if skip else ""))
    opt = re.search(r"\\documentclass\[([^\]]*)\]", clean)
    papers = [o.strip() for o in (opt[1].split(",") if opt else []) if o.strip().endswith("paper")]
    head = "\n".join(f"\\renewcommand{{\\{n}}}{{{variable(clean, n)}}}" for n in NAMES if variable(clean, n))
    code = re.search(r"^\s*(\\ExamCode\{[^}]*\})", clean, re.M)
    bodies = iter(printed(raw))
    if printed(raw):
        head += "\n" + helpers(raw)
        head += "\n\\setlength{\\columnsep}{20pt}\n\\renewcommand{\\vblank}[1][1]{\\par\\nobreak\\vspace{90pt plus #1fil}\\penalty0 }   % 題目下方的作答空間，自動撐滿；要畫圖的題目分到兩份"
    out = [HEAD % ("".join("," + p for p in papers), signature(raw, work) + (" --work" if work else ""), head + ("\n" + re.sub(r"Q\}$", "}", code[1]) if code else ""))]
    # 填充格高：依格數調整，盡量剛好一頁
    rows = sum(-(-len(x) // 4) for _, k, x in keep if k == "blank")
    fixed = sum(46 * -(-len(x) // 10) for _, k, x in keep if k == "choice") + 45 * len(keep)
    if rows:
        h = 60 if any(k == "work" for _, k, _ in keep) else max(48, min(80, (700 - fixed) // rows))
        out.append(f"\\setlength{{\\AnsCellHeight}}{{{h}pt}}")
    for title, kind, labels in keep:
        out.append(f"\\subsection*{{{sheet_title(title)}}}")
        if kind == "print":
            # 題目照搬，要改就改 exam_Q.tex 再重新產生，這樣才會經過比對
            out += ["\\begin{multicols*}{2}", "\\begin{onsheet}", roomier(next(bodies)), "\\end{onsheet}", "\\end{multicols*}"]
            continue
        if kind == "work":
            out += [f"\\AnsWork{{{x}.}}" for x in labels]
            continue
        k, cmd = (10, "AnsChoice") if kind == "choice" else (4, "AnsBlank")
        for i in range(0, len(labels), k):
            out.append(f"\\{cmd}{{{','.join('{' + x + '}' for x in labels[i:i + k])}}}")
    out.append("\n\\end{document}\n")
    dst = src.with_name("exam_A.tex")
    dst.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"已產生 {dst.name}：" + "；".join(f"{t}（{len(x)} 格）" for t, _, x in keep))
    for s in skip:
        print("略過 " + s)


if __name__ == "__main__":
    main()
