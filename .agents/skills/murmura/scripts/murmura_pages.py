"""Two self-contained HTML pages: one report, and the list of past simulations."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

import murmura_check as check
import murmura_play as play
from murmura_case import EXPERIMENTAL, read_json

WORDS = {
    "en": {
        "limits": "These are simulated people built from one side of the story. Use this to prepare and to spot "
        "patterns. It cannot tell you what will happen.",
        "experimental": "Experimental: in our blind test, simulations of this kind did not give better advice than "
        "asking once directly.",
        "qualified": "Passed the process checks. That does not mean the prediction is accurate.",
        "unqualified": "Did not pass the process checks. Treat this as a story, not as evidence.",
        "advice": "What this suggests",
        "patterns": "Patterns that kept coming up",
        "try_next": "Small things to try",
        "revised": "Suggested wording (not tested)",
        "versions": "How it ended",
        "position": "Position on “{issue}”",
        "colon": ": ",
        "firm": "holds in every version",
        "loose": "depends on the version",
        "winner": "{label} did better with these people.",
        "close": "Too close to call. Do not choose on this result alone.",
        "turning": "Turning points",
        "because": "Set off by",
        "story": "What happened",
        "thinks": "Kept private",
        "predictions": "Check these later",
        "by": "check by",
        "material": "What this was built on",
        "fact": "Fact",
        "feeling": "How someone sees it",
        "unknown": "Not known",
        "checks": "Process checks",
        "profile": "People are based on your material",
        "interaction": "People answer each other",
        "information": "Nobody knows what they should not",
        "persona": "What you said about them changes the reaction",
        "versions_check": "Result holds when the unknowns change",
        "reality": "Compared with what really happened",
        "pass": "pass",
        "fail": "fail",
        "untested": "not tested",
        "guess": "{different} of {total} final positions differed from the quick guess made before the simulation.",
        "stances": ["firmly against", "against", "undecided", "for", "firmly for"],
        "right": "right",
        "wrong": "wrong",
        "unclear": "unclear",
        "index": "My simulations",
        "score": "Predictions so far: {right} right, {wrong} wrong, {unclear} unclear, {waiting} waiting.",
        "early": "Too few checked predictions to judge accuracy.",
        "none": "No finished simulations yet.",
    },
    "zh-HK": {
        "limits": "以下係模擬人物，而且只根據一方講法建立。用嚟準備同睇清相處模式，話唔到你知將來一定點。",
        "experimental": "實驗性質：我哋做過盲測，呢類模擬畀嘅建議，未贏到直接問一次 AI。",
        "qualified": "過程檢查合格。呢個唔代表預測準確。",
        "unqualified": "過程檢查不合格。當故事睇，唔好當證據。",
        "advice": "結果提示",
        "patterns": "重複出現嘅模式",
        "try_next": "可以試嘅一小步",
        "revised": "建議講法（未測試）",
        "versions": "最後立場",
        "position": "對「{issue}」嘅立場",
        "colon": "：",
        "firm": "每個版本都成立",
        "loose": "要睇邊個版本",
        "winner": "喺呢批人物入面，「{label}」反應較好。",
        "close": "差距太細，分唔到高低。唔好單靠呢個結果揀。",
        "turning": "轉捩點",
        "because": "觸發字眼",
        "story": "經過",
        "thinks": "冇講出口",
        "predictions": "之後返嚟對答案",
        "by": "核對日期",
        "material": "根據咩資料",
        "fact": "事實",
        "feeling": "某一方嘅感受",
        "unknown": "未知",
        "checks": "過程檢查",
        "profile": "人物有根據你嘅資料",
        "interaction": "人物真係回應對方",
        "information": "冇人知道唔應該知嘅嘢",
        "persona": "你提供嘅人物資料真係影響反應",
        "versions_check": "改變未知位之後結果仍然成立",
        "reality": "同真實結果對過",
        "pass": "合格",
        "fail": "不合格",
        "untested": "未測試",
        "guess": "{total} 個最終立場入面，有 {different} 個同模擬前嘅快速估計唔同。",
        "stances": ["堅決反對", "反對", "未決定", "支持", "堅決支持"],
        "right": "估中",
        "wrong": "估錯",
        "unclear": "未清楚",
        "index": "我嘅模擬",
        "score": "預測紀錄：估中 {right}，估錯 {wrong}，未清楚 {unclear}，等緊核對 {waiting}。",
        "early": "核對過嘅預測太少，未可以判斷準唔準。",
        "none": "未有完成嘅模擬。",
    },
}

STYLE = """
:root{color-scheme:light;--ink:#161616;--soft:#5c5c5c;--line:#d9d9d9;--hot:#c2410c;--tint:#f5f5f4}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);
  font:16px/1.6 -apple-system,"PingFang HK","Noto Sans TC","Segoe UI",sans-serif}
