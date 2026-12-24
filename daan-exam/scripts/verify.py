#!/usr/bin/env python3
"""用第二次判讀的結果，逐題比對題目卷有沒有抄錯。

用法：python3 verify.py exam_Q.tex recheck.txt

recheck.txt 是「重新看原稿放大圖」抄出來的內容，格式：
  ## 一、單選題（每題 4 分，共 60 分）      ← 大題標題照原稿抄
  1. 題幹，數學式照 LaTeX 寫 $V_1 = 10 \\text{V}$，填空寫 ___
  (A) 選項
  (B) 選項
  圖：R=10Ω、X_L、I、E        ← 圖內每個標示，用「、」分隔
標點和符號照原稿：，與、不同，≦ 與 ≤ 不同。原稿的粗體寫 **錯誤**，底線寫 __小玲__。
題號照原稿，子題寫在題幹內：(1) … (2) …。上橫線寫 \\overline{AB}，向量寫 \\vec{a}，絕對值寫 |x|。沒有選項或圖就不寫。空格、換行、\\, \\text{} 等排版差異會自動忽略。
"""
import difflib, re, sys

from sheet import flatten

FIG = re.compile(r"\\begin\{(circuitikz|tikzpicture|tabular)\}.*?\\end\{\1\}", re.S)


def norm(s):
    s = re.sub(r"(?<!\\)%.*", "", s)
    s = re.sub(r"\\(?:cell)?blank\{[^}]*\}|_{3,}", "□", s)
    s = re.sub(r"\\underline\{\\hspace\{[^}]*\}\}", "□", s)
    s = re.sub(r"\*\*(.+?)\*\*", "«\\1»", s)
    s = re.sub(r"__(.+?)__", "‹\\1›", s)
    for cmd, l, r in (("textbf", "«", "»"), ("uline", "‹", "›")):
        while (m := re.search(r"\\" + cmd + r"\s*\{", s)):
            inner, j = group(s, m.end() - 1)
            s = s[:m.start()] + l + inner + r + s[j:]
    s = re.sub(r"\\(?:begin|end)\{[a-z*]+\}(\[[^\]]*\])?(\{\\?[a-z]*\})?", "", s)
    s = re.sub(r"\\rule(\[[^\]]*\])?\{[^}]*\}\{[^}]*\}|\\[vh]space\*?\{[^}]*\}|\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\phasor\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"\1\\angle\2^\\circ", s)
    s = re.sub(r"\\(?:text|mathrm|underline|mathbf|boldsymbol|displaystyle|left|right|bigl?|bigr|Bigl?|limits|centering|noindent|par|null|newpage|pagebreak|clearpage|sblank|vblank|quad|qquad|small|footnotesize|large|Large)(?![a-zA-Z])", "", s)
    s = re.sub(r"\\sidefig\s*\{[^{}]*\}", "", s)
    s = re.sub(r"\\(?:overline|bar)(?![a-zA-Z])\s*", "‾", s)                    # 線段、相量、布林反相都靠這條線區分
    s = re.sub(r"\\(?:vect|vec|overrightarrow)(?![a-zA-Z])\s*", "→", s)
    s = re.sub(r"\\[lr]?[vV]ert(?![a-zA-Z])|\\\|", "|", s)
    while re.search(r"\\abs\s*\{", s):
        m = re.search(r"\\abs\s*\{", s)
        inner, j = group(s, m.end() - 1)
        s = s[:m.start()] + "|" + inner + "|" + s[j:]
    for a, b in {r"\dfrac": r"\frac", r"\tfrac": r"\frac", r"\pll": "//", r"\parallel": "//", r"\Omega": "Ω", r"\mu": "μ", "µ": "μ", r"\circ": "°", "℃": "°C",
                 r"\angle": "∠", r"\times": "×", r"\cdot": "·", r"\pi": "π", r"\omega": "ω", r"\theta": "θ", r"\phi": "φ", r"\Phi": "φ", "ϕ": "φ", "Φ": "φ", r"\alpha": "α", r"\beta": "β",
                 r"\Delta": "Δ", r"\eta": "η", r"\le": "≤", r"\leq": "≤", r"\ge": "≥", r"\geq": "≥", r"\leqq": "≦", r"\geqq": "≧", r"\pm": "±", r"\sqrt": "√", r"\%": "%", "−": "-", "－": "-", "–": "-",
                 r"\sin": "sin", r"\cos": "cos", r"\tan": "tan", r"\log": "log", r"\ne": "≠", r"\neq": "≠", r"\triangle": "△", r"\perp": "⊥", r"\infty": "∞", r"\Rightarrow": "⇒", "｜": "|", "＝": "=", "＋": "+", "＜": "<", "＞": ">", "％": "%", "，": ",", "。": "", "：": ":", "；": ";", "？": "", "?": "", "（": "(", "）": ")", "／": "/", "～": "~"}.items():
        s = re.sub(re.escape(a) + r"(?![a-zA-Z])", lambda _: b, s) if a[0] == "\\" and a[-1].isalpha() else s.replace(a, b)
    s = re.sub(r"[.,]?\s*\\\]|\\\[(?!\d)", "", s)                                    # 獨立算式的括號
    s = re.sub(r"\\[,;:! ]|\\\\|[\s${}~&]", "", s).replace("^°", "°")
    return re.sub(r"如(?:下|上|右|左)?圖(?:所示|[一二三四五六七八九十\d]+|\([\da-zA-Z]+\))*", "如圖", s.rstrip(".,"))


def group(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{" and text[j - 1] != "\\":
            depth += 1
        elif text[j] == "}" and text[j - 1] != "\\":
            depth -= 1
            if not depth:
                return text[i + 1:j], j + 1
    return text[i + 1:], len(text)


def from_tex(raw):
    t = flatten(re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[-1])
    out = []
    for sec in re.split(r"\\subsection\*", t)[1:]:
        title, _ = group(sec, sec.find("{"))
        items, n = {}, 0
        for chunk in re.split(r"(\\setcounter\{enumi\}\{\d+\}|\\item(?![a-zA-Z])(?!\s*\[))", sec):
            m = re.match(r"\\setcounter\{enumi\}\{(\d+)\}", chunk)
            if m:
                n = int(m[1])
            elif chunk.startswith(r"\item") and len(chunk) == 5:
                n += 1
                items[n] = ""
            elif n in items and not items[n]:
                items[n] = chunk
        parsed = {}
        for k, body in items.items():
            # 只留圖內的標示文字，座標與指令名稱不算
            fig = " ; ".join(re.sub(r"\\(?:draw|node|path|fill)(?![a-zA-Z])|\bto\[(?:[a-zA-Z0-9 ]+,)?", " ; ", m[0]) for m in FIG.finditer(body))
            opts, stem = [], body
            m = re.search(r"\\(autooptions|options)\s*(\{\d\})?", body)
            if m:
                stem, j = body[:m.start()], m.end()
                for _ in range(4):
                    j = body.find("{", j)
                    if j < 0:
                        break
                    o, j = group(body, j)
                    opts.append(o)
                stem += body[j:]
            elif r"\task" in body and r"\Alph" in body:
                m = re.search(r"\\begin\{tasks\}\[label=\(\\Alph.*?\\end\{tasks\}", body, re.S)
                stem = body[:m.start()] + body[m.end():]
                opts = [o.split(r"\end{tasks}")[0] for o in re.split(r"\\task(?![a-zA-Z])", m[0])[1:]]
            stem = re.sub(r"\\begin\{tasks\}\[.*?\]\(\d+\)|\\end\{tasks\}|\\task(?![a-zA-Z])", "", stem, flags=re.S)
            stem = re.sub(r"\\item\[(.*?)\]", r"\1", stem)
            stem = re.split(r"\\end\{enumerate\}(?=\s*(?:\\end\{multicols\}|\\begin\{center\}|$))", stem)[0]
            parsed[k] = (FIG.sub("", stem), [FIG.sub("", o) for o in opts], fig)
        out.append((title, parsed))
    return out


def from_check(raw):
    out, cur = [], None
    for line in raw.splitlines():
        if line.startswith("##"):
            out.append((line.lstrip("# ").strip(), {}))
            cur = None
            continue
        if not out:
            continue
        m = re.match(r"\s*(\d+)\s*[.．、]\s*(.*)", line)
        o = re.match(r"\s*[(（]([A-H])[)）]\s*(.*)", line)
        f = re.match(r"\s*圖\s*[:：]\s*(.*)", line)
        if m and not o:
            cur = out[-1][1][int(m[1])] = [m[2], [], []]
        elif cur and o:
            cur[1].append(o[2])
        elif cur and f:
            cur[2] += [x for x in re.split("、", f[1]) if x.strip()]
        elif cur and line.strip():
            if cur[1]:
                cur[1][-1] += line
            else:
                cur[0] += line
    return out


def diff(a, b):
    r = []
    for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag != "equal":
            r.append(f"…{a[max(0, i - 6):i]}【{a[i:j] or '（無）'}】{a[j:j + 4]}… ↔ 【{b[k:l] or '（無）'}】")
    return "；".join(r[:5])


def head(t):
    """大題名稱與標題裡的數字。60% 和「共 60 分」視為相同。"""
    t = re.sub(r"\\\\|[$\s\\{}]", "", t)
    return re.split("[（(]", t)[0].rstrip("：:"), re.findall(r"\d+(?:\.\d+)?", t)


def compare(tex, check):
    """比對兩份文字，印出差異，回傳 (比對題數, 不同處數)。"""
    A, B = from_tex(tex), from_check(check)
    bad = checked = 0
    if len(A) != len(B):
        print(f"！大題數不同：題目卷 {len(A)}，二次判讀 {len(B)}")
        bad += 1
    for s, ((ta, x), (tb, y)) in enumerate(zip(A, B), 1):
        (na, da), (nb, db) = head(ta), head(tb)
        if na != nb or [d for d in db if d not in da]:
            print(f"！第 {s} 大題標題：【{ta}】 ↔ 【{tb}】")
            bad += 1
        for k in sorted(set(x) | set(y)):
            where = f"第 {s} 大題第 {k} 題"
            if k not in x or k not in y:
                print(f"！{where}：{'題目卷' if k not in x else '二次判讀'}沒有這一題")
                bad += 1
                continue
            checked += 1
            stem, opts, fig = x[k]
            pairs = [("題幹", stem, y[k][0])]
            if len(opts) != len(y[k][1]):
                print(f"！{where}：選項數 {len(opts)} ↔ {len(y[k][1])}")
                bad += 1
            pairs += [(f"({'ABCDEFGH'[i]})", p, q) for i, (p, q) in enumerate(zip(opts, y[k][1]))]
            for name, p, q in pairs:
                p, q = norm(p), norm(q)
                if p != q:
                    print(f"！{where} {name}：{diff(p, q)}")
                    bad += 1
            f = norm(fig)
            # 標示要完整相符，否則 I 會被 I_C 混過去
            has = lambda z: re.search(r"(?<![A-Za-z0-9_.])" + re.escape(norm(z)) + r"(?![A-Za-z0-9_])", f)
            lost = [w for w in y[k][2] if not all(has(z) for z in w.split("=") if z.strip())]
            if lost:
                print(f"！{where} 圖內找不到：{'、'.join(lost)}")
                bad += 1
    print(f"比對 {checked} 題，{bad} 處不同。" + ("左邊是題目卷，右邊是二次判讀；每一處都要回頭放大原稿確認誰對，再改正。" if bad else ""))
    return checked, bad


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    checked, bad = compare(*(open(f, encoding="utf-8").read() for f in sys.argv[1:]))
    sys.exit(0 if checked and not bad else 1)


if __name__ == "__main__":
    main()
