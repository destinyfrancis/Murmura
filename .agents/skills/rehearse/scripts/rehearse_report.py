"""Turn a finished rehearsal into one self-contained HTML page."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

import rehearse_engine as engine

WORDS = {
    "en": {
        "limits": "These are simulated people, not a survey of real people. Use this to find weak spots and compare "
        "wording, not as a probability.",
        "advice": "Advice",
        "winner": "Option {id} did better with these people.",
        "close": "Too close to call. Do not choose on this result alone.",
        "compare": "How each option landed",
        "average": "average",
        "against": "against",
        "people": "Who said what",
        "assumed": "assumed person",
        "given": "described by you",
        "private": "Keeps to themselves",
        "trigger": "Set off by",
        "help": "Would help",
        "changes": "What to change",
        "revised": "Suggested text",
        "predictions": "Check these later",
        "by": "check by",
        "original": "Text shown",
        "health": "How far to trust this run",
        "guess": "{different} of {total} final stances differed from the quick guess made before the rehearsal.",
        "all_same": "Option {option}: everyone ended with the same stance. The cast may be too alike.",
        "nobody_moved": "Option {option}: nobody changed stance after hearing others. The later rounds added little.",
        "solo": "One agent played everyone, so the people are less independent.",
        "stances": ["strongly against", "against", "indifferent", "for", "strongly for"],
        "right": "right",
        "wrong": "wrong",
        "unclear": "unclear",
    },
    "zh-HK": {
        "limits": "以下係模擬人物，唔係真人調查。用嚟搵弱點同比較寫法，唔好當成機率。",
        "advice": "建議",
        "winner": "喺呢批人物入面，方案 {id} 反應較好。",
        "close": "差距太細，分唔到高低。唔好單靠呢個結果揀。",
        "compare": "各方案反應",
        "average": "平均",
        "against": "反對",
        "people": "邊個講咗咩",
        "assumed": "假設人物",
        "given": "由你描述",
        "private": "冇講出口",
        "trigger": "觸發字眼",
        "help": "點先會改觀",
        "changes": "要改嘅地方",
        "revised": "建議版本",
        "predictions": "之後返嚟對答案",
        "by": "核對日期",
        "original": "原文",
        "health": "呢次結果有幾可信",
        "guess": "{total} 個最終立場入面，有 {different} 個同模擬前嘅快速估計唔同。",
        "all_same": "方案 {option}：所有人最後立場一樣，人物可能太相似。",
        "nobody_moved": "方案 {option}：聽完其他人講之後冇人改變立場，後面嘅回合幫助唔大。",
        "solo": "所有人物由同一個 agent 扮演，獨立性較低。",
        "stances": ["強烈反對", "反對", "冇所謂", "支持", "強烈支持"],
        "right": "估中",
        "wrong": "估錯",
        "unclear": "未清楚",
    },
}

STYLE = """
:root{color-scheme:light;--ink:#161616;--soft:#5c5c5c;--line:#d9d9d9;--hot:#c2410c}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);
  font:16px/1.6 -apple-system,"PingFang HK","Noto Sans TC","Segoe UI",sans-serif}