main{max-width:820px;margin:0 auto;padding:32px 20px 64px;overflow-wrap:anywhere}
h1{font-size:28px;line-height:1.3;margin:0 0 4px}h2{font-size:19px;margin:40px 0 12px}
h3{font-size:16px;margin:24px 0 8px}
p{margin:8px 0}a{color:inherit}.soft{color:var(--soft);font-size:14px}.lead{font-size:18px}
.note{border-left:3px solid var(--line);padding:4px 14px;margin:20px 0}.bad{border-color:var(--hot)}
.card{border:1px solid var(--line);border-radius:6px;padding:14px 16px;margin:12px 0}
.row{display:flex;gap:4px 16px;flex-wrap:wrap;justify-content:space-between;
  padding:8px 0;border-top:1px solid var(--line)}
.row:first-of-type{border-top:0}.no{color:var(--hot)}
.turn{max-width:82%;margin:10px 0;padding:10px 14px;background:var(--tint);border-radius:6px}
.turn.alt{margin-left:auto;background:#fff;border:1px solid var(--line)}
summary{cursor:pointer}details{margin:12px 0}pre{white-space:pre-wrap;font:inherit;margin:0}li{margin:6px 0}
"""


def _tag(name: str, value: Any, css: str = "") -> str:
    attribute = f' class="{css}"' if css else ""
    return f"<{name}{attribute}>{escape(str(value))}</{name}>"


def _list(title: str, lines: list[str]) -> str:
    return f"{_tag('h2', title)}<ul>{''.join(_tag('li', line) for line in lines)}</ul>" if lines else ""


def _row(left: str, right: str, css: str = "soft") -> str:
    return f'<div class="row">{_tag("span", left)}{_tag("span", right, css)}</div>'


def _page(language: str, title: str, body: list[str]) -> str:
    return (
        f'<!DOCTYPE html><html lang="{language}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(title)}</title><style>{STYLE}</style></head>"
        f"<body><main>{''.join(body)}</main></body></html>"
    )


def _endings(case: dict[str, Any], result: dict[str, Any], words: dict[str, Any]) -> str:
    names = {p["id"]: p["name"] for p in case["people"]}
    parts = [_tag("h2", words["versions"]), _tag("p", words["position"].format(issue=case["issue"]), "soft")]
    if result["ranking"]:
        best = play.find(case["versions"], result["ranking"]["options"][0]["id"], "version")["label"]
        parts.append(_tag("p", words["winner"].format(label=best) if result["ranking"]["clear"] else words["close"]))
    for version in case["versions"]:
        rows = [
            _row(names[person], words["stances"][stance + 2], "no" if stance < 0 else "")
            for person, stance in result["finals"][version["id"]].items()
        ]
        parts.append(f'<div class="card">{_tag("strong", version["label"])}{"".join(rows)}</div>')
    parts += [
        _tag("p", f"{names[p]}{words['colon']}{words['firm' if ok else 'loose']}", "soft")
        for p, ok in result["firm"].items()
    ]
    return "".join(parts)


def _turning(case: dict[str, Any], result: dict[str, Any], words: dict[str, Any]) -> str:
    names = {p["id"]: p["name"] for p in case["people"]}
    lines = []
    for change in result["turning_points"]:
        scene = play.find(case["scenes"], change["scene"], "scene")["title"]
        moved = f"{words['stances'][change['from'] + 2]} → {words['stances'][change['to'] + 2]}"
        lines.append(
            f"{names[change['person']]} · {scene}{words['colon']}{moved} · "
            f"{words['because']}{words['colon']}{change['because']}"
        )
    return _list(words["turning"], lines)


def _story(run: Path, case: dict[str, Any], version: dict[str, Any], words: dict[str, Any]) -> str:
    names = {p["id"]: p["name"] for p in case["people"]}
    first = case["people"][0]["id"]
    parts = []
    for scene in case["scenes"]:
        parts += [_tag("h3", scene["title"]), _tag("p", play.opening(run, case, version["id"], scene), "soft")]
        for beat in range(1, len(scene["beats"]) + 1):
            for person, turn in play.spoken(run, version["id"], scene["id"], beat).items():
                action = _tag("p", f"({turn['does']})", "soft") if turn["does"] else ""
                thought = (
                    _tag("p", f"{words['thinks']}{words['colon']}{turn['thinks']}", "soft") if turn["thinks"] else ""
                )
                said = _tag("p", turn["says"]) if turn["says"] else ""
                css = "turn" if person == first else "turn alt"
                parts.append(f'<div class="{css}">{_tag("strong", names[person])}{said}{action}{thought}</div>')
    shown = " open" if version is case["versions"][0] else ""
    return f"<details{shown}>{_tag('summary', version['label'])}{''.join(parts)}</details>"


def _predictions(run: Path, final: dict[str, Any], words: dict[str, Any]) -> str:
    path = run / "outcome.json"
    outcome = read_json(path) if path.exists() else {"verdicts": [], "note": ""}
    rows = []
    for index, prediction in enumerate(final["predictions"]):
        done = f" · {words[outcome['verdicts'][index]]}" if outcome["verdicts"] else ""
        rows.append(_row(prediction["text"], f"{words['by']} {prediction['check_by']}{done}"))
    note = _tag("p", outcome["note"], "soft") if outcome["note"] else ""
    return f"{_tag('h2', words['predictions'])}{''.join(rows)}{note}"


def _checks(result: dict[str, Any], words: dict[str, Any]) -> str:
    rows = []
    for item in result["checks"]:
        label = words["versions_check" if item["code"] == "versions" else item["code"]]
        rows.append(_row(label, words[item["status"]], "no" if item["status"] == "fail" else "soft"))
    return f"{_tag('h2', words['checks'])}{''.join(rows)}{_tag('p', words['guess'].format(**result['guess']), 'soft')}"


def render(run: Path) -> str:
    run = Path(run)
    case, final, result = play.load_case(run), read_json(run / "final.json"), check.analyse(run)
    words = WORDS[case["language"]]
    gate, css = ("qualified", "note") if result["qualified"] else ("unqualified", "note bad")
    trial = _tag("p", words["experimental"]) if case["kind"] in EXPERIMENTAL else ""
    revised = f'{_tag("h2", words["revised"])}<div class="card">{_tag("pre", final["revised_text"])}</div>'
    body = [
        _tag("h1", case["title"]),
        _tag("p", case["question"], "lead"),
        f'<div class="{css}">{_tag("strong", words[gate])}{_tag("p", words["limits"])}{trial}</div>',
        _tag("h2", words["advice"]),
        _tag("p", final["summary"], "lead"),
        _list(words["patterns"], final["patterns"]),
        _list(words["try_next"], final["try_next"]),
        revised if final["revised_text"] else "",
        _endings(case, result, words),
        _turning(case, result, words),
        _predictions(run, final, words),
        _tag("h2", words["story"]),
        *[_story(run, case, version, words) for version in case["versions"]],
        _checks(result, words),
        _tag("h2", words["material"]),
        *[_row(fact["text"], words[fact["status"]]) for fact in case["facts"]],
    ]
    return _page(case["language"], case["title"], body)


def write_report(run: Path) -> Path:
    path = Path(run) / "report.html"
    path.write_text(render(run), encoding="utf-8")
    return path


def write_index(root: Path) -> Path:
    runs = check.finished_runs(root)
    language = play.load_case(runs[0])["language"] if runs else "en"
    words, score = WORDS[language], check.track_record(root)
    rows = []
    for run in runs:
        case, link = play.load_case(run), f"{run.name}/report.html"
        name = f'<a href="{escape(link, quote=True)}">{escape(case["title"])}</a>'
        rows.append(f'<div class="row"><span>{name}</span>{_tag("span", case["created"], "soft")}</div>')
    early = "" if score["enough"] else _tag("p", words["early"], "soft")
    body = [_tag("h1", words["index"]), _tag("p", words["score"].format(**score)), early]
    path = Path(root) / "index.html"
    path.write_text(_page(language, words["index"], body + (rows or [_tag("p", words["none"])])), encoding="utf-8")
    return path
