% ============================================================
% daanexam.cls — 大安高工段考試卷文件類別（skill 版）
%
% 用法：
%   \documentclass{daanexam}            % 題目卷
%   \documentclass[answer]{daanexam}    % 詳解（標題顯示紅字「答案 Answer」）
%   \documentclass[sheet]{daanexam}     % 空白答案紙（由 sheet.py 產生）
%   紙張選項：b4paper（預設，ISO B4 250x353）、jisb4paper（JIS B4 257x364）、a4paper、a3paper
%
% 導言區變數（以 \renewcommand 覆寫）：
%   \ExamYear \ExamSemester \ExamTurn \ExamSubject
%   \ExamClasses          適用班級
%   \nExamClasses         不適用班級（有填就改勾這一格）
%   \ExamSubmit           繳交方式：paper card sheet card+sheet exam+card exam+sheet
%   \ExamCode{編號}       左下頁尾編號（不需要就不寫）
% 正文第一行：\MakeExamHeader
% ============================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{daanexam}[2026/12/25 v2.4 Da-An Vocational HS exam class (skill)]

% ---------------- 類別選項 ---------------- %
\newif\ifShowAnswer
\ShowAnswerfalse
\DeclareOption{answer}{\ShowAnswertrue}
\newif\ifAnswerSheet
\AnswerSheetfalse
\DeclareOption{sheet}{\AnswerSheettrue}
\DeclareOption{question}{\ShowAnswerfalse}
\newcommand{\daanexam@paper}{b4paper}
\DeclareOption{a3paper}{\renewcommand{\daanexam@paper}{a3paper}}
\DeclareOption{a4paper}{\renewcommand{\daanexam@paper}{a4paper}}
\DeclareOption{b4paper}{\renewcommand{\daanexam@paper}{b4paper}}
\DeclareOption{jisb4paper}{\renewcommand{\daanexam@paper}{b4j}}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
\PassOptionsToClass{12pt}{article}
\ProcessOptions\relax
\LoadClass{article}

% ---------------- 版面 ---------------- %
\RequirePackage[\daanexam@paper,top=2cm,bottom=2cm,left=1.27cm,right=1.27cm]{geometry}
\renewcommand{\baselinestretch}{1.15}

% ---------------- 套件 ---------------- %
\RequirePackage{amssymb}
\RequirePackage{amsmath}
\RequirePackage{tasks}
\RequirePackage{enumerate}
\RequirePackage[american, straightlabels]{circuitikz}
    \ctikzset{tr circle=true}              % 電晶體預設加外圈
    \ctikzset{transistors/fill=cyan!20}    % 電晶體外圈內填色
    \ctikzset{amplifiers/fill=cyan!20}     % 運算放大器填色
    \ctikzset{logic ports/fill=cyan!20}    % 邏輯閘填色
    \ctikzset{cute inductors}
    \ctikzset{diodes/scale=0.5}
    \ctikzset{inductors/coils=4}
    \ctikzset{resistors/scale=0.65}
    \ctikzset{capacitors/scale=0.65}
    \ctikzset{batteries/scale=0.9}
    \ctikzset{sources/scale=0.9}
    \tikzset{vmeter/.style={rmeterwa, t=V}}
    \tikzset{ameter/.style={rmeterwa, t=A}}
    \tikzset{ometer/.style={rmeterwa, t=$\Omega$}}
    \tikzset{gmeter/.style={rmeterwa, t=G}}
    \usetikzlibrary{arrows.meta, calc, shapes.geometric}
    \tikzset{>=Latex}

% ---------------- 字型 ---------------- %
% 雲端環境用系統字型「Noto Serif CJK TC」；個人電腦可用 NotoSerifCJKtc 的 otf 檔
\RequirePackage{xeCJK}
\IfFontExistsTF{Noto Serif CJK TC}{%
    \setCJKmainfont{Noto Serif CJK TC}
    \setCJKsansfont{Noto Serif CJK TC}
    \setCJKmonofont{Noto Serif CJK TC}
}{%
    \setCJKmainfont{NotoSerifCJKtc}[Extension=.otf, UprightFont=*-Regular, BoldFont=*-Bold]
    \setCJKsansfont{NotoSerifCJKtc}[Extension=.otf, UprightFont=*-Regular, BoldFont=*-Bold]
    \setCJKmonofont{NotoSerifCJKtc}[Extension=.otf, UprightFont=*-Regular]
}

