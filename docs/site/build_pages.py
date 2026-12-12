"""Build notebook pages from markdown sources (2026-12-11, Claude).

  docs/site/src/gallery.md               -> docs/site/gallery.html      (results gallery; exhibits from docs/site/exhibits/)
  docs/EXPERIMENT-PLAN-2026-12-11.md     -> docs/site/experiments.html  (ablation ladder, SFT vs RL, distinguished, 80/20)

Placeholders (each alone in its own paragraph):
  {{EXHIBIT <dir>/<file> | <label>}}   a collapsible, copyable, HTML-escaped verbatim file from docs/site/exhibits/
  {{TEXT <verbatim text>}}             a verbatim block (e.g. a prompt paragraph)
Every h2 starts a page section; a jump bar lists them. The page chrome (header, nav, footer, scripts) is copied from
plan.html, and the nav gains Gallery and Experiments links (also added to every other page's nav, idempotently).
Since 2026-12-12 apply_nav.py then rewrites every page's header into the two-level (tabbed) nav.

    .venv/bin/python docs/site/build_pages.py
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import markdown

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PAGES = [("gallery.html", SITE / "src" / "gallery.md", "Results gallery"),
         ("experiments.html", ROOT / "docs" / "EXPERIMENT-PLAN-2026-12-11.md", "Experiments")]
NAV_ADD = '<a href="gallery.html">Gallery</a>\n<a href="experiments.html">Experiments</a>\n'


def slug(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(t).lower()).strip("-")[:60]


def exhibit(m) -> str:
    rel, label = m.group(1).strip(), m.group(2).strip()
    p = SITE / "exhibits" / rel
    body = html.escape(p.read_text())
    pid = "ex-" + slug(rel)
    return (f'<details><summary>{label} <span class="meta">· <code>exhibits/{html.escape(rel)}</code>, '
            f'{len(p.read_text()):,} characters</span></summary><div class="codebox"><div class="bar"><span><b>{html.escape(rel)}'
            f'</b></span><button class="copy" data-copy="{pid}" type="button">Copy</button></div><pre id="{pid}">{body}'
            f'</pre></div></details>')


def text_block(m, n=[0]) -> str:
    n[0] += 1
    body = m.group(1).strip()
    return (f'<div class="codebox"><div class="bar"><span><b>verbatim</b></span><button class="copy" data-copy="tx-{n[0]}" '
            f'type="button">Copy</button></div><pre id="tx-{n[0]}">{body}</pre></div>')


def chrome(title: str, current: str) -> tuple[str, str]:
    src = (SITE / "plan.html").read_text()
    head = src[: src.index("<main>") + len("<main>")]
    head = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)} · Benchbook notebook</title>", head)
    head = head.replace(' aria-current="page"', "")
    if 'href="gallery.html"' not in head:
        head = head.replace("</nav>\n</div></header>", NAV_ADD + "</nav>\n</div></header>", 1)
    head = head.replace(f'<a href="{current}">', f'<a href="{current}" aria-current="page">', 1)
    tail = src[src.index("</main>"):]
    return head, tail


LIST = re.compile(r"^( *)([-*]|\d+\.) ")


def normalize_lists(md: str) -> str:
    """Python-Markdown wants a blank line before a list and 4-space nesting; the sources use CommonMark habits
    (no blank line, 2-3 space nesting). Map list-marker indents to multiples of 4 and continuation lines with them."""
    out, prev_list, levels = [], False, []
    in_fence = False
    for line in md.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        if in_fence:
            out.append(line)
            continue
        m = LIST.match(line)
        if m:
            ind = len(m.group(1))
            while levels and levels[-1] > ind:
                levels.pop()
            if not levels or levels[-1] < ind:
                levels.append(ind)
            depth = len(levels) - 1
            if not prev_list and out and out[-1].strip():
                out.append("")
            out.append(" " * (4 * depth) + line.lstrip())
            prev_list = True
            continue
        if prev_list and line.strip() and line.startswith(" "):        # continuation of a list item
            depth = max(len(levels) - 1, 0)
            out.append(" " * (4 * depth + 4) + line.lstrip())
            continue
        if not line.strip():
            out.append(line)
            continue
        prev_list, levels = False, []
        out.append(line)
    return "\n".join(out) + "\n"


def build(out: str, md_path: Path, title: str) -> None:
    md = normalize_lists(md_path.read_text())
    body = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    body = re.sub(r"<p>\{\{EXHIBIT (.+?) \| (.+?)\}\}</p>", exhibit, body, flags=re.S)
    body = re.sub(r"<p>\{\{TEXT (.+?)\}\}</p>", text_block, body, flags=re.S)
    body = body.replace("<table>", '<div class="scroll"><table class="stack">').replace("</table>", "</table></div>")
    body = re.sub(r"<hr\s*/?>", "", body)
    # split into sections at h2; the part before the first h2 (h1 + intro) is the page band
    parts = re.split(r"(?=<h2>)", body)
    intro, secs = parts[0], parts[1:]
    intro = re.sub(r"<h1>(.*?)</h1>\s*<p>", r'<h1>\1</h1>\n<p class="lede">', intro, count=1, flags=re.S)
    jump, out_secs = [], []
    for i, s in enumerate(secs):
        h = re.match(r"<h2>(.*?)</h2>", s, flags=re.S).group(1)
        sid = slug(h)
        short = re.sub(r"<[^>]+>", "", h)
        short = short if len(short) <= 34 else short[:32].rsplit(" ", 1)[0] + "…"
        jump.append(f'<a href="#{sid}">{html.escape(html.unescape(short))}</a>')
        out_secs.append(f'<section class="band sec{" alt" if i % 2 else ""}" id="{sid}"><div class="wrap">\n{s}\n'
                        f'</div></section>')
    head, tail = chrome(title, out)
    src_note = (f'<p class="src"><b>Source:</b> <code>{html.escape(str(md_path.relative_to(ROOT)))}</code>, built by '
                f'<code>docs/site/build_pages.py</code>.</p>')
    page = (head + f'\n<section class="band"><div class="wrap">\n{intro}\n{src_note}\n</div></section>\n'
            + f'<nav class="jump" aria-label="Sections"><div class="in">{"".join(jump)}</div></nav>\n'
            + "\n".join(out_secs) + "\n" + tail)
    (SITE / out).write_text(page)
    print(f"{out}: {len(page):,} bytes, {len(secs)} sections")


def add_nav_everywhere() -> None:
    for p in SITE.glob("*.html"):
        s = p.read_text()
        if 'href="gallery.html"' in s or "</nav>\n</div></header>" not in s:
            continue
        p.write_text(s.replace("</nav>\n</div></header>", NAV_ADD + "</nav>\n</div></header>", 1))
        print(f"nav: {p.name}")


if __name__ == "__main__":
    for out, src, title in PAGES:
        build(out, src, title)
    add_nav_everywhere()
    import apply_nav                  # the tabbed two-level nav and the archive (2026-12-12)
    apply_nav.main()
