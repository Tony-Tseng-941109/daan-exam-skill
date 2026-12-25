#!/usr/bin/env python3
"""用第二次判讀的結果，逐題比對題目卷有沒有抄錯。

用法：python3 verify.py exam_Q.tex recheck.txt

recheck.txt 是「重新看原稿放大圖」抄出來的內容，格式：
  說明：可使用計算機。答案寫在試卷上。      ← 卷頭下方的作答說明，沒有就不寫
  粗體：錯誤、需標單位                    ← 必寫：從頭再看一次原稿，列出加粗、加底線或加框的字（標題文字不用），沒有就寫「無」
  ## 一、單選題（每題 4 分，共 60 分）      ← 大題標題照原稿抄
  全對才給分，未化簡每題扣 2 分。          ← 大題的作答說明，沒有就不寫
  1. 題幹，數學式照 LaTeX 寫 $V_1 = 10 \\text{V}$，填空寫 ___
  (A) 選項
  (B) 選項
  圖：R=10Ω、X_L、I、E        ← 圖內每個標示，用「、」分隔，包含座標軸的 0 和刻度
  (A) 圖：V_o、t、12V、0        ← 選項是圖時，四張分開寫，每張的標示都要列
  接點：黑點 5、正負號 2       ← 有電路圖的題目必寫，在原稿放大圖上一個一個數。黑點含變壓器極性點；一組 + 和 − 算 1，電源旁和運算放大器內的不算
  繞向：上、下                 ← 線圈繞在橫放鐵心上的題目必寫，由左到右，每個線圈寫一個字，判斷方法見 circuits.md 第 9 節；環形、直立的鐵心不寫
作答說明一律抄原稿原文。因繳交方式等原因改過的說明，在 exam_Q.tex 加註（刪除時「新」留空）：
  % [已調整] 說明「直接在試卷上作答」→「在答案紙上作答」
標點和符號照原稿：，與、不同，≦ 與 ≤ 不同。原稿的粗體寫 **錯誤**，底線寫 __小玲__。
題號照原稿，子題寫在題幹內：(1) … (2) …。上橫線寫 \\overline{AB}，向量寫 \\vec{a}，絕對值寫 |x|。沒有選項或圖就不寫。空格、換行、\\, \\text{} 等排版差異會自動忽略。
"""
import difflib, re, sys
from collections import Counter

from sheet import flatten

MARKS = re.compile(r"\s*接點\s*[:：]\s*黑點\s*(\d+)\s*[、，,]\s*正負號\s*(\d+)")
WIND = re.compile(r"\s*繞向\s*[:：]\s*(.*)")
BOLD = re.compile(r"\s*粗體\s*[:：]\s*(.*)")
COIL = re.compile(r"\\coil(up|down)(?:\[[^\]]*\])?\{[^}]*\}\{([^}]*)\}\{[^}]*\}\{[^}]*\}")
FIG = re.compile(r"\\begin\{(circuitikz|tikzpicture|tabular)\}.*?\\end\{\1\}", re.S)