\RequirePackage{multicol}
\RequirePackage{lastpage}
\RequirePackage{graphicx}
\RequirePackage{fancyhdr}
\RequirePackage[normalem]{ulem}
\RequirePackage{array}
\RequirePackage{booktabs}
\RequirePackage{multirow}
\RequirePackage{makecell}
\RequirePackage{harpoon}

% ---------------- 自訂指令 ---------------- %
\newcommand{\options}[5]{
\begin{tasks}[label=(\Alph*), label-align=right, label-offset={5pt}, label-width={10mm}, item-indent=22pt,column-sep=-15pt](#1)
    \task #2
    \task #3
    \task #4
    \task #5
\end{tasks}
}

% \autooptions{A}{B}{C}{D}：依最寬選項自動選 4 / 2 / 1 欄
\newlength{\optMaxWd}
\newlength{\optTmpWd}
\newlength{\optColWd}
\newcommand{\optMeasure}[1]{%
    \settowidth{\optTmpWd}{#1}%
    \ifdim\optTmpWd>\optMaxWd \setlength{\optMaxWd}{\optTmpWd}\fi
}
\newcommand{\autooptions}[4]{%
    \setlength{\optMaxWd}{0pt}%
    \optMeasure{#1}\optMeasure{#2}\optMeasure{#3}\optMeasure{#4}%
    \setlength{\optColWd}{\optMaxWd}%
    \addtolength{\optColWd}{22pt}%
    \addtolength{\optColWd}{1.5em}%
    \ifdim 4\optColWd<\linewidth \def\optCols{4}%
    \else\ifdim 2\optColWd<\linewidth \def\optCols{2}%
    \else \def\optCols{1}%
    \fi\fi
    \expandafter\options\expandafter{\optCols}{#1}{#2}{#3}{#4}%
}

\newcommand{\pll}{\kern 0.56em/\kern -0.8em /\kern 0.56em}   % 並聯
\newcommand{\phasor}[2]{#1 \angle #2^\circ}                   % 相量
\newcommand{\abs}[1]{\left| #1 \right|}                       % 絕對值
\newcommand\vect[1]{\overrightharp{\vphantom{T}\,#1\,}}       % 向量，下標寫外面

% \blank{1}：填空格號。答案線可伸縮，由它吸收同一行的空白，字距才不會被撐開
\newcommand{\daan@line}{\nobreak\leaders\hrule height -5.4pt depth 5.8pt\hskip 30pt plus 30pt minus 6pt\relax}
\newcommand{\blank}[1]{\ifmmode\underline{\hspace{30pt}\textcolor{black!50}{(#1)}\hspace{30pt}}\else
    \leavevmode\ifdim\lastkern>0pt\ifdim\lastkern<20sp\hfil\penalty200\hfilneg\fi\fi   % 前面是中文字（xeCJK 的記號）才可換行，左引號後面不可；換行時上一行靠左，不撐開字距
    \null\daan@line\nobreak
    \begingroup\setbox0\hbox{\textcolor{black!50}{(#1)}}%
    \hbox to \wd0{\rlap{\copy0}\leaders\hrule height -5.4pt depth 5.8pt\hfill}\endgroup
    \daan@line\null\fi}
% \sidefig{圖寬}{題文}{圖}：小圖放在題目右側，題文自動使用剩餘寬度
\newcommand{\sidefig}[3]{%
    \begin{minipage}[t]{\dimexpr\linewidth-#1-12pt\relax}\strut #2\end{minipage}\hfill
    \begin{minipage}[t]{#1}\vspace{0pt}\centering #3\end{minipage}\par}
\newcommand{\vblank}{\par\vspace{45pt plus 80pt minus 20pt}}      % 計算題留白
\newcommand{\sblank}{\par\vspace{12pt plus 30pt minus 4pt}}        % 觀念題留白
\ifShowAnswer\else\ifAnswerSheet\raggedbottom\else\flushbottom\fi\fi
\binoppenalty=9000   % 2.5 \times 10^5 這類數字不從乘號斷成兩行
% 大題標題下的作答說明：和第一題留出間距。原稿是粗體就寫 \secnote{\textbf{…}}
\newcommand{\secnote}[1]{\par\noindent #1\par\vspace{8pt}}
% \begin{onsheet} … \end{onsheet}：題目只印在答案紙。題目卷不印出，但照樣參加比對；sheet.py 會把內容搬到答案紙
\NewDocumentEnvironment{onsheet}{+b}{\ifAnswerSheet #1\fi}{}
% 題幹內的數條敘述：\begin{stmts} \stm{①} … \stm{②} … \end{stmts}，編號照原稿，換行後對齊文字
\xeCJKDeclareCharClass{CJK}{"2460 -> "2473}
\newenvironment{stmts}{\par\leftskip=1.7em\parindent=0pt\relax}{\par}
\newcommand{\stm}[1]{\par\leavevmode\hspace*{-1.7em}\makebox[1.7em][l]{#1}\ignorespaces}
% 線圈：#1 匝距（預設 0.45）、#2 名稱、#3 起點 x、#4 匝數、#5 鐵心半高；鐵心中心在 y=0，背面的線不畫
% \coilup：前側導線由下往上（起點在前側）；\coildown：前側導線由上往下（起點在背面）
% 兩端都在鐵心下緣，名稱是 (名稱-a)、(名稱-b)，由左到右
\newcommand{\coilup}[5][0.45]{%
    \coordinate (#2-a) at (#3,-#5); \coordinate (#2-b) at ({#3+(#4-.5)*#1},-#5);
    \foreach \daan@i in {1,...,#4} {
        \draw[thick] ({#3+(\daan@i-1)*#1},-#5) -- ++(0,{2*#5}) -- ++(0,.05) arc[start angle=180, end angle=0, radius={#1/4}] -- ++(0,-.05);
        \ifnum\daan@i<#4 \draw[thick] ({#3+(\daan@i-.5)*#1},-#5) -- ++(0,-.05) arc[start angle=180, end angle=360, radius={#1/4}] -- ++(0,.05);\fi}}
\newcommand{\coildown}[5][0.45]{%
    \coordinate (#2-a) at (#3,-#5); \coordinate (#2-b) at ({#3+(#4-.5)*#1},-#5);
    \foreach \daan@i in {1,...,#4} {
        \draw[thick] ({#3+(\daan@i-1)*#1},#5) -- ++(0,.05) arc[start angle=180, end angle=0, radius={#1/4}] -- ++(0,-.05) -- ++(0,{-2*#5});
        \ifnum\daan@i<#4 \draw[thick] ({#3+(\daan@i-.5)*#1},-#5) -- ++(0,-.05) arc[start angle=180, end angle=360, radius={#1/4}] -- ++(0,.05);\fi}}
% 詳解：分數不碰到上下行；同一題的文字和附圖盡量不拆到兩欄
\ifShowAnswer
    \setlength{\columnsep}{24pt}    % 兩位數題號會往左凸出，欄距要夠寬才不會黏到左欄
    % 頁尾放不下幾行內容時，「詳解」標題跟著換到下一頁
    \let\daan@subsub\subsubsection
    \renewcommand{\subsubsection}{\par\penalty-100
        \ifdim\dimexpr\pagegoal-\pagetotal\relax<110pt \newpage\fi\daan@subsub}
    % 一行只剩長算式放不下時，右邊留白，不撐開字距
    \AtBeginDocument{\rightskip=0pt plus 4em\relax\@rightskip=\rightskip}
    \AtBeginDocument{\lineskip=5pt\lineskiplimit=4pt\interlinepenalty=10000\@beginparpenalty=10000\raggedcolumns}
\fi
% \begin{enumerate}[\AnsLine 1.]：答案線在題號前，一位數和兩位數題號的線都對齊
\newcommand{\AnsLine}{\underline{\hspace{60pt}}\ifnum\value{enumi}<10 \phantom{1}\fi\ }

% \uline{中文}：ulem 的底線文字整段不能換行，會把同一行的字距撐開，所以在中文字之間加上可換行的位置
\NewCommandCopy\daan@uline\uline
\newcommand{\daan@ulbreak}{\hskip 0pt plus .8pt\relax}
\ExplSyntaxOn
\tl_new:N \l__daan_ul_tl
\cs_new_protected:Npn \__daan_uline:n #1
  {
    \tl_set:Nn \l__daan_ul_tl {#1}
    \prg_replicate:nn {2}
      {
        \regex_replace_all:nnN
          { ([\x{3400}-\x{9FFF}])([\x{3400}-\x{9FFF}]) }
          { \1\c{daan@ulbreak}\2 } \l__daan_ul_tl
      }
    \exp_args:NV \daan@uline \l__daan_ul_tl
  }
\cs_new_eq:NN \daan@ul@main \__daan_uline:n
\ExplSyntaxOff
\DeclareRobustCommand{\uline}[1]{\daan@ul@main{#1}}

% 比例式 2 : 1 不在冒號處換行
\mathchardef\daan@colonchar="003A
\begingroup\lccode`\~=`\:\lowercase{\endgroup\def\daan@colon{\def~{\mathrel{\daan@colonchar}\nobreak}}}
\AtBeginDocument{\daan@colon\mathcode`\:="8000 }
\tikzset{every picture/.append style={/utils/exec={\mathcode`\:="303A\relax}}}   % 圖內維持原設定，否則舊版 TikZ 會卡死

% ---------------- 考卷變數 ---------------- %
\newcommand{\ExamYear}{??}
\newcommand{\ExamSemester}{?}
\newcommand{\ExamTurn}{??}
\newcommand{\ExamSubject}{??}
\newcommand{\ExamClasses}{}
\newcommand{\nExamClasses}{}
\newcommand{\ExamSubmit}{paper}
\newcommand{\ExamCode}[1]{\lfoot{編號：#1}}

% ---------------- 頁首：左右自動填滿 ---------------- %
\newlength{\daan@rem}
\newcommand{\daan@tick}[2]{$\ifnum\strcmp{#1}{#2}=0 \blacksquare\else\square\fi$}
\newcommand{\daan@headline}{%
    \edef\daan@scope{\ifnum\strcmp{\nExamClasses}{}=0 in\else ex\fi}%
    \settowidth{\daan@rem}{【請務必擇一勾選】$\square$適用班級：或 $\square$不適用班級：\ExamClasses\nExamClasses}%
    \setlength{\daan@rem}{\dimexpr\textwidth-\daan@rem\relax}%
    \ifdim\daan@rem<30pt
        \typeout{>>> HEADER too long: \the\daan@rem}%
    \fi
    \hbox to \textwidth{【請務必擇一勾選】\daan@tick{\daan@scope}{in}適用班級：%
        \underline{\hspace{.2\daan@rem}\ExamClasses\hspace{.2\daan@rem}}或
        \daan@tick{\daan@scope}{ex}不適用班級：%
        \underline{\hspace{.3\daan@rem}\nExamClasses\hspace{.3\daan@rem}}\hss}%
}
\setlength{\headheight}{18pt}
\pagestyle{fancy}
\fancyhf{}
\chead{\daan@headline\ifAnswerSheet\ifnum\value{page}>1
    \makebox[0pt][r]{\raisebox{-27pt}[0pt][0pt]{\makebox[\textwidth][l]{\textbf{\daan@studentline}}}}\fi\fi}  % 答案紙每一頁都能認出是誰的
\cfoot{第\thepage 頁，共\pageref{LastPage} 頁}
\renewcommand{\headrulewidth}{0pt}

% ---------------- 考卷標題與學生資訊欄 ---------------- %
\newcommand{\daan@sub}[1]{\daan@tick{\ExamSubmit}{#1}}
\newcommand{\daan@studentline}{%
    班級：\underline{\hspace{70pt}}
    學生姓名：\underline{\hspace{70pt}}
    座號：\underline{\hspace{70pt}}}
\newcommand{\MakeExamHeader}{\ifAnswerSheet\daan@sheetheader\else\daan@examheader\fi}

% ---------------- 答案紙 ---------------- %
\newcommand{\daan@sheetheader}{%
\noindent
\begin{minipage}[c]{\dimexpr\textwidth-110pt\relax}
    \section*{市立大安高工\ExamYear 學年度第\ExamSemester 學期 \ \ExamTurn \quad 答案紙}
    \section*{科目：\ExamSubject}
\end{minipage}\hfill
\begin{tabular}{|>{\centering\arraybackslash}m{80pt}|}
    \hline \rule[-6pt]{0pt}{21pt}得分\\ \hline \rule{0pt}{46pt}\\ \hline
\end{tabular}
\vspace{8pt}
\section*{\daan@studentline}
\vspace{4pt}}

\newlength{\AnsCellHeight}\setlength{\AnsCellHeight}{60pt}   % 填充格高
\newlength{\AnsWorkHeight}\setlength{\AnsWorkHeight}{190pt}  % 計算題作答區高
\newlength{\daan@cw}
\newcounter{daan@n}
\newcommand{\daan@count}[1]{\setcounter{daan@n}{0}\@for\daan@x:=#1\do{\stepcounter{daan@n}}}
\newcommand{\daan@cells}[2]{\def\daan@row{}\@for\daan@x:=#2\do{%
    \expandafter\g@addto@macro\expandafter\daan@row\expandafter{\expandafter&\expandafter#1\expandafter{\daan@x}}}}
\newcommand{\daan@empty}[1]{}
\newcommand{\daan@plain}[1]{#1}
% \AnsChoice{1,2,…}：一列題號、一列答案，每列最多 10 題
\newcommand{\AnsChoice}[1]{\par\noindent{%
    \daan@count{#1}\setlength{\tabcolsep}{0pt}\renewcommand{\arraystretch}{1}%
    \setlength{\daan@cw}{\dimexpr(\textwidth-48pt-12\arrayrulewidth)/10\relax}%
    \daan@cells{\daan@plain}{#1}\let\daan@nos\daan@row
    \daan@cells{\daan@empty}{#1}%
    \edef\daan@spec{|>{\noexpand\centering\noexpand\arraybackslash}m{48pt}|*{\arabic{daan@n}}{>{\noexpand\centering\noexpand\arraybackslash}m{\the\daan@cw}|}}%
    \expandafter\tabular\expandafter{\daan@spec}\hline
    \rule[-6pt]{0pt}{21pt}題號\daan@nos\\ \hline
    \rule[-10pt]{0pt}{28pt}答案\daan@row\\ \hline
    \endtabular}\par\vspace{6pt}}
% \AnsBlank{(1),(2),…}：填充格子，題號在左上角，每列最多 4 格
\newcommand{\daan@fbox}[1]{\fbox{\begin{minipage}[t][\AnsCellHeight][t]{\dimexpr\daan@cw-\fboxrule\relax}\vspace{4pt}\hspace*{5pt}#1\end{minipage}}\kern-\fboxrule}
\newcommand{\AnsBlank}[1]{\par\nointerlineskip\noindent{%
    \setlength{\fboxsep}{0pt}\setlength{\daan@cw}{\dimexpr(\textwidth-\fboxrule)/4\relax}%
    \@for\daan@x:=#1\do{\expandafter\daan@fbox\expandafter{\daan@x}}}\par\nointerlineskip\vspace{-\fboxrule}}
% \AnsWork{1.}：計算題作答區
\newcommand{\AnsWork}[1]{\par\noindent{\setlength{\fboxsep}{0pt}%
    \fbox{\begin{minipage}[t][\AnsWorkHeight][t]{\dimexpr\textwidth-2\fboxrule\relax}\vspace{4pt}\hspace*{5pt}#1\end{minipage}}}\par\vspace{6pt}}

\newcommand{\daan@examheader}{%
\begin{minipage}{.6\textwidth}
    \section*{市立大安高工\ExamYear 學年度第\ExamSemester 學期 \ \ExamTurn}
\end{minipage}
\begin{minipage}{.4\textwidth}
\daan@sub{card}僅繳答案卡 $\;$ \daan@sub{sheet}僅繳答案紙\\
\daan@sub{card+sheet}答案卡及答案紙 $\;$ 一併繳回\\
\daan@sub{exam+card}試題及答案卡 \daan@sub{exam+sheet}試題及答案紙 $\;$ 一併繳回\\
\daan@sub{paper}僅在本試題作答
\end{minipage}
\vspace{7pt}
\section*{科目：\ExamSubject
\ifShowAnswer
    \quad \textcolor{red}{\Large \textbf{答案 Answer}}
\else
    \hfill\daan@studentline
\fi
}}

% 量測最後一頁剩餘空間，供 build.py 讀取
\AtEndDocument{\typeout{>>> LASTPAGE remaining: \the\dimexpr\pagegoal-\pagetotal\relax}}
\endinput
