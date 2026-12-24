# 電路圖與圖形

目錄：1 共同規則｜2 直流與電壓標示｜3 開關與儀表｜4 交流與變壓器｜5 電晶體｜6 運算放大器｜7 邏輯閘｜8 波形與函數圖｜9 比對方法

以下範例都能在這份範本直接編譯，可複製後修改。

## 1. 共同規則

- 縮放維持 1，不用 `scale`、`\scalebox` 縮小，否則字會變小。超出欄寬時縮短導線。
- 位置盡量用相對座標 `++(2, 0)`，方便調整。
- 一題一圖，放在該題下方，與題目包在同一個 `minipage`。
- 填色已由範本自動處理：電晶體、運算放大器、邏輯閘為淺藍色。交流電源要自己寫 `fill=cyan!20`。直流電源、多工器等方塊不填色。
- 標籤不可壓到導線、元件、電晶體外圈或其他標籤，壓到就移開標籤或加長導線。
- 接地用 `tlground`，沒有引線。會直接貼在橫線上時才用 `ground`。
- 接點 `*`、開路端子 `o` 照原稿。兩線交叉但不相接時，不要畫點。
- 輔助延長線用 `dashed`，尺寸箭頭用實線，箭頭樣式用預設值。

## 2. 直流與電壓標示

直流電壓源一律用 `battery1`，長線是正極。`to[battery1]` 起點為正，反過來時加 `invert`。

電壓標示用 `v=` 系列，不自己擺 + 和 −。由上往下畫時上端為正；`v_`、`v^` 選左右側，`v^<`、`v_<` 對調正負。電壓源在最左邊時，標示放左側。標示內有等號時，外面要加大括號，否則編譯錯誤。

```latex
\begin{circuitikz}
    \draw (0, 3) to[battery1, v_={$E = 12 \,\text{V}$}] ++(0, -3) coordinate (b);
    \draw (0, 3) to[R, l=$R_1$, a=$2 \,\Omega$, i>^=$I$] ++(3, 0) coordinate (t)
        to[R, l_=$R_2$, v^=$V_2$, *-*] ++(0, -3) -- (b);
    \draw (t) -- ++(2, 0) to[C, l_=$C$, v^=$V_C$] ++(0, -3) -- ++(-2, 0);
\end{circuitikz}
```

## 3. 開關與儀表

動作箭頭用弧線，方向和開關動作一致。儀表用 `vmeter`、`ameter`、`ometer`、`gmeter`；要標名稱時用 `to[rmeterwa, t=$V_1$]`。

```latex
\begin{circuitikz}
    \draw (0, 2) to[battery1, v_=$10 \,\text{V}$] ++(0, -2) coordinate (b);
    \draw (0, 2) to[nos, l=$S$] ++(1.6, 0) to[ameter] ++(1.6, 0) coordinate (t)
        to[L, l_=$L$, *-*] ++(0, -2) -- (b);
    \draw (t) -- ++(1.4, 0) to[vmeter] ++(0, -2) -- ++(-1.4, 0);
    \draw[->] (1.05, 2.55) to[bend left=30] (1.25, 1.9);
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

## 9. 比對方法

電路圖是最容易出錯、也最難從整頁縮圖看出錯誤的地方。每張圖用 `crop.py` 把原稿和成品並排放大，分兩步看：

1. 只看原稿，列出每個元件與標示：名稱、數值、兩端接到哪裡、極性或方向，**包括每一個電流、電壓箭頭**。標示寫進 `recheck.txt` 的「圖：」那一行，讓 `verify.py` 檢查有沒有漏。
2. 只看成品，再列一份，逐列比較。

特別留意：電池正負極、變壓器極性點、電流箭頭、二極體方向、NPN 與 PNP、OPA 的 + 和 − 端、反相圓圈、接點有沒有漏。
