#!/usr/bin/env python3
"""Meeting to Actions - turn plain-text meeting notes into a summary and action items.
No API keys, no dependencies. Rule-based, so it runs free anywhere. By Khaled Dawod."""
import argparse, csv, html, json, re, sys
from pathlib import Path

BYLINE = "by Khaled Dawod"
DAYS = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat|sun)[a-z]*"
MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DUE = re.compile(
    r"\b(?:by|before|due|until|on)\s+((?:end of (?:day|week|month)|eod|eow|tomorrow|today|next week|"
    + DAYS + r"|" + MONTHS + r"\s+\d{1,2}(?:st|nd|rd|th)?|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2})(?:\s+(?:morning|afternoon))?)", re.I)
OWNER_VERB = re.compile(r"^(?:@)?([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\s+(?:will|to|should|needs to|agreed to|is going to|'ll|can you)\s+(.+)$")
AT_OWNER = re.compile(r"@([A-Za-z][\w-]*)")
ACTION_HINT = re.compile(r"^(?:action(?: item)?s?|todo|to-do|ai|task)\s*[:\-]\s*(.+)$", re.I)
CHECKBOX = re.compile(r"^[-*]\s*\[ \]\s*(.+)$")
DECISION = re.compile(r"^(?:decision|decided|agreed|resolved)\s*[:\-]?\s*(.+)$", re.I)
RISK = re.compile(r"^(?:risk|blocker|blocked|concern|issue)s?\s*[:\-]\s*(.+)$", re.I)
TITLE = re.compile(r"^(?:#\s*|title\s*:\s*)(.+)$", re.I)
META = re.compile(r"^(date|attendees|present)\s*:\s*(.+)$", re.I)

def clean(s):
    return re.sub(r"\s+", " ", s).strip().rstrip(".")

def parse_action(text):
    owner, task = "Unassigned", clean(text)
    m = OWNER_VERB.match(task)
    c = re.match(r"^@?([A-Z][a-z]+):\s+(.+)$", task)
    if c:
        owner, task = c.group(1), c.group(2)
    elif m:
        owner, task = m.group(1), m.group(2)
    else:
        a = AT_OWNER.search(task)
        if a:
            owner = a.group(1).capitalize()
            task = clean(AT_OWNER.sub("", task, count=1))
    due = ""
    d = DUE.search(task)
    if d:
        due = d.group(1)
        task = clean(task[:d.start()] + task[d.end():])
    task = task.strip(" ,;-")
    if task:
        task = task[0].upper() + task[1:]
    return {"owner": owner, "task": task, "due": due}

