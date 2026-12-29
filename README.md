<div align="center">

# Murmura

**Rehearse real situations with a small cast of AI people, inside the coding agent you already use.**

用你已經有嘅 AI agent，喺現實行動之前，細細規模模擬一次。

[![License](https://img.shields.io/badge/license-AGPL--3.0--or--later-orange)](LICENSE)
[![CI](https://github.com/destinyfrancis/Murmura/actions/workflows/ci.yml/badge.svg)](https://github.com/destinyfrancis/Murmura/actions/workflows/ci.yml)

[English](#english) · [中文](#中文)

</div>

---

<a id="english"></a>

## What it does

You describe a situation. Your agent interviews you, sets up the people involved, and lets **separate agents** play them
turn by turn. They hear each other, react, change their minds or refuse to. You get one page: what kept happening, where
it turned, one small thing to try, and a few predictions to check later.

| Kind | For example |
|---|---|
| Dating | Are they shy or not interested? Should I ask directly? |
| Marriage | Why does the same argument keep coming back? |
| Work | How do I ask for a raise, and who will block it? |
| Business | Can these two partners still agree on anything? |
| Public message | Which version of this price notice loses fewer members? |
| Story | Who breaks first when the refugees reach the gate? |

No API key, server or packages. You need Python 3.9+ and Claude Code, Antigravity, or another agent that can read files,
run commands and start subagents. Runs use your normal plan.

## Start

**Any agent:** open this folder and say what is going on.

```bash
git clone https://github.com/destinyfrancis/Murmura.git
```

> Simulate this for me: my partner goes quiet whenever we argue about housework.

**Claude Code, in every project:**

```bash
claude plugin marketplace add destinyfrancis/Murmura
```

```bash
claude plugin install murmura@murmura
```

**Antigravity, in another project:** copy `.agents/skills/murmura` into that project's `.agents/skills/`.

## How a simulation runs

1. **Interview.** One question at a time, 5 to 8 in total. Skip any. Paste messages if you like.
2. **Check the material.** Facts, feelings and unknowns are listed separately. You correct them.
3. **Play.** Each person gets a fresh agent that sees only what that person could know. It offers three things the person
   might do, and the script draws one, so you do not always get the politest story.
4. **Change one thing.** A kinder or harsher reading of the other person, or another way of saying it.
5. **Report.** With private thoughts, turning points and a list of what was assumed.
6. **Come back.** Say what really happened. Murmura keeps score, wrong answers included.

| Size | What runs | Use it when |
|---|---|---|
| Quick | One agent plays everyone. Marked as not passing | You want a rough idea |
| Standard | About 10 to 12 separate turns, around 280,000 tokens in Claude Code | Most questions |
| Deep | 3 versions, 3 times the cost. Always asks first | The main unknown could change everything |

## What makes a run count

Every report opens with the result of four checks. If one fails, the report says so at the top.

- **People** come from your material. Guesses are marked.
- **Interaction** is real: people react to each other's words.
- **Information** stays private: nobody knows what they should not.
- **Your material** matters: just anyone in that role would have reacted differently.

Passing means the process was sound. It does **not** mean the prediction is right.

## Does it work?

Honestly: as practice, promising; as a source of better advice or predictions, **not shown yet**. We tested it on
29 December 2026, on a very small scale:

- **Better advice?** Judges who did not know which was which preferred one direct AI answer 17 times out of 24, and the
  simulation 7 times. Only business came out ahead (3 of 4 votes, one case). The other five kinds are marked
  **experimental**.
- **Better predictions?** On five real conflicts with known outcomes, the simulation was right once. Asking the same model
  directly was right 11 times out of 15.
- **Do runs pass the checks?** 3 of 6 example runs passed. The other three just missed.

Details, including what we changed along the way, are in [docs/evaluation.md](docs/evaluation.md).

## Limits

- You tell one side of the story. The other person is a sketch, not them.
- AI people tend to be more reasonable than real ones.
- Files stay in `simulations/` on your computer, but the text goes to the AI model you use. Use made-up names.
- In Antigravity, runs count towards your model quota. Do not start many at once.
- Not therapy, legal, medical or investment advice. Couples are adults only. If there is violence, threats or control,
  Murmura stops and points to help.

## The earlier Murmura

The full workbench with a web app, OASIS engine and forecasting is kept at the tag
[`legacy-workbench`](https://github.com/destinyfrancis/Murmura/tree/legacy-workbench). It is no longer maintained.

## Credits

The design borrows ideas, not code, from [Concordia](https://github.com/google-deepmind/concordia) (a game master),
[TinyTroupe](https://github.com/microsoft/TinyTroupe) (drawing actions outside the model),
[Sotopia](https://github.com/sotopia-lab/sotopia) (private goals) and
[genagents](https://github.com/joonspk-research/genagents) (people built from interviews).
[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [AGPL-3.0-or-later](LICENSE)

---

<a id="中文"></a>

## 做到啲咩

你講低件事，agent 會逐條問題訪問你，跟住由**各自獨立嘅 agent** 扮演入面嘅人，一句一句互動。佢哋會聽到對方講咩、會反應、會改變主意，亦會死都唔肯改。最後得一頁結果：咩模式重複出現、喺邊度轉折、可以試嘅一小步，同埋幾個日後可以對答案嘅預測。

| 種類 | 例子 |
|---|---|
| 戀愛 | 佢係慢熱定係冇興趣？我應唔應該直接問？ |
| 婚姻 | 點解成日為同一件事嘈？ |
| 工作 | 點開口加人工，邊個會卡住？ |
| 商業 | 兩個拍檔仲有冇得傾？ |
| 公開訊息 | 邊個版本嘅加價通告少啲人走？ |
| 故事 | 難民去到城門，邊個會先頂唔順？ |

唔使 API key、伺服器或者安裝套件。需要 Python 3.9+，同埋 Claude Code、Antigravity 或者其他識讀檔案、行指令、開 subagent 嘅 agent。用你本身嘅計劃額度。

## 開始

**任何 agent：** 打開呢個資料夾，直接講發生咩事。

```bash
git clone https://github.com/destinyfrancis/Murmura.git
```

> 幫我模擬下：每次為家務嘈交，另一半就收聲。

**Claude Code，喺所有 project 都用到：**

```bash
claude plugin marketplace add destinyfrancis/Murmura
```

```bash
claude plugin install murmura@murmura
```

**Antigravity，喺其他 project 用：** 將 `.agents/skills/murmura` 抄去嗰個 project 嘅 `.agents/skills/`。

## 一次模擬點行

1. **訪問：** 每次一條，總共 5 至 8 條，條條都可以跳過，亦可以貼對話紀錄。
2. **對資料：** 事實、感受、未知分開列，你改啱先開始。
3. **互動：** 每個人由全新 agent 扮，只見到嗰個人應該知嘅嘢。佢提出三個可能反應，由程式抽一個，咁就唔會次次都係最有禮貌嗰個版本。
4. **換條件：** 將對方諗得好啲或者差啲，或者換另一種講法，再行一次。
5. **報告：** 包括冇講出口嘅諗法、轉捩點，同埋有邊啲係假設。
6. **返嚟對答案：** 話返實際發生咩事，估錯都會照記。

| 規模 | 會行啲咩 | 幾時用 |
|---|---|---|
| 快速 | 一個 agent 扮晒所有人，報告會標明不合格 | 想有個粗略概念 |
| 標準 | 大約 10 至 12 個獨立回合，Claude Code 約用 28 萬 tokens | 大部分情況 |
| 深入 | 3 個版本，3 倍用量，一定會先問你 | 最大嘅未知可以改變成個結果 |

## 點先算合格

每份報告一開頭就顯示四項檢查，有一項唔過，就會寫明不合格。

- **人物**根據你嘅資料建立，估嘅部分會標明。
- **互動**係真：人物回應對方講過嘅嘢。
- **資訊**保密：冇人知道唔應該知嘅事。
- **你嘅資料**有影響：換個同樣身份嘅普通人，第一個反應會唔同。

合格代表過程可靠，**唔代表**預測準確。

## 有冇用？

坦白講：用嚟練習同睇清相處模式，有潛質；用嚟攞更好嘅建議或者預測，**暫時未證明到**。2026 年 12 月 29 日做過一次好細規模嘅測試：

- **建議有冇好啲？** 評審唔知邊份係邊份，24 票入面 17 票揀直接問一次 AI，7 票揀模擬。只有商業贏（一個個案，4 票攞 3 票），其餘 5 種標明**實驗**。
- **預測有冇準啲？** 5 個有真實結果嘅衝突，模擬中 1 個；同一個 model 直接答，15 次中 11 次。
- **過唔過到檢查？** 6 個例子有 3 個合格，其餘 3 個僅僅未達標。

詳情同中途改過啲咩，睇 [docs/evaluation.md](docs/evaluation.md)。

## 限制

- 你講嘅係一面之詞，模擬入面嘅對方只係素描，唔係本人。
- AI 扮嘅人通常比真人講道理。
- 檔案留喺你部電腦嘅 `simulations/`，但內容會傳去你用緊嘅 AI 模型，請用假名。
- 喺 Antigravity 行會用你嘅 model 額度，唔好一次過開好多個。
- 唔係心理治療、法律、醫療或者投資意見。情侶同夫妻模擬只限成年人。有暴力、威脅或者操控，Murmura 會停低並指向求助途徑。

## 舊版 Murmura

有網頁介面、OASIS 引擎同預測功能嘅完整版本，保留喺 tag [`legacy-workbench`](https://github.com/destinyfrancis/Murmura/tree/legacy-workbench)，唔再維護。
