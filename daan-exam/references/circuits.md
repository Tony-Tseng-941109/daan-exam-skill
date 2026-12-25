# 電路圖與圖形

目錄：1 共同規則｜2 直流與電壓標示｜3 開關與儀表｜4 交流與變壓器｜5 電晶體｜6 運算放大器｜7 邏輯閘｜8 波形與函數圖｜9 線圈與鐵心｜10 比對方法

以下範例都能在這份範本直接編譯，可複製後修改。

## 1. 共同規則

- 縮放維持 1，不用 `scale`、`\scalebox` 縮小，否則字會變小。超出欄寬時縮短導線。
- 位置盡量用相對座標 `++(2, 0)`，方便調整。
- 填色已由範本自動處理：電晶體、運算放大器、邏輯閘為淺藍色。交流電源要自己寫 `fill=cyan!20`。直流電源、多工器等方塊不填色。鐵心、導體棒原稿有底色才填 `cyan!20`，沒有底色就不填，不用灰色。
- 標籤不可壓到或貼近導線、元件、電晶體外圈和其他標籤，壓到就移開標籤或加長導線。最常出事的三種：橋式整流左側的接地和 $V_s$、− 擠在一起（把次級線圈和二極體之間拉寬）；兩條直線中間的電容名稱壓到隔壁的線（改放空的那一側）；座標軸下方的刻度文字碰到曲線。
- `build.py` 會找出壓線的地方，並存成 `preview/exam_Q_overlap-1.png` 等放大圖，每一張都要打開看。改完再看一次新的放大圖，確認真的分開了，才能告訴老師已經修好。原稿本來就這樣畫（例如箭頭穿過文字）才加註 `% [壓線無妨] 第 2 頁「30°」…`，一處一行。
- 圖上的符號和題目用同一種大小寫：題目寫 $V_s$，圖上就不寫 $V_S$。
- 接地用 `tlground`，沒有引線。接在橫線末端時先往下畫一小段：`-- ++(0, -0.3) node[tlground] {}`，否則會黏在橫線上。
- 接點 `*`、開路端子 `o` 照原稿，漏一個黑點就會看不出兩線有沒有相接。T 形接點、橋式整流的四個角最容易漏。兩線交叉但不相接時，不要畫點。
- 馬達、發電機剖面圖裡，⊗ 和 ⊙ 導體之間的連接弧線從小圓的圓周接出，端點在圓的正上方（或正下方），不從圓心拉。受力箭頭也從圓周開始。
- 輔助延長線用 `dashed`，尺寸箭頭用實線，箭頭樣式用預設值。

## 2. 直流與電壓標示

直流電壓源一律用 `battery1`，長線是正極。`to[battery1]` 起點為正，反過來時加 `invert`。

電壓標示用 `v=` 系列，不自己擺 + 和 −（只有交流電源例外，見第 4 節）。由上往下畫時上端為正；`v_`、`v^` 選左右側，`v^<`、`v_<` 對調正負。電壓源在最左邊時，標示放左側。電容只標極性、沒有名稱時，用 `v_={\,}` 同時畫出 + 和 −，不要只放一個 +。標示內有等號時，外面要加大括號，否則編譯錯誤。

```latex
\begin{circuitikz}
    \draw (0, 3) to[battery1, v_={$E = 12 \,\text{V}$}] ++(0, -3) coordinate (b);
    \draw (0, 3) to[R, l=$R_1$, a=$2 \,\Omega$, i>^=$I$] ++(3, 0) coordinate (t)
        to[R, l_=$R_2$, v^=$V_2$, *-*] ++(0, -3) -- (b);
    \draw (t) -- ++(2, 0) to[C, l_=$C$, v^=$V_C$] ++(0, -3) -- ++(-2, 0);
\end{circuitikz}
```

跨線但不相接時用半圓跨過去，半徑固定 0.15，太小會看成直接交叉：

```latex
\begin{circuitikz}
    \draw (0, 0) -- (3, 0);
    \draw (1.5, 1) -- (1.5, 0.15) arc[start angle=90, end angle=-90, radius=0.15] -- (1.5, -1);
\end{circuitikz}
```

並排的支路，同種元件畫在同一高度，間距照原稿；要省高度時整張圖一起縮，不要只壓某一段。

## 3. 開關與儀表

原稿的開關沒有接點圓圈時用 `nos`；有圓圈時照下面範例的 S 自己畫，刀片接在哪一個圓圈、往哪一側打開都照原稿。動作箭頭用弧線，方向和開關動作一致。儀表用 `vmeter`、`ameter`、`ometer`、`gmeter`；要標名稱時用 `to[rmeterwa, t=$V_1$]`。