main{max-width:880px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:28px;line-height:1.3;margin:0 0 4px}h2{font-size:19px;margin:40px 0 12px}h3{font-size:16px;margin:0}
p{margin:8px 0}.soft{color:var(--soft);font-size:14px}.lead{font-size:18px}
.note{border-left:3px solid var(--hot);padding:4px 14px;margin:20px 0}
.card{border:1px solid var(--line);border-radius:6px;padding:16px;margin:12px 0;overflow-wrap:anywhere}
.row{display:flex;gap:12px;flex-wrap:wrap;align-items:baseline;justify-content:space-between}
.scale{position:relative;height:30px;margin:12px 8px 4px}
.scale:before{content:"";position:absolute;left:0;right:0;top:14px;border-top:1px solid var(--line)}
.scale i{position:absolute;top:7px;width:15px;height:15px;margin-left:-7px;border-radius:50%;background:var(--ink)}
.scale i.no{background:var(--hot)}
.ends{display:flex;justify-content:space-between}
pre{white-space:pre-wrap;font:inherit;margin:0}.no{color:var(--hot)}li{margin:6px 0}
"""


def _tag(name: str, text: Any, css: str = "") -> str:
    attribute = f' class="{css}"' if css else ""
    return f"<{name}{attribute}>{escape(str(text))}</{name}>"


def _scale(stances: dict[str, int], names: dict[str, str], words: dict[str, Any]) -> str:
    dots, used = [], {}
    for persona, stance in stances.items():
        shift = used.get(stance, 0)
        used[stance] = shift + 1
        label = escape(f"{names[persona]}: {words['stances'][stance + 2]}", quote=True)
        css = ' class="no"' if stance < 0 else ""
        left = (stance + 2) * 25
        side = -1 if stance == 2 else 1  # keep the last column inside the page
        dots.append(f'<i{css} style="left:calc({left}% + {side * shift * 18}px)" title="{label}"></i>')
    ends = _tag("span", words["stances"][0]) + _tag("span", words["stances"][4])
    return f'<div class="scale">{"".join(dots)}</div><div class="ends soft">{ends}</div>'


def _option_card(result: dict[str, Any], names: dict[str, str], words: dict[str, Any]) -> str:
    against = ", ".join(names[p] for p in result["against"])
    tail = f" · {words['against']}: {against}" if against else ""
    head = _tag("h3", result["id"]) + _tag("span", f"{words['average']} {result['average']:+.1f}{tail}", "soft")
    return f'<div class="card"><div class="row">{head}</div>{_scale(result["stances"], names, words)}</div>'


def _person_card(run: Path, setup: dict[str, Any], persona: dict[str, Any], words: dict[str, Any]) -> str:
    head = _tag("h3", f"{persona['name']} · {persona['role']}") + _tag("span", words[persona["basis"]], "soft")
    parts = [f'<div class="card"><div class="row">{head}</div>']
    for option in setup["options"]:
        for number in range(1, setup["rounds"] + 1):
            reply = engine.read_json(run / "rounds" / f"{option['id']}-{number}.json")["replies"][persona["id"]]
            stance = _tag("strong", words["stances"][reply["stance"] + 2], "no" if reply["stance"] < 0 else "")
            label = _tag("span", option["id"] + str(number), "soft")
            parts.append(f"<p>{label} {stance} {escape(reply['says'])}</p>")
            extras = [("private", "thinks"), ("trigger", "trigger"), ("help", "would_help")]
            line = " · ".join(f"{words[word]}: {reply[key]}" for word, key in extras if reply[key])
            parts.append(_tag("p", line, "soft") if line else "")
    return "".join(parts) + "</div>"


def _predictions(run: Path, final: dict[str, Any], words: dict[str, Any]) -> str:
    path = run / "outcome.json"
    outcome = engine.read_json(path) if path.exists() else {"verdicts": [], "note": ""}
    rows = []
    for index, prediction in enumerate(final["predictions"]):
        done = f" · {words[outcome['verdicts'][index]]}" if outcome["verdicts"] else ""
        due = _tag("span", f"{words['by']} {prediction['check_by']}{done}", "soft")
        rows.append(f"<li>{escape(prediction['text'])} {due}</li>")
    note = _tag("p", outcome["note"], "soft") if outcome["note"] else ""
    return f"{_tag('h2', words['predictions'])}<ul>{''.join(rows)}</ul>{note}"


def _advice(final: dict[str, Any], result: dict[str, Any], words: dict[str, Any]) -> str:
    parts = [_tag("h2", words["advice"]), _tag("p", final["summary"], "lead")]
    if len(result["options"]) > 1:
        verdict = words["winner"].format(id=result["options"][0]["id"]) if result["clear_winner"] else words["close"]
        parts.append(_tag("p", verdict))
    if final["changes"]:
        changes = "".join(_tag("li", change) for change in final["changes"])
        parts.append(f"{_tag('h2', words['changes'])}<ul>{changes}</ul>")
    if final["revised_text"]:
        parts.append(f'{_tag("h2", words["revised"])}<div class="card">{_tag("pre", final["revised_text"])}</div>')
    return "".join(parts)


def _health(result: dict[str, Any], words: dict[str, Any]) -> str:
    lines = [words["guess"].format(**result["guess"])]
    lines += [words[w["code"]].format(option=w["option"]) for w in result["warnings"]]
    return f"{_tag('h2', words['health'])}<ul>{''.join(_tag('li', line) for line in lines)}</ul>"


def render(run: Path) -> str:
    run = Path(run)
    setup, final = engine.read_json(run / "setup.json"), engine.read_json(run / "final.json")
    words, result = WORDS[setup["language"]], engine.analyse(run)
    names = {p["id"]: p["name"] for p in setup["personas"]}
    body = [
        _tag("h1", setup["title"]),
        _tag("p", setup["question"], "lead"),
        f'<div class="note">{_tag("p", words["limits"])}</div>',
        _advice(final, result, words),
        _tag("h2", words["compare"]),
        *[_option_card(r, names, words) for r in result["options"]],
        _predictions(run, final, words),
        _health(result, words),
        _tag("h2", words["people"]),
        *[_person_card(run, setup, p, words) for p in setup["personas"]],
        _tag("h2", words["original"]),
        *[f'<div class="card">{_tag("h3", o["id"])}{_tag("pre", o["text"])}</div>' for o in setup["options"]],
    ]
    return (
        f'<!DOCTYPE html><html lang="{setup["language"]}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(setup['title'])}</title><style>{STYLE}</style></head>"
        f"<body><main>{''.join(body)}</main></body></html>"
    )


def write_report(run: Path) -> Path:
    path = Path(run) / "report.html"
    path.write_text(render(run), encoding="utf-8")
    return path
