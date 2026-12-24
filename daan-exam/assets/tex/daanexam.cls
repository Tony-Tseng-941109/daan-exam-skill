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
\ProvidesClass{daanexam}[2026/12/25 v2.1 Da-An Vocational HS exam class (skill)]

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

\newcommand{\blank}[1]{\underline{\hspace{30pt}\textcolor{black!50}{(#1)}\hspace{30pt}}}  % 填空格號
% \sidefig{圖寬}{題文}{圖}：小圖放在題目右側，題文自動使用剩餘寬度
\newcommand{\sidefig}[3]{%
    \begin{minipage}[t]{\dimexpr\linewidth-#1-12pt\relax}\strut #2\end{minipage}\hfill
    \begin{minipage}[t]{#1}\vspace{0pt}\centering #3\end{minipage}\par}
\newcommand{\vblank}{\par\vspace{45pt plus 80pt minus 20pt}}      % 計算題留白
\newcommand{\sblank}{\par\vspace{8pt plus 30pt minus 4pt}}        % 觀念題留白
\ifShowAnswer\else\ifAnswerSheet\raggedbottom\else\flushbottom\fi\fi
% 詳解：分數不碰到上下行；同一題的文字和附圖盡量不拆到兩欄
\ifShowAnswer
    \AtBeginDocument{\lineskip=5pt\lineskiplimit=4pt\interlinepenalty=10000\@beginparpenalty=10000\raggedcolumns}
\fi
% \begin{enumerate}[\AnsLine 1.]：答案線在題號前，一位數和兩位數題號的線都對齊
\newcommand{\AnsLine}{\underline{\hspace{60pt}}\ifnum\value{enumi}<10 \phantom{1}\fi\ }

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
\chead{\daan@headline}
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
