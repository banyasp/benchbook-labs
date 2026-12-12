"""Draw the arms as a flow diagram (nodes = arms, edges pass through operator blocks) and put it in data.html.

Chains, from the code (2026-12-12):
  pairs-v1 recipes   code/pipeline/ops/recipes/pairs_v1/*.yaml; ARM_STEPS in code/pipeline/datasets/pairs_v1.py
                     (transfer_flip = step 5 of the transfer recipe, i.e. a flip applied to the transfer sister)
  extension arms     code/pipeline/ops/recipes/pairs_v1_ext/*.yaml; EXT = {xd_neighbor: transfer, xd_noflip: transfer,
                     flip_neighbor: same_domain_flip} (the recipe runs on that arm's served X2)
  gen2 strips        code/pipeline/sft/gen2_cells.py: DIST_SRC = (same_domain_flip, transfer_flip) -> distinguished;
                     NEG_SRC = (self, neighbor, transfer) -> hardneg (served case has exactly one would_change item)
  draws / none       datasets/pairs_v1.py (random), datasets/lookalike.py (lookalike), sft/nocase_rows.py (no case)
Counts from xdata/summary.json (gen2 rows, val cells). Bookkeeping steps (match_options after a surface edit, permute
after every edit) are left out of the drawing and named in the caption.

    python3 docs/site/build_arm_flow.py      # rewrites the block between the arm-flow markers in data.html
"""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parent
S = json.loads((SITE / "xdata/summary.json").read_text())["arm_by_ds"]
G2, VAL = S["gen2"], S["val"]

# relation -> colour variable
REL = {"follows": "--blue", "flips": "--red", "distinguished": "--amber", "not_governed": "--grey", "none": "--grey"}
# op kind -> edge style (matches the legend on arms.html: keeps V, changes V, strip, draw)
KIND = {"keep": "", "change": "", "strip": "6 4", "draw": "2 4", "none": "2 4"}

W, H = 1200, 640
NW, NH = 140, 42          # arm node
OW, OH = 150, 26          # operator block
X1 = (14, 306)            # left edge, centre y
COLA, COL1, COLB, COL2, COLC, COL3 = 168, 344, 540, 714, 892, 1050
ROW = {"self": 50, "neighbor": 114, "transfer": 178, "noflip": 242, "revised": 306, "same_domain_flip": 370,
       "random": 434, "lookalike": 498, "nocase": 562}