```latex
\begin{circuitikz}
    \draw (0, 2) to[battery1, v_=$10 \,\text{V}$] ++(0, -2) coordinate (b);
    \draw (0, 2) -- ++(0.4, 0) coordinate (s1) ++(0.8, 0) coordinate (s2) -- ++(0.4, 0) to[ameter] ++(1.6, 0) coordinate (t)
        to[L, l_=$L$, *-*] ++(0, -2) -- (b);
    \draw (t) -- ++(1.4, 0) to[vmeter] ++(0, -2) -- ++(-1.4, 0);
    \draw (s1) -- ++(30:0.85);                                   % 刀片接在 s1，往上打開
    \draw[fill=white] (s1) circle (2pt) (s2) circle (2pt);
    \node[above] at (0.7, 2.45) {$S$};
    \draw[->] (1.3, 2.55) to[bend left=30] (1.35, 2.12);
\end{circuitikz}
```

## 4. 交流與變壓器

```latex
\begin{circuitikz}
    \draw (0, 2) to[sV, l_=$v_s$, fill=cyan!20] ++(0, -2) coordinate (b);
    \draw (0, 2) -- ++(1.5, 0) to[L, l_=$N_1$] ++(0, -2) -- (b);
    \draw (2.4, 0) to[L, l_=$N_2$] ++(0, 2) -- ++(1.8, 0) to[R, l=$Z_L$] ++(0, -2) -- ++(-1.8, 0);
    \draw (1.88, 0.35) -- ++(0, 1.3) (2.02, 0.35) -- ++(0, 1.3);
    \fill (1.72, 1.75) circle (1.5pt) (2.18, 1.75) circle (1.5pt);
\end{circuitikz}
```

極性點 `\fill` 的位置決定極性，要和原稿逐一核對。

交流電源要標極性時，用 `\node` 在電源旁放 + 和 −（`v=` 會壓到圓圈）：

```latex
\begin{circuitikz}
    \draw (0, 2.2) to[sV, l_=$\overline{V}$, fill=cyan!20] ++(0, -2.2) coordinate (b);
    \node at (-0.3, 1.75) {$+$};
    \node at (-0.3, 0.45) {$-$};
    \draw (0, 2.2) to[short, i=$\overline{I}$] ++(2.4, 0) to[generic, name=Z, bipoles/generic/height=0.5, bipoles/generic/width=0.8] ++(0, -2.2) -- (b);
    \node at (Z.center) {$Z$};
\end{circuitikz}
```

## 5. 電晶體

外圈和填色自動加上，不寫 `tr circle`。BJT 用 `npn`、`pnp`，接腳 `.B .C .E`。FET 接腳 `.G .D .S`，符號要和原稿的畫法相同，見下方對照。電流箭頭太靠近接地時，把接地前的線加長。

```latex
\begin{circuitikz}
    \draw (0, 0) node[npn] (Q) {};
    \node[right] at (0.3, 0) {$Q_1$};
    \draw (Q.C) -- ++(0, 0.2) coordinate (c) to[R, l=$R_C$, *-o] ++(0, 1.7) node[above] {$V_{CC}$};
    \draw (c) to[C, l=$C_o$, -o] ++(1.7, 0) node[right] {$v_o$};
    \draw (Q.B) -- ++(-0.4, 0) coordinate (b) to[C, l=$C_i$, *-o] ++(-1.6, 0) node[left] {$v_i$};
    \draw (b) -- ++(0, 0.97) to[R, l=$R_1$, -o] ++(0, 1.7) node[above] {$V_{CC}$};
    \draw (b) to[R, l_=$R_2$] ++(0, -2.4) node[tlground] {};
    \draw (Q.E) to[R, l=$R_E$] (Q.E |- 0, -2.4) node[tlground] {};
\end{circuitikz}
```

MOSFET 符號對照，依序為：N 通道空乏型（基體接源極）、N 通道增強型（基體接源極）、N 通道增強型簡化符號、P 通道增強型簡化符號、共閘極橫放：

```latex
\begin{circuitikz}
    \draw (0, 0) node[nigfetd] (A) {};
    \draw (1.6, 0) node[nigfetebulk] (B) {};
    \draw (B.bulk) -- (B.bulk |- B.S);   % 要另起一個 \draw，否則會被填色蓋住
    \draw (3.2, 0) node[nmos, arrowmos] (C) {};
    \draw (4.8, 0) node[pmos, arrowmos, nocircle] (D) {};
    \draw (6.6, 0) node[nigfetd, xscale=-1, rotate=90] (E) {};
\end{circuitikz}
```

## 6. 運算放大器

