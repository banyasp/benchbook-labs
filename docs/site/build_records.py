"""Rebuild the three tables of measurements.html from their sources (2026-12-13, Claude), so the page cannot drift:

  measurements/README.md   -> Measurements (one row per `| [Mnn](file) | date | summary | status |` line)
  docs/OBSERVATIONS.md     -> Observations (one row per `### Onn · date · title` heading, newest first)
  docs/RISK-REGISTER.md    -> Risk register (one row per `| ID | type | **title.** ...` row; recent = R93 on, plus A/I)

Everything outside the three <section> blocks (#m, #o, #r) is kept. The old page is saved to
versions/measurements.v-before-build-records.html on the first run.

    python3 docs/site/build_records.py
"""
from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PAGE = SITE / "measurements.html"
TYPE = {"R": "R · risk", "A": "A · assumption", "I": "I · inference", "D": "D · data defect"}


def _md_inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s


def _status(s: str) -> str:
    low = s.lower()
    cls = "old" if ("superseded" in low or "pointer" in low) else "ok" if low.startswith("complete") else "part"
    return f'<span class="st {cls}">{_md_inline(s)}</span>'


def measurements() -> tuple[str, str]:
    rows, last = [], "M01"
    for line in (ROOT / "measurements/README.md").read_text().splitlines():
        m = re.match(r"^\| \[(M\d+)\]\(([^)]+)\) \| ([^|]+) \| (.+) \| ([^|]+) \|\s*$", line)
        if not m:
            continue
        mid, f, date, summ, st = (x.strip() for x in m.groups())
        rows.append((int(mid[1:]), f'<tr><td><b>{mid}</b></td><td class="n">{html.escape(date)}</td><td>{_md_inline(summ)}</td>'
                    f'<td>{_status(st)}</td><td><code>measurements/{html.escape(f)}</code></td></tr>'))
    rows.sort()
    return "\n".join(r for _, r in rows), f"M{rows[-1][0]:02d}" if rows else last


def observations() -> tuple[str, str]:
    rows, first = [], None
    for line in (ROOT / "docs/OBSERVATIONS.md").read_text().splitlines():
        m = re.match(r"^### (O\d+) · (\S+) · (.+)$", line)
        if m:
            first = first or m.group(1)
            rows.append(f'<tr><td><b>{m.group(1)}</b></td><td class="n">{m.group(2)}</td>'
                        f'<td>{_md_inline(m.group(3))}</td></tr>')
    return "\n".join(rows), first or "O1"


def risks() -> tuple[str, str, str]:
    recent, older, top = [], [], 0
    for line in (ROOT / "docs/RISK-REGISTER.md").read_text().splitlines():
        m = re.match(r"^\| ([ARID]\d+) \| ([ARID]) \| \*\*(.+?)\*\*", line)
        if not m:
            continue
        rid, t, title = m.groups()
        title = title.rstrip(".")
        row = f'<tr><td><b>{rid}</b></td><td>{TYPE.get(t, t)}</td><td>{_md_inline(title)}</td></tr>'
        n = int(rid[1:])
        if rid.startswith("R"):
            top = max(top, n)
        (recent if rid.startswith("R") and n >= 93 else older).append((rid, row))
    key = lambda x: (x[0][0] != "R", -int(x[0][1:]))
    return ("\n".join(r for _, r in sorted(recent, key=key)), "\n".join(r for _, r in sorted(older, key=key)),
            f"R{top}")


def main():
    s = PAGE.read_text()
    old = SITE / "versions/measurements.v-before-build-records.html"
    if not old.exists():
        shutil.copy(PAGE, old)
    mrows, mlast = measurements()
    orows, ofirst = observations()
    rrec, rold, rtop = risks()
    head = '<div class="scroll"><table class="stack">\n'
    m_sec = (f'<section class="band sec" id="m"><div class="wrap">\n<h2>Measurements M01–{mlast}</h2>\n'
             f'<p class="meta">One-line summaries are the index lines of <code>measurements/README.md</code>, statuses as '
             f'recorded there. Rebuilt by <code>docs/site/build_records.py</code>.</p>\n{head}'
             f'<thead><tr><th>#</th><th class="n">Date</th><th>What it measured, and the headline</th><th>Status</th>'
             f'<th>Path</th></tr></thead>\n<tbody>\n{mrows}\n</tbody></table></div>\n'
             f'<p class="src"><b>Sources:</b> <code>measurements/README.md</code> (index); <code>measurements/runs.yaml</code>; '
             f'the M files.</p>\n</div></section>')
    o_sec = (f'<section class="band sec alt" id="o"><div class="wrap">\n<h2>Observations O1–{ofirst}</h2>\n'
             f'<p class="meta">Newest first, titles as written in <code>docs/OBSERVATIONS.md</code>. Each entry there names '
             f'its primary sources (sample ids, raw reply files).</p>\n{head}'
             f'<thead><tr><th>#</th><th class="n">Date</th><th>Observation</th></tr></thead>\n<tbody>\n{orows}\n'
             f'</tbody></table></div>\n<p class="src"><b>Source:</b> <code>docs/OBSERVATIONS.md</code>.</p>\n</div></section>')
    r_sec = (f'<section class="band sec" id="r"><div class="wrap">\n<h2>Risk register R1–{rtop}</h2>\n'
             f'<p class="meta">Titles as written in <code>docs/RISK-REGISTER.md</code>; type in the second column. The '
             f'register\'s full rows add the consequence, how to observe it, and the status or fix. Entries are never '
             f'deleted.</p>\n<h3>Recent: R93–{rtop}</h3>\n{head}<thead><tr><th>#</th><th>Type</th><th>Entry</th></tr></thead>'
             f'\n<tbody>\n{rrec}\n</tbody></table></div>\n<h3>Earlier: R1–R92 and the assumptions and inferences</h3>\n'
             f'{head}<thead><tr><th>#</th><th>Type</th><th>Entry</th></tr></thead>\n<tbody>\n{rold}\n</tbody></table></div>'
             f'\n<p class="src"><b>Source:</b> <code>docs/RISK-REGISTER.md</code>.</p>\n</div></section>')
    for sid, new in (("m", m_sec), ("o", o_sec), ("r", r_sec)):
        pat = re.compile(rf'<section class="band sec(?: alt)?" id="{sid}">.*?</div></section>', re.S)
        assert pat.search(s), sid
        s = pat.sub(lambda _: new, s, count=1)
    s = re.sub(r'<a href="#m">Measurements M01–M\d+</a><a href="#o">Observations O1–O\d+</a><a href="#r">Risks R1–R\d+</a>',
               f'<a href="#m">Measurements M01–{mlast}</a><a href="#o">Observations O1–{ofirst}</a>'
               f'<a href="#r">Risks R1–{rtop}</a>', s)
    PAGE.write_text(s)
    print(f"measurements.html: M01–{mlast}, O1–{ofirst}, R1–{rtop}")


if __name__ == "__main__":
    main()
