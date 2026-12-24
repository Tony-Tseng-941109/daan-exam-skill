# 大安高工段考卷製作 skill

給老師用的 Claude skill。上傳 Word、PDF、照片或手寫的考卷，轉成大安高工格式的題目卷與詳解 PDF。

適用電機、電子、控制、資訊、冷凍空調等專業科目與數學。

> 這是個人製作的工具，不是學校官方發布。

## 功能

- 套用學校卷頭：適用／不適用班級、六種繳交方式，頁首自動左右填滿
- 重畫電路圖、波形與函數圖
- 填充格號、作答留白、選項欄數自動處理
- 二次判讀並逐題比對，沒通過就不會輸出；附檢查紀錄
- 繳交方式含「答案紙」時，自動附上空白答案紙
- 列出已更正的錯字，影響題意的問題交給老師決定
- 題目卷確認後，再製作答案與詳解

## 安裝

1. 到 [Releases](../../releases/latest) 下載 `daan-exam.zip`，不要解壓縮。
2. 登入 [claude.ai](https://claude.ai)，在「設定 → 功能」開啟「程式執行與檔案建立」。
3. 上傳 `daan-exam.zip`。依介面版本，位置在「Plugins → Add → Upload plugin」或「Customize → Skills → ＋ → Upload a skill」。

> **不要只把 GitHub 網址貼給 AI。** AI 只讀網頁時拿不到範本和檢查程式，會自己重寫一份，格式和內容都可能出錯。一定要上傳 zip。

完整步驟見 [老師使用說明.pdf](老師使用說明.pdf)。

## 使用

開新對話、上傳考卷，然後輸入：

```text
請幫我把這份考卷做成正式段考卷。
```

## 注意

- 送印前請核對題目、數值、電路圖與配分。
- 詳解由 AI 解題，答案請自行確認。
- 考題在考試前屬於機密，不要分享對話連結。
- 原稿不要包含學生姓名、座號、成績。
- 預設紙張為 ISO B4（250×353 mm），學校用 JIS B4 時請告訴 Claude。

## 檔案

| 路徑 | 內容 |
|---|---|
| `daan-exam/SKILL.md` | 製作流程 |
| `daan-exam/references/` | 題目卷、電路圖、詳解的寫法 |
| `daan-exam/scripts/` | 轉檔、裁圖、編譯檢查、比對、產生答案紙 |
| `daan-exam/assets/` | 考卷範本與 LaTeX 類別檔 |

## 授權

本專案以 [MIT](LICENSE) 授權。`daan-exam/assets/tex/` 內的下列檔案來自其他作者，未經修改，依各自的授權散布：

| 檔案 | 授權 |
|---|---|
| `xeCJK.sty`、`xeCJK.cfg`、`ctexhook.sty` | [LPPL 1.3c](https://www.latex-project.org/lppl/lppl-1-3c/)，完整套件見 [CTeX-org/ctex-kit](https://github.com/CTeX-org/ctex-kit) |
| `ulem.sty` | 作者 Donald Arseneau，條款見檔案內說明 |