三角形內標「OPA」，題目已有 `$A_1$`、OPA1、$\mu$A741 等名稱時保留原名。預設 − 端在上，要讓 + 端在上用 `noinv input up`，不用 `yscale=-1`，否則字會顛倒。

```latex
\begin{circuitikz}
    \draw (0, 0) node[op amp] (A) {OPA};
    \draw (A.-) -- ++(-0.3, 0) coordinate (n) to[R, l_=$R_1$, *-o] ++(-1.8, 0) node[left] {$v_i$};
    \draw (n) -- ++(0, 1.2) coordinate (f) to[R, l=$R_f$] (f -| A.out) to[short, -*] (A.out);
    \draw (A.out) to[short, -o] ++(0.8, 0) node[right] {$v_o$};
    \draw (A.+) -- ++(-0.3, 0) -- ++(0, -0.5) node[tlground] {};
\end{circuitikz}
```

## 7. 邏輯閘

節點用 `and port`、`or port`、`nand port`、`nor port`、`xor port`、`xnor port`、`not port`，輸入多於 2 個時加 `number inputs=3`，接腳 `.in 1 .in 2 .out`。

```latex
\begin{circuitikz}
    \draw (0, 0) node[and port] (G1) {};
    \draw (0, -1.8) node[not port] (G2) {};
    \draw (2.8, -0.9) node[or port] (G3) {};
    \draw (G1.in 1) to[short, -o] ++(-0.8, 0) node[left] {$A$};
    \draw (G1.in 2) to[short, -o] ++(-0.8, 0) node[left] {$B$};
    \draw (G2.in) to[short, -o] (G2.in -| {$(G1.in 1) + (-0.8, 0)$}) node[left] {$C$};
    \draw (G1.out) |- (G3.in 1);
    \draw (G2.out) |- (G3.in 2);
    \draw (G3.out) to[short, -o] ++(0.4, 0) node[right] {$Y$};
\end{circuitikz}
```

正反器、多工器、解碼器用 `\draw (0,0) rectangle (1.6,2.2)` 加 `\node` 標接腳。卡諾圖用 `tabular` 或 `tikz` 格線。

## 8. 波形與函數圖

```latex
\begin{tikzpicture}
    \draw[->] (-0.3, 0) -- (4.6, 0) node[right] {$t \,(\text{ms})$};
    \draw[->] (0, -1.3) -- (0, 1.6) node[above] {$v \,(\text{V})$};
    \draw[thick, domain=0:4, samples=100] plot (\x, {sin(90*\x)});
    \draw[dashed] (0, 1) node[left] {$10$} -- (1, 1);
    \draw (2, 0.06) -- (2, -0.06) node[below left] {$5$};   % 刻度文字避開曲線
    \draw (4, 0.06) -- (4, -0.06) node[below right] {$10$};
\end{tikzpicture}
```

`plot` 內的 `sin` 用角度，不是弧度。

選項是座標圖時，四張用相同的 `\useasboundingbox`（包住所有標籤，寬度不超過 3.6 cm）和 `baseline`，座標軸才會對齊，編號才會在圖旁邊，標籤也不會伸到右邊選項的編號：

```latex
\options{2}
    {\begin{tikzpicture}[baseline=(current bounding box.center), x=0.75cm]
        \useasboundingbox (-1.4, -1) rectangle (3.15, 1.45);
        \draw[->] (-0.1, 0) -- (2.75, 0) node[right] {$t$};
        \draw[->] (0, -0.9) -- (0, 1.05) node[left] {$V_o$};
        \draw[thick, samples=60, domain=0:0.6] plot (\x, {0.6*sin(300*\x)});
        \draw (0.08, 0.6) -- (-0.08, 0.6) node[left] {$12 \,\text{V}$};
    \end{tikzpicture}}
    …另外三張相同寫法…
```

## 9. 線圈與鐵心

繞向決定磁通方向，畫反一組線圈，互感的正負和答案就跟著變，而整頁縮圖看不出來。所以先放大原稿，逐個線圈看清楚兩件事，再動手畫：

- 從線圈**左端**那條線進去，鐵心**前側**的線往上走用 `\coilup`，往下走用 `\coildown`。左端的線直接連到前側導線的是往上；左端的線走到鐵心下緣就不見（從背面上去）的是往下。
- 前側有幾條線，就是幾匝。

`\coilup[匝距]{名稱}{起點 x}{匝數}{鐵心半高}` 只畫看得到的線，被鐵心擋住的背面不畫。鐵心中心在 y = 0，兩端的接點是 `(名稱-a)`、`(名稱-b)`。橫放的鐵心一律用這兩個指令，不要自己用弧線一段一段畫。