def norm(s):
    s = re.sub(r"\\(?:cell)?blank\{[^}]*\}|_{3,}", "□", s)
    s = re.sub(r"\\underline\{\\hspace\{[^}]*\}\}", "□", s)
    s = re.sub(r"\*\*(.+?)\*\*", "«\\1»", s)
    s = re.sub(r"__(.+?)__", "‹\\1›", s)
    s = re.sub(r"\\stm\s*\{([^{}]*)\}", r"\1", s)
    for cmd, l, r in (("textbf", "«", "»"), ("uline", "‹", "›")):
        while (m := re.search(r"\\" + cmd + r"\s*\{", s)):
            inner, j = group(s, m.end() - 1)
            s = s[:m.start()] + l + inner + r + s[j:]
    s = re.sub(r"\\(?:begin|end)\{[a-z*]+\}(\[[^\]]*\])?(\{\\?[a-z]*\})?", "", s)
    s = re.sub(r"\\rule(\[[^\]]*\])?\{[^}]*\}\{[^}]*\}|\\[vh]space\*?\{[^}]*\}|\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\phasor\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"\1\\angle\2^\\circ", s)
    s = re.sub(r"\\(?:text|mathrm|underline|mathbf|boldsymbol|displaystyle|left|right|bigl?|bigr|Bigl?|limits|centering|noindent|hfill|par|null|newpage|pagebreak|clearpage|sblank|vblank|secnote|quad|qquad|small|footnotesize|large|Large)(?![a-zA-Z])", "", s)
    s = re.sub(r"\\sidefig\s*\{[^{}]*\}|\\scalebox\s*\{[^{}]*\}|\\resizebox\*?\s*\{[^{}]*\}\s*\{[^{}]*\}", "", s)
    s = re.sub(r"\\(?:overline|bar)(?![a-zA-Z])\s*", "‾", s)                    # 線段、相量、布林反相都靠這條線區分
    s = re.sub(r"\\(?:vect|vec|overrightarrow)(?![a-zA-Z])\s*", "→", s)
    s = re.sub(r"\\[lr]?[vV]ert(?![a-zA-Z])|\\\|", "|", s)
    while re.search(r"\\abs\s*\{", s):
        m = re.search(r"\\abs\s*\{", s)
        inner, j = group(s, m.end() - 1)
        s = s[:m.start()] + "|" + inner + "|" + s[j:]
    for a, b in {r"\dfrac": r"\frac", r"\tfrac": r"\frac", r"\pll": "//", r"\parallel": "//", r"\Omega": "Ω", r"\mu": "μ", "µ": "μ", r"\circ": "°", "℃": "°C",
                 r"\angle": "∠", r"\times": "×", r"\cdot": "·", r"\pi": "π", r"\omega": "ω", r"\theta": "θ", r"\phi": "φ", r"\Phi": "φ", "ϕ": "φ", "Φ": "φ", r"\alpha": "α", r"\beta": "β",
                 r"\Delta": "Δ", r"\eta": "η", r"\le": "≤", r"\leq": "≤", r"\ge": "≥", r"\geq": "≥", r"\leqq": "≦", r"\geqq": "≧", r"\pm": "±", r"\sqrt": "√", r"\%": "%", "−": "-", "－": "-", "–": "-", "—": "-",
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


def drawn(src):
    """圖上真正印出來的文字：node 的內容、元件標籤、foreach 的清單、表格。座標和尺寸裡的數字不算。"""
    out = [m[0] for m in FIG.finditer(src) if m[1] == "tabular"]
    for m in re.finditer(r"\bnode\b", src):
        i = m.end()
        while i < len(src) and src[i] not in "{;":
            if src[i] in "[(":
                close, depth, j = {"[": "]", "(": ")"}[src[i]], 0, i
                while j < len(src):
                    depth += (src[j] == src[i]) - (src[j] == close)
                    j += 1
                    if not depth:
                        break
                out += re.findall(r"label\s*=\s*(?:\{[^{}]*:|[^,\]]*:)?([^,\]]*)", src[i:j]) if src[i] == "[" else []
                i = j
            else:
                i += 1
        if i < len(src) and src[i] == "{":
            out.append(group(src, i)[0])
    for m in re.finditer(r"\bto\s*\[", src):
        depth, j = 0, m.end()
        while j < len(src) and (depth or src[j] != "]"):
            depth += (src[j] == "{") - (src[j] == "}")
            j += 1
        out += re.findall(r"(?:^|,)\s*[lvaift][_^<>]*\s*=\s*((?:\{(?:[^{}]|\{[^{}]*\})*\}|\$[^$]*\$|[^,])*)", src[m.end():j])
    out += [re.sub(r"[/,]", " ; ", m[1]) for m in re.finditer(r"\\foreach[^{]*\{([^{}]*)\}", src)]
    return " ; ".join(out)


def missing(labels, fig, shown):
    """原稿有、題目卷的圖沒有的標示。標示要完整相符，否則 I 會被 I_C 混過去。"""
    full, ink = norm(fig), norm(shown)
    has = lambda z: re.search(r"(?<![A-Za-z0-9_.])" + re.escape(norm(z)) + r"(?![A-Za-z0-9_]|\.\d)", ink if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", norm(z)) else full)
    return [w for w in labels if not all(has(z) for z in w.split("=") if z.strip())]


def marks(src):
    """從電路圖原始碼數 (黑點, 正負號組數, 是否數得準)；不是電路圖時回傳 None。"""
    figs = [m[0] for m in FIG.finditer(src) if m[1] == "circuitikz" or (m[1] == "tikzpicture" and re.search(r"\bto\s*\[(?!\s*(?:bend|out|in|loop)\b)", m[0]))]
    if not figs:
        return None
    s, dots, pairs = " ".join(figs), 0, 0
    for m in re.finditer(r"\bto\s*\[", s):
        depth, part, parts = 0, "", []
        for c in s[m.end():]:
            if c == "]" and not depth:
                break
            depth += (c in "{[") - (c in "}]")
            if c == "," and not depth:
                parts.append(part.strip())
                part = ""
            else:
                part += c
        parts.append(part.strip())
        dots += sum(p.count("*") for p in parts if re.fullmatch(r"[*od.]?-[*od.]?", p))
        # 電源旁的 + 和 − 由範本自動畫，原稿不一定有，兩邊都不算
        if not re.match(r"battery|s?V\b|sV|american voltage|v?source|dcvsource|cV|cisource|I\b", parts[0]):
            pairs += any(re.match(r"v[_^<>]*\s*=", p) for p in parts)
    dots += len(re.findall(r"node\s*\[[^\]]*\bcirc\b[^\]]*\]", s))
    dots += sum(len(re.findall(r"\bcircle\b", m[0])) for m in re.finditer(r"\\fill(?:draw)?\b[^;]*;", s))
    pairs += min(len(re.findall(r"\{\s*\$?\s*" + x + r"\s*\$?\s*\}", s)) for x in (r"\+", "[-−]"))
    return dots, pairs, "\\foreach" not in s


def from_tex(raw):
    t = flatten(re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[-1])
    t = re.sub(r"\\(?:begin|end)\{onsheet\}", "", t)
    t = re.sub(r"\\begin\{center\}[^【]{0,40}【試題結束】.*?\\end\{center\}", "", t, flags=re.S)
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
            coils = ["上" if m[1] == "up" else "下" for m in COIL.finditer(" ".join(x[0] for x in FIG.finditer(body)))]
            body = COIL.sub("", body)
            fig = " ; ".join(re.sub(r"\\(?:draw|node|path|fill)(?![a-zA-Z])|\bnode\b|\bto\[(?:[a-zA-Z0-9 ]+,)?", " ; ", m[0]) for m in FIG.finditer(body))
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
            pics = [(" ; ".join(m[0] for m in FIG.finditer(o)), drawn(o)) if FIG.search(o) else None for o in opts]
            parsed[k] = (FIG.sub("", stem), [FIG.sub("", o) for o in opts], fig, (marks(body), coils), (drawn(body), pics))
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
            cur = out[-1][1][int(m[1])] = [m[2], [], [], None, None]
        elif cur and o:
            cur[1].append(o[2])
        elif cur and WIND.match(line):
            cur[4] = re.findall("[上下]", WIND.match(line)[1])
        elif cur and MARKS.match(line):
            cur[3] = tuple(map(int, MARKS.match(line).groups()))
        elif cur and f:
            cur[2] += [x for x in re.split("、", f[1]) if x.strip()]
        elif cur and line.strip():
            if cur[1]:
                cur[1][-1] += line
            else:
                cur[0] += line
    return out


def notes_tex(raw):
    """題目卷的作答說明：[卷頭說明, 各大題標題後、第一題前的文字…]。"""
    t = re.sub(r"(?<!\\)%.*", "", raw).split(r"\begin{document}", 1)[-1].split(r"\MakeExamHeader", 1)[-1]
    parts = re.split(r"\\subsection\*\s*(?=\{)", t)
    out = [parts[0]] + [p[group(p, 0)[1]:] for p in parts[1:]]
    clean = []
    for i, p in enumerate(out):
        p = re.split(r"\\item(?![a-zA-Z])|\\begin\{enumerate\}|\\begin\{tasks\}|\\end\{multicols\}", FIG.sub("", p))[0]
        while (m := re.search(r"\\(?:renewcommand|setlength|setcounter|addtolength)\s*\{", p)):
            _, j = group(p, m.end() - 1)
            k = p.find("{", j)
            p = p[:m.start()] + (p[group(p, k)[1]:] if k >= 0 and not p[j:k].strip() else p[j:])
        clean.append(re.sub(r"\\(?:begin|end)\{(?:multicols|minipage|onsheet)\}(?:\[[^\]]*\])?(?:\{[^{}]*\})?|\\columnsep", "", p))
    return clean


def notes_check(raw):
    out = [""]
    start = True
    for line in raw.splitlines():
        if line.startswith("##"):
            out.append("")
            start = True
        elif len(out) > 1 and re.match(r"\s*\d+\s*[.．、]", line):
            start = False
        elif start and not BOLD.match(line):
            out[-1] += line + "，"
    return out


SCORE = re.compile(r"(?:共|計|合計|總計|佔|占)?\d+(?:\.\d+)?(?:大題|小題|題|格|分|%)|每(?:小題|題|格)\d+(?:\.\d+)?分")


def clauses(title, note, tags=()):
    """把標題括號內和大題下的說明拆成子句；題數與配分另外比對，不算在內。"""
    m = re.search("[（(]", title)
    s = norm(re.sub(r"[。；;！!\n]|\\\\", "，", (title[m.end():] if m else "") + "，" + note))
    for a, b in tags:
        s = s.replace(a, b)
    s = re.sub(r"\\blacktriangle|[▲△◎※★●«»‹›]", "", s).translate(str.maketrans("○〇◯ＯＸ×", "OOOOXX"))
    out = []
    for c in re.split(r"[,()]", s):
        c = re.sub(r"^(?:(?:試題|作答|考試)?(?:說明|注意事項)|注意):|^\d+[.、](?!\d)", "", c.strip(".:"))
        if c and not SCORE.fullmatch(c):
            out.append(c)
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
    return re.split("[（(]", t)[0].rstrip("：:"), re.findall(r"\d+(?:\.\d+)?(?![\d.]|題|格|小題|大題)", t)


def compare(tex, check):
    """比對兩份文字，印出差異，回傳 (比對題數, 不同處數)。"""
    A, B = from_tex(tex), from_check(check)
    bad = checked = 0
    if len(A) != len(B):
        print(f"！大題數不同：題目卷 {len(A)}，二次判讀 {len(B)}")
        bad += 1
    nq, nc = notes_tex(tex), notes_check(check)
    tags = [(norm(a), norm(b)) for l in re.findall(r"%\s*\[已調整\](.*)", tex) for a, b in re.findall("「(.*?)」\\s*(?:→|改為|改成)\\s*「(.*?)」", l)]
    for i in range(min(len(nq), len(nc))):
        p = clauses(A[i - 1][0] if i else "", nq[i])
        q = clauses(B[i - 1][0] if i else "", nc[i], tags)
        lost, more = [c for c in q if c not in p], [c for c in p if c not in q]
        if i:
            strong = norm("".join(re.findall("«(.*?)»", norm(nq[i]))))
            thin = [c for c in clauses(B[i - 1][0], "", tags) if c not in clauses(A[i - 1][0], "") and c in p and c not in strong]
            if thin:
                print(f"！第 {i} 大題：「{'，'.join(thin)}」原稿寫在粗體標題裡，移到標題下面也要加粗")
                bad += 1
        if lost or more:
            print(f"！{f'第 {i} 大題' if i else '卷頭'}作答說明：題目卷【{'，'.join(more) or '（無）'}】 ↔ 二次判讀【{'，'.join(lost) or '（無）'}】")
            bad += 1
    for s, ((ta, x), (tb, y)) in enumerate(zip(A, B), 1):
        (na, da), (nb, db) = head(ta), head(tb)
        extra = re.findall(r"\d+(?:\.\d+)?", nq[s] if s < len(nq) else "")      # 扣分等數字可能移到大題下的說明
        if na != nb or [d for d in db if d not in da + extra]:
            print(f"！第 {s} 大題標題：【{ta}】 ↔ 【{tb}】")
            bad += 1
        for k in sorted(set(x) | set(y)):
            where = f"第 {s} 大題第 {k} 題"
            if k not in x or k not in y:
                print(f"！{where}：{'題目卷' if k not in x else '二次判讀'}沒有這一題")
                bad += 1
                continue
            checked += 1
            stem, opts, fig, (mark, coils), (shown, pics) = x[k]
            pairs = [("題幹", stem, y[k][0])]
            if len(opts) != len(y[k][1]):
                print(f"！{where}：選項數 {len(opts)} ↔ {len(y[k][1])}")
                bad += 1
            in_opt = re.compile(r"\s*圖\s*[:：]\s*(.*)")
            for i, (p, q) in enumerate(zip(opts, y[k][1])):
                m = in_opt.match(q)
                if pics[i] and not m and not norm(q):
                    print(f"！{where} ({'ABCDEFGH'[i]})：選項是圖，二次判讀要寫「({'ABCDEFGH'[i]}) 圖：標示、標示」，看原稿放大圖逐張列")
                    bad += 1
                elif m:
                    lost = missing([z for z in m[1].split("、") if z.strip()], *(pics[i] or ("", "")))
                    if lost:
                        print(f"！{where} ({'ABCDEFGH'[i]}) 圖內找不到：{'、'.join(lost)}")
                        bad += 1
                pairs.append((f"({'ABCDEFGH'[i]})", p, "" if m else q))
            for name, p, q in pairs:
                p, q = norm(p), norm(q)
                if p != q:
                    print(f"！{where} {name}：{diff(p, q)}")
                    bad += 1
            lost = missing(y[k][2], fig, shown)
            if lost:
                print(f"！{where} 圖內找不到：{'、'.join(lost)}")
                bad += 1
            kind = re.sub(r"^[一二三四五六七八九十]+、", "", na)[:2]
            by_hand = not coils and re.search(rf"%\s*\[待確認\].*{re.escape(kind)}.*第\s*{k}\s*題.*繞向", tex)     # 環形、直立鐵心用手畫，交給老師確認
            if (coils or y[k][4]) and coils != y[k][4] and not by_hand:
                print(f"！{where} 線圈繞向：題目卷【{'、'.join(coils) or '沒有用 coilup／coildown'}】 ↔ 二次判讀【{'、'.join(y[k][4] or []) or '沒寫「繞向：」'}】")
                bad += 1
            if mark and not y[k][3]:
                print(f"！{where}：有電路圖，二次判讀要加一行「接點：黑點 N、正負號 N」，數字看原稿放大圖數")
                bad += 1
            elif mark:
                for name, p, q in zip(("黑點", "正負號"), mark, y[k][3]):
                    if p < q and mark[2]:
                        print(f"！{where} {name}：題目卷 {p}，原稿 {q}，圖上可能漏畫")
                        bad += 1
                    elif p != q:
                        print(f"  提醒：{where} {name}數到題目卷 {p}、原稿 {q}，放大成品確認沒有漏畫或多畫")
    bold = next((m[1] for l in check.split("##")[0].splitlines() if (m := BOLD.match(l))), None)
    if bold is None:
        print("！二次判讀開頭要有一行「粗體：…」，列出原稿加粗、加底線或加框的字，沒有就寫「粗體：無」")
        bad += 1
    elif bold.strip() != "無":
        body = re.sub(r"(?<!\\)%.*", "", tex).split(r"\begin{document}", 1)[-1]
        strong = "|".join(re.findall("[«‹](.*?)[»›]", norm(body)) + [norm(t) for t, _ in A])
        for a, b in [(w, norm(w)) for w in bold.split("、") if w.strip()]:
            for p, q in tags:
                b = b.replace(p, q)
            if b and b not in strong:
                print(f"！原稿加粗或加底線的「{a.strip()}」，題目卷沒有")
                bad += 1
    # 看錯的字常常只在圖上出現一次，例如把 V_o 看成 V_a
    texts = [norm(v[0]) for _, d in B for v in d.values()] + [norm("".join(v[1])) for _, d in B for v in d.values()]
    labels = [(s, k, norm(z)) for s, (_, d) in enumerate(B, 1) for k, v in d.items() for w in v[2] for z in w.split("=")]
    once = [f"第 {s} 大題第 {k} 題 {z}" for s, k, z in labels
            if re.fullmatch(r"[A-Za-z]+_[A-Za-z]\w*", z) and sum(z == c for *_, c in labels) == 1 and not any(z in t for t in texts)]
    if once:
        print("  提醒：這些標示全卷只在圖上出現一次，放大原稿再看一次是不是看錯字：" + "、".join(once))
    print(f"比對 {checked} 題，{bad} 處不同。" + ("左邊是題目卷，右邊是二次判讀；每一處都要回頭放大原稿確認誰對，再改正。" if bad else ""))
    return checked, bad


def fractions(s):
    """取出式子裡最外層的分數和根號。"""
    out, i = [], 0
    while (m := re.compile(r"\\(?:([dt]?frac)|sqrt(?:\[[^\]]*\])?)\s*(?=\{)").search(s, i)):
        i = group(s, m.end())[1]
        if m[1]:
            k = s.find("{", i)
            i = group(s, k)[1] if k >= 0 else i
        out.append(s[m.start():i])
    return out


def word_formulas(text, tex):
    """Word 原稿裡的分數和根號，題目卷沒有或數量不足的：[(式子, 原稿數量, 題目卷數量)]。"""
    parts = re.split(r"^=====.*=====$", text, flags=re.M)
    marks_ = re.findall(r"^=====.*=====$", text, flags=re.M)
    words = " ".join(p for h, p in zip(marks_, parts[1:]) if "直接讀自 Word" in h)
    clean = lambda s: re.sub("[«»‹›]", "", norm(s))
    found = [(clean(f), f, line.strip()[:50]) for line in words.split("\n") for w in re.findall("⟦([^⟧]*)⟧", line) for f in fractions(w)]
    need = Counter(c for c, *_ in found)
    body = clean(re.sub(r"(?<!\\)%.*", "", tex).split(r"\begin{document}", 1)[-1])
    return [(next(f"{f}（{line}…）" for c, f, line in found if c == k), n, body.count(k)) for k, n in need.items() if body.count(k) < n]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    checked, bad = compare(*(open(f, encoding="utf-8").read() for f in sys.argv[1:]))
    sys.exit(0 if checked and not bad else 1)


if __name__ == "__main__":
    main()