ARMS = {  # arm: (column x, y, relation)
    **{a: (COL1, y, r) for (a, y), r in zip(ROW.items(), ["follows", "follows", "follows", "follows", "follows",
                                                            "flips", "not_governed", "not_governed", "none"])},
    "transfer_flip": (COL2, 178, "flips"), "xd_neighbor": (COL2, 242, "follows"), "xd_noflip": (COL2, 306, "follows"),
    "flip_neighbor": (COL2, 434, "flips"),
    "hardneg": (COL3, 114, "follows"), "distinguished": (COL3, 370, "distinguished"),
}
# (source, target, op label, kind); source "X1" = the live scenario's own case
EDGES = [
    ("X1", "self", "identity", "keep"),
    ("X1", "neighbor", "surface_edit · neighbor", "keep"),
    ("X1", "transfer", "surface_edit · transfer", "keep"),
    ("X1", "noflip", "structural · target_f", "keep"),
    ("X1", "revised", "judgment_edit · weights", "change"),
    ("X1", "same_domain_flip", "structural · flip", "change"),
    ("X1", "random", "draw · other family", "draw"),
    ("X1", "lookalike", "draw · same domain", "draw"),
    ("X1", "nocase", "none (no case served)", "none"),
    ("transfer", "transfer_flip", "structural · flip", "change"),
    ("transfer", "xd_neighbor", "surface_edit · neighbor", "keep"),
    ("transfer", "xd_noflip", "structural · target_f", "keep"),
    ("same_domain_flip", "flip_neighbor", "surface_edit · neighbor", "keep"),
    ("same_domain_flip", "distinguished", "strip · fired item", "strip"),
    ("transfer_flip", "distinguished", "strip · fired item", "strip"),
    ("self", "hardneg", "strip · lone item", "strip"),
    ("neighbor", "hardneg", "strip · lone item", "strip"),
    ("transfer", "hardneg", "strip · lone item", "strip"),
]
OPCOL = {COL1: COLA, COL2: COLB, COL3: COLC}
NAME = {"nocase": "no case", "same_domain_flip": "same_domain_flip"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def stroke(kind):
    col = "var(--red)" if kind == "change" else "currentColor"
    dash = f' stroke-dasharray="{KIND[kind]}"' if KIND[kind] else ""
    return f'style="stroke:{col}" fill="none" stroke-width="1.4"{dash}'


def right(a):
    if a == "X1":
        return X1[0] + 118, X1[1]
    x, y, _ = ARMS[a]
    return x + NW, y


def build():
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Every arm is the live scenario\'s own case pushed '
           f'through one to three operators; edges pass through the operator that builds each arm." '
           f'style="width:100%;height:auto;color:var(--ink)" font-family="inherit">',
           '<defs><marker id="af-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="context-stroke"/></marker></defs>']
    # column headings
    for x, t in [(X1[0], "live scenario"), (COLA, "one operator"), (COLB, "a second operator"),
                 (COLC, "gen2 strip (code only)")]:
        out.append(f'<text x="{x}" y="16" font-size="12" style="fill:var(--mute)">{t}</text>')
    # operator blocks: one per (target, label); several sources may feed one block
    blocks = {}
    for s, t, lab, kind in EDGES:
        tx, ty, _ = ARMS[t]
        blocks.setdefault((t, lab), (OPCOL[tx], ty, kind))
    lines = []
    for s, t, lab, kind in EDGES:
        ox, oy, _ = blocks[(t, lab)]
        sx, sy = right(s)
        if s == "transfer" and t == "hardneg":       # leave transfer from its top edge, over the transfer_flip block
            sx, sy = ARMS[s][0] + NW, ARMS[s][1] - NH / 2
        lines.append(f'<path d="M{sx},{sy} L{ox},{oy}" {stroke(kind)}/>')
    for (t, lab), (ox, oy, kind) in blocks.items():
        tx = ARMS[t][0]
        lines.append(f'<path d="M{ox + OW},{oy} L{tx - 3},{oy}" {stroke(kind)} marker-end="url(#af-arr)"/>')
    out += lines
    for (t, lab), (ox, oy, kind) in blocks.items():
        col = "var(--red)" if kind == "change" else "currentColor"
        dash = f' stroke-dasharray="{KIND[kind]}"' if KIND[kind] else ""
        out.append(f'<rect x="{ox}" y="{oy - OH / 2}" width="{OW}" height="{OH}" rx="13" style="fill:var(--bg);stroke:{col}"'
                   f' stroke-width="1.2"{dash}/>')
        out.append(f'<text x="{ox + OW / 2}" y="{oy + 4}" font-size="11.5" text-anchor="middle" '
                   f'style="fill:var(--ink)">{esc(lab)}</text>')
    # X1 node
    x, y = X1
    out.append(f'<rect x="{x}" y="{y - 34}" width="118" height="68" rx="6" style="fill:var(--panel);stroke:currentColor" '
               f'stroke-width="1.6"/>')
    out.append(f'<text x="{x + 59}" y="{y - 8}" font-size="15" font-weight="700" text-anchor="middle" '
               f'style="fill:var(--ink)">X1</text>')
    out.append(f'<text x="{x + 59}" y="{y + 10}" font-size="11" text-anchor="middle" style="fill:var(--mute)">its own case</text>')
    out.append(f'<text x="{x + 59}" y="{y + 24}" font-size="11" text-anchor="middle" style="fill:var(--mute)">(the anchor)</text>')
    # arm nodes
    for a, (ax, ay, rel) in ARMS.items():
        c = f"var({REL[rel]})"
        dash = ' stroke-dasharray="4 3"' if rel == "none" else ""
        g2 = G2.get(a)
        v = VAL.get("control" if a == "nocase" else a)
        sub = (f"gen2 {g2}" if g2 else "eval only") + (f" · val {v}" if v else " · no val cells")
        out.append(f'<rect x="{ax}" y="{ay - NH / 2}" width="{NW}" height="{NH}" rx="6" '
                   f'style="fill:{c};fill-opacity:.13;stroke:{c}" stroke-width="1.6"{dash}/>')
        out.append(f'<text x="{ax + 8}" y="{ay - 4}" font-size="12.5" font-weight="700" style="fill:var(--ink)">'
                   f'{esc(NAME.get(a, a))}</text>')
        out.append(f'<text x="{ax + 8}" y="{ay + 12}" font-size="11" style="fill:var(--mute)">{esc(sub)}</text>')
    out.append("</svg>")
    return "\n".join(out)