```latex
\begin{tikzpicture}
    % 兩支鐵心：L1 往上、L2 往下
    \draw[thick] (0, 0.35) -- (2.5, 0.35) arc[start angle=90, end angle=-90, x radius=0.12, y radius=0.35] -- (0, -0.35);
    \draw[thick] (0, 0) ellipse [x radius=0.12, y radius=0.35];
    \draw[thick] (5.9, 0.35) -- (3.5, 0.35) arc[start angle=90, end angle=270, x radius=0.12, y radius=0.35] -- (5.9, -0.35);
    \draw[thick] (5.9, 0) ellipse [x radius=0.12, y radius=0.35];
    \coilup{L1}{0.45}{4}{0.35}
    \coildown{L2}{4.15}{3}{0.35}
    \draw[thick] (L1-a) -- ++(0, -1.05) coordinate (a) (L2-b) -- ++(0, -1.05) coordinate (b);
    \draw[thick] (L2-a) -- ++(0, -0.45) coordinate (p) -- (p -| L1-a) (L1-b) -- ++(0, -0.75) coordinate (q) -- (q -| L2-b);
    \fill (p -| L1-a) circle (2pt) (q -| L2-b) circle (2pt);
    \draw[thick, fill=white] (a) circle (2pt) node[right=2pt] {a} (b) circle (2pt) node[right=2pt] {b};
    \node at (1.2, 0.8) {$L_1$};
    \node at (4.7, 0.8) {$L_2$};
    \draw[<->] (2.4, 0.6) to[bend left=35] node[above] {$M$} (3.6, 0.6);
\end{tikzpicture}
```

磁通方向（詳解用）：電流從左端流入，`\coilup` 的磁通向左，`\coildown` 的磁通向右。

環形和直立的鐵心不能用 `\coilup`，照下面的方式自己畫。程式核對不了這種圖的繞向，所以要加註 `% [待確認] 填充第 21 題 線圈繞向`，交付時請老師對照。前側導線橫跨鐵心，內緣和外緣各用小弧線繞到背面：

```latex
\begin{tikzpicture}[line cap=round]
    \fill[cyan!20, even odd rule] (0, 0) circle (1.7) (0, 0) circle (1.1);
    \draw (0, 0) circle (1.7) (0, 0) circle (1.1);
    \draw[dashed] (0, 0) circle (1.4);              % 平均磁路
    \foreach \s in {-1, 1} {                        % 左右對稱的兩組線圈，各 3 匝
        \begin{scope}[xscale=\s, thick]
            \draw (3.1, 0.47) -- (1.0, 0.47) to[out=180, in=180, looseness=2] (1.05, 0.33);
            \draw (1.67, 0.31) to[out=0, in=0, looseness=2] (1.7, 0) -- (1.1, 0) to[out=180, in=180, looseness=2] (1.09, -0.14);
            \draw (1.69, -0.16) to[out=0, in=0, looseness=2] (1.63, -0.47) -- (1.0, -0.47) to[out=180, in=180, looseness=2] (0.92, -0.6);
            \draw (3.1, -0.77) -- (1.515, -0.77);
        \end{scope}}
    \node[above] at (-2.8, 0.47) {$N_1$};
    \node[above] at (2.8, 0.47) {$N_2$};
    \draw[->] (-3.0, 0.2) -- node[below] {$I_1$} (-2.3, 0.2);
\end{tikzpicture}
```

## 10. 比對方法

電路圖是最容易出錯、也最難從整頁縮圖看出錯誤的地方。每張圖用 `crop.py` 把原稿和成品並排放大，分兩步看：

1. 只看原稿，列出每個元件與標示：名稱、數值、兩端接到哪裡、極性或方向，**包括每一個電流、電壓箭頭**。標示寫進 `recheck.txt` 的「圖：」那一行，讓 `verify.py` 檢查有沒有漏。
2. 只看成品，再列一份，逐列比較。

接著逐張看放大的成品圖，照第 1 節檢查標籤。`build.py` 只抓得到文字，元件互相重疊和超出欄寬要靠眼睛看。

有線圈的題目，只看原稿放大圖判斷繞向，不要看自己畫的圖，再和成品比對；橫放鐵心的結果寫進 `recheck.txt` 的「繞向：」。

最後照 `verify.py` 開頭的規則數黑點和正負號。先數原稿，寫進 `recheck.txt` 的「接點：」，再數成品。

特別留意：線圈繞向、電池正負極、變壓器極性點、電流箭頭、二極體方向、NPN 與 PNP、OPA 的 + 和 − 端、反相圓圈、接點有沒有漏。
