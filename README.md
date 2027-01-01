# 數題數題 sped-math-worksheet

針對有特殊學習需求的學生設計的 AI Agent Skill：給一題數學題，做出 5 題只換數字的練習單。

![範例：左邊學生版，右邊教師版](examples/preview.png)

- **同一種題目**：題型、解法、步驟行數完全相同，只有數字不同。
- **挖空逐題增加**：第 1 題只填答案，之後一題比一題多填一點，最後一題幾乎都自己來。
- **學生版和教師版**：各一份 Word。學生版是虛線方框，教師版是紅色答案。
- **先驗算才出檔**：算錯、沒約分、題目重複、別行露出答案，都會停下來。
- **可以直接改**：分數、次方、根號是 Word 原生公式。

適用 Claude Code、Codex、Gemini CLI 等能讀 `SKILL.md` 並執行指令的 Agent。

## 安裝

需要 [Python](https://www.python.org/downloads/) 3.9 以上，用 Microsoft Word 開檔。字型是標楷體，電腦沒有時會換成別的字型。

1. 把整個資料夾放進 Agent 的 skills 資料夾（Claude Code：`~/.claude/skills/sped-math-worksheet`）。
2. 安裝套件：
   ```bash
   cd sped-math-worksheet
   pip install -r requirements.txt
   ```

## 使用

對 Agent 說：

> 數題數題 3x−5=10

或是貼一題的照片：

> 這題幫我出 5 題同類題

學生需要報讀時，多說一句「要報讀」，會再請 Agent 做一份可以點讀的網頁。網頁由 AI 製作，沒有固定版面，也沒有程式驗算，使用前請自己點過一遍。

## 目前做得到的範圍

整數、小數、分數、帶分數、次方、根號、絕對值的計算，一元一次方程式，以及用這些算式列式的應用題。

幾何圖形、統計圖表、聯立方程式、二次方程式還不支援，可以用 [spedmix.com](https://spedmix.com) 的網頁版「數題數題」。

應用題的題意程式驗不出來，上課前請自己看過一遍。

## 自己跑腳本

`examples/` 有兩份自編範例：

```bash
python scripts/build_sheet.py examples/兩步驟方程式.json --out out
python scripts/build_sheet.py examples/異分母分數相加.json --out out
```

JSON 的寫法見 [SKILL.md](SKILL.md)。

## 授權

僅供教學使用。老師可以免費用來備課、上課，也可以依教學需要調整。

其他情形（例如參加比賽、公開改作、商業使用），請先來信取得同意：spedmix2025@gmail.com

詳見 [LICENSE](LICENSE) 與[使用條款](https://spedmix.com/terms)。

範例題目為自編。用課本或考卷的題目做出來的練習單，請留在自己的課堂使用。
