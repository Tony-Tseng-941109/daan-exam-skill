#!/usr/bin/env python3
"""從題目卷產生空白答案紙 exam_A.tex，題號與格號直接讀自題目卷。

用法：python3 sheet.py exam_Q.tex [--work]
  --work  為計算題加上作答區（老師要求時才用）
選擇、是非用「題號／答案」兩列的表格，填充用格子。繳交方式含答案卡時，選擇題畫在答案卡上，不放進答案紙。
"""
import pathlib, re, sys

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


def variable(t, name):
    m = re.search(r"\\renewcommand\{?\\" + name + r"\}?\s*\{", t)
    return group(t, m.end() - 1).strip() if m else ""


def sections(raw):
    """回傳 [(標題, 種類, 題號清單)]，種類為 choice、blank、work。"""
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
        if blanks:
            out.append((title, "blank", [f"({b})" for b in blanks]))
        elif mark or re.search(r"\\(?:auto)?options\b", body):
            out.append((title, "choice", [str(a) for a, _ in items]))
        elif WORK.search(re.split("[（(]", title)[0]) and not re.search(r"\\underline\{\s*\\hspace|\\AnsLine|_{4,}", body):
            out.append((title, "work", [str(a) for a, _ in items]))
        else:
            out.append((title, "blank", [x for a, sub in items for x in ([f"{a}.{s}" for s in sub] or [f"{a}."])]))
    return out


def plan(raw, work=False):
    """依繳交方式決定答案紙要放哪些大題，回傳 (放入, 略過說明)。"""
    card = "card" in variable(re.sub(r"(?<!\\)%.*", "", raw), "ExamSubmit")
    keep, skip = [], []
    for title, kind, labels in sections(raw):
        if kind == "choice" and card:
            skip.append(f"{title}：畫在答案卡")
        elif kind == "work" and not work:
            skip.append(f"{title}：計算題預設沒有作答區，交付時要提醒老師，需要就加 --work")
        elif labels:
            keep.append((title, kind, labels))
    return keep, skip


def signature(raw, work=False):
    return "；".join(f"{kind} {' '.join(labels)}" for _, kind, labels in plan(raw, work)[0])


def main():
    a = [x for x in sys.argv[1:] if x != "--work"]
    work = "--work" in sys.argv
    if len(a) != 1:
        sys.exit(__doc__)
    src = pathlib.Path(a[0])
    raw = src.read_text(encoding="utf-8")
    clean = re.sub(r"(?<!\\)%.*", "", raw)
    keep, skip = plan(raw, work)
    if not sections(raw):
        sys.exit("讀不到大題，大題標題要用 \\subsection*{…}。")
    if not keep:
        sys.exit("沒有需要寫在答案紙上的題目。" + ("\n略過 " + "\n略過 ".join(skip) if skip else ""))
    opt = re.search(r"\\documentclass\[([^\]]*)\]", clean)
    papers = [o.strip() for o in (opt[1].split(",") if opt else []) if o.strip().endswith("paper")]
    head = "\n".join(f"\\renewcommand{{\\{n}}}{{{variable(clean, n)}}}" for n in NAMES if variable(clean, n))
    code = re.search(r"^\s*(\\ExamCode\{[^}]*\})", clean, re.M)
    out = [HEAD % ("".join("," + p for p in papers), signature(raw, work) + (" --work" if work else ""), head + ("\n" + re.sub(r"Q\}$", "}", code[1]) if code else ""))]
    # 填充格高：依格數調整，盡量剛好一頁
    rows = sum(-(-len(x) // 4) for _, k, x in keep if k == "blank")
    fixed = sum(46 * -(-len(x) // 10) for _, k, x in keep if k == "choice") + 45 * len(keep)
    if rows:
        h = 60 if any(k == "work" for _, k, _ in keep) else max(48, min(80, (700 - fixed) // rows))
        out.append(f"\\setlength{{\\AnsCellHeight}}{{{h}pt}}")
    for title, kind, labels in keep:
        out.append(f"\\subsection*{{{title}}}")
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