def analyze(text):
    out = {"title": "Untitled meeting", "date": "", "attendees": "", "actions": [], "decisions": [], "risks": [], "topics": []}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[-*\u2022]\s+(?!\[)", "", line)
        if (m := TITLE.match(line)) and out["title"] == "Untitled meeting":
            out["title"] = clean(m.group(1)); continue
        if m := META.match(line):
            out["date" if m.group(1).lower() == "date" else "attendees"] = clean(m.group(2)); continue
        if m := (CHECKBOX.match(line) or ACTION_HINT.match(line)):
            out["actions"].append(parse_action(m.group(1))); continue
        if m := DECISION.match(line):
            out["decisions"].append(clean(m.group(1))); continue
        if m := RISK.match(line):
            out["risks"].append(clean(m.group(1))); continue
        if (m := OWNER_VERB.match(line)) and len(line) < 160:
            out["actions"].append(parse_action(line)); continue
        if line.startswith("##"):
            out["topics"].append(clean(line.lstrip("# "))); continue
    return out

def to_markdown(r):
    L = [f"# {r['title']}", f"*Summary {BYLINE}*", ""]
    if r["date"]: L.append(f"**Date:** {r['date']}  ")
    if r["attendees"]: L.append(f"**Attendees:** {r['attendees']}  ")
    owners = sorted({a['owner'] for a in r['actions']})
    L += ["", f"**At a glance:** {len(r['actions'])} action items, {len(r['decisions'])} decisions, {len(r['risks'])} risks"
          + (f", {len(owners)} owners." if owners else "."), ""]
    if r["decisions"]:
        L += ["## Decisions"] + [f"- {d}" for d in r["decisions"]] + [""]
    L += ["## Action items", "", "| Owner | Task | Due |", "|---|---|---|"]
    L += [f"| {a['owner']} | {a['task']} | {a['due'] or '-'} |" for a in r["actions"]] or ["| - | No action items found | - |"]
    if r["risks"]:
        L += ["", "## Risks and blockers"] + [f"- {x}" for x in r["risks"]]
    return "\n".join(L) + "\n"

def to_html(r):
    e = html.escape
    rows = "".join(f"<tr><td><b>{e(a['owner'])}</b></td><td>{e(a['task'])}</td><td>{e(a['due'] or '-')}</td></tr>" for a in r["actions"])
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs) or "<li>None</li>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>{e(r['title'])}</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;background:#f4f1ec;margin:0;color:#1d2a35}}
.w{{max-width:820px;margin:32px auto;background:#fff;border-radius:14px;box-shadow:0 2px 12px #0002;overflow:hidden}}
header{{background:#12343b;color:#fff;padding:28px 32px}}header h1{{margin:0 0 4px;font-size:26px}}header p{{margin:0;color:#f2b134}}
main{{padding:8px 32px 28px}}h2{{color:#12343b;border-bottom:2px solid #f2b134;padding-bottom:4px}}
table{{width:100%;border-collapse:collapse}}th{{text-align:left;background:#12343b;color:#fff;padding:8px}}td{{padding:8px;border-bottom:1px solid #e3ded5}}
.k{{display:flex;gap:12px;margin:18px 0}}.k div{{flex:1;background:#f4f1ec;border-radius:10px;padding:12px;text-align:center}}.k b{{display:block;font-size:28px;color:#12343b}}
footer{{padding:14px 32px;color:#7a8791;font-size:13px;border-top:1px solid #eee}}</style>
<div class="w"><header><h1>{e(r['title'])}</h1><p>{e(r['date'])} &middot; {e(r['attendees'])}</p></header><main>
<div class="k"><div><b>{len(r['actions'])}</b>actions</div><div><b>{len(r['decisions'])}</b>decisions</div><div><b>{len(r['risks'])}</b>risks</div></div>
<h2>Decisions</h2><ul>{li(r['decisions'])}</ul>
<h2>Action items</h2><table><tr><th>Owner</th><th>Task</th><th>Due</th></tr>{rows}</table>
<h2>Risks and blockers</h2><ul>{li(r['risks'])}</ul></main>
<footer>Meeting to Actions {BYLINE}</footer></div></html>"""

def to_svg(r):
    e = html.escape
    acts = r["actions"][:6]
    h = 110 + 46 * len(acts) + 40
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{h}" viewBox="0 0 860 {h}" font-family="Segoe UI,Arial,sans-serif">',
         f'<rect width="860" height="{h}" rx="16" fill="#f4f1ec"/><rect width="860" height="96" rx="16" fill="#12343b"/><rect y="80" width="860" height="16" fill="#12343b"/>',
         f'<text x="32" y="46" font-size="26" font-weight="700" fill="#fff">{e(r["title"][:55])}</text>',
         f'<text x="32" y="74" font-size="15" fill="#f2b134">{len(r["actions"])} actions  |  {len(r["decisions"])} decisions  |  {len(r["risks"])} risks</text>']
    y = 130
    for a in acts:
        p.append(f'<rect x="24" y="{y-22}" width="812" height="38" rx="8" fill="#fff"/><circle cx="46" cy="{y-3}" r="9" fill="none" stroke="#12343b" stroke-width="2"/>'
                 f'<text x="66" y="{y+2}" font-size="15" font-weight="700" fill="#12343b">{e(a["owner"])}</text>'
                 f'<text x="170" y="{y+2}" font-size="15" fill="#1d2a35">{e(a["task"][:58])}</text>'
                 f'<text x="822" y="{y+2}" font-size="13" text-anchor="end" fill="#b3741a">{e(a["due"] or "")}</text>')
        y += 46
    p.append(f'<text x="32" y="{h-18}" font-size="13" fill="#7a8791">Meeting to Actions {BYLINE}</text></svg>')
    return "\n".join(p)

def main(argv=None):
    ap = argparse.ArgumentParser(description="Meeting notes in, summary and action items out.")
    ap.add_argument("notes", help="path to a .txt or .md notes file")
    ap.add_argument("-o", "--out", default="output", help="output folder (default: output)")
    a = ap.parse_args(argv)
    src = Path(a.notes)
    r = analyze(src.read_text(encoding="utf-8"))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    (out / f"{stem}.summary.md").write_text(to_markdown(r), encoding="utf-8")
    (out / f"{stem}.report.html").write_text(to_html(r), encoding="utf-8")
    (out / f"{stem}.card.svg").write_text(to_svg(r), encoding="utf-8")
    (out / f"{stem}.actions.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    with open(out / f"{stem}.actions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["owner", "task", "due"]); w.writeheader(); w.writerows(r["actions"])
    print(f"{src.name}: {len(r['actions'])} actions, {len(r['decisions'])} decisions, {len(r['risks'])} risks -> {out}/")

if __name__ == "__main__":
    main()