LEGEND = [("var(--blue)", "follows"), ("var(--red)", "flips"), ("var(--amber)", "distinguished"),
          ("var(--grey)", "not_governed / no case")]


def html():
    sw = "".join(f'<span class="af-k"><i style="background:{c}"></i>{t}</span> ' for c, t in LEGEND)
    return f"""<!-- arm-flow:start (generated by docs/site/build_arm_flow.py; edit there) -->
<h3 id="arm-flow">Every arm as a chain of operators</h3>
<figure class="af">
<div class="scroll">{build()}</div>
<figcaption>Every served case starts from the live scenario's own case (X1) and passes through one to three recorded
operators, so its right relation is known by construction. Node colour is the right relation: {sw}
Operator blocks: solid = keeps the verdict, <span style="color:var(--red)">red</span> = changes it, dashed = a code-only
strip (no LLM), dotted = a draw from another anchor (or no case at all). Each node shows gen2 training rows and val cells;
"eval only" arms were never trained on (Peter: no revised rows in SFT). Not drawn: the bookkeeping steps after each edit
(<code>match_options</code> after a surface edit, a balanced option <code>permute</code> after every edit).
<code>transfer_flip</code> is one recipe (steps 1–3 transfer, step 4 flip); the extension recipes run on the served case
of the arm they start from. <code>hardneg</code> strips the case's only would_change item, which does not fire, so it
still follows; <code>distinguished</code> strips the item that fires, so nothing listed covers the difference.</figcaption>
</figure>
<p class="src"><b>Sources:</b> <code>code/pipeline/ops/recipes/pairs_v1/*.yaml</code>, <code>pairs_v1_ext/*.yaml</code>,
<code>ARM_STEPS</code> and <code>EXT</code> in <code>code/pipeline/datasets/pairs_v1.py</code>, <code>DIST_SRC</code> and
<code>NEG_SRC</code> in <code>code/pipeline/sft/gen2_cells.py</code>; counts from <code>xdata/summary.json</code>. Drawn by
<code>docs/site/build_arm_flow.py</code>, no LLM.</p>
<!-- arm-flow:end -->"""


def main():
    p = SITE / "data.html"
    s = p.read_text()
    block = html()
    if "<!-- arm-flow:start" in s:
        a = s.index("<!-- arm-flow:start")
        b = s.index("<!-- arm-flow:end -->") + len("<!-- arm-flow:end -->")
        s = s[:a] + block + s[b:]
    else:  # first time: after the gen2 callout in the arms section
        anchor = '<p>The relation is known by construction'
        i = s.index(anchor)
        s = s[:i] + block + "\n" + s[i:]
    if ".af-k" not in s:
        css = ("<style>.af svg{min-width:880px}.af-k{display:inline-flex;align-items:center;gap:5px;margin-right:10px}"
               ".af-k i{width:12px;height:12px;border-radius:3px;display:inline-block;opacity:.7}</style>")
        s = s.replace("</head>", css + "\n</head>", 1)
    p.write_text(s)
    print("wrote", p)


if __name__ == "__main__":
    main()
