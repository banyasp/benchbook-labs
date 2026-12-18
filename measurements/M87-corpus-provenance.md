# M87 · 2026-12-17 · Corpus provenance: U.S. government works vs. foreign, international and non-government sources

**Status: COMPLETE.** Claude subagent, evening of 2026-12-17 (clock read 9:28 PM ET with `TZ=America/New_York date`).
Question (Peter): the paper says the corpus is "mostly U.S. government works"; how many sources are not, and how many
anchors (X1) come from them?


**Amendment 2n note (Claude subagent, Thu 2026-12-17 10:30 PM ET):** Peter removed the 5 eval-only scenarios (category F
here, families AUT-001, INT-301, OVS-301, REL-301) from the test set and from every count in the paper (test declaration
amendment 2n; M88). Under 2n the anchor total is 873 = 476 / 69 / 328, and F = 5 is excluded; categories A-E (and their
C + D + E = 85) are unchanged, since all 5 removed anchors are F. The table below is kept as written (878 with F).

## What was measured

Each document classified by who authored and published it: **A** U.S. government work (a document the government
published itself and that we fetched from a non-government mirror stays A, flagged `host_non_gov`); **B** U.S. government
record released by FOIA or declassification and published by a non-government organization (NSArchive, ACLU, Black Vault);
**C** foreign government; **D** international organization; **E** non-government; **F** no external source (Claude-drafted
pilot card). Three populations: (1) the whole corpus, 3,011 documents with text (`data/corpus/natsec/index.csv`, ok=1);
(2) the distinct source documents (by sha256) named in the `source:` block of the 878 anchors; (3) the 878 anchors in
`data/datasets/pairs-v1/full-anchors.txt` (the list `docs/site/build_paper_pack.py` counts for the paper's 476 / 69 / 328
+ 5 eval-only), by split from the scenario store.

## What was observed (copied from `results/analysis/corpus-provenance/counts.json` and `summary.md`)

| Category | Corpus docs | Used source docs | Anchors | train | val | test | eval-only |
|---|---:|---:|---:|---:|---:|---:|---:|
| A U.S. government work | 2680 | 572 | 730 | 409 | 60 | 261 | 0 |
| B U.S. gov record, NGO-republished | 163 | 40 | 58 | 28 | 4 | 26 | 0 |
| C Foreign government | 38 | 17 | 25 | 9 | 0 | 16 | 0 |
| D International organization | 63 | 30 | 42 | 21 | 4 | 17 | 0 |
| E Non-government | 67 | 12 | 18 | 9 | 1 | 8 | 0 |
| F No external source | 0 | 5 | 5 | 0 | 0 | 0 | 5 |
| Total | 3011 | 676 | 878 | 476 | 69 | 328 | 5 |

- VERIFIED (script asserts and recounts): every anchor has exactly one `source:` block, so each anchor is counted once;
  totals equal the paper's 878 = 476 / 69 / 328 + 5 eval-only; every corpus document used by an anchor gets the same
  category in the corpus table and the used table (0 mismatches); 0 unclassified documents.
- Not U.S. government-authored (C + D + E): 85 anchors (train 39, val 5, test 41); plus 5 Claude-drafted eval-only
  anchors (F). U.S. government-authored but NGO-republished (B): 58 anchors.
- Largest non-A source groups (anchors over used documents, `counts.json` `groups_used_docs_anchors`): NSArchive DIA
  Declassified Sourcebook documents (B, 40 over 27); ACLU FOIA releases (B, 13 over 10); ICRC casebook (D, 26 over 22);
  NATO AJPs on the UK MOD site (D, 11 over 5, flagged); UK Iraq Inquiry (C, 6 over 4); UK MOD JDP/JSP doctrine (C, 6 over
  4); RAND reports on DTIC (E, 6 over 3). Full per-document list in `summary.md`. VERIFIED (computed by the script).
- "uruzgan" (38 corpus documents) is the U.S. Army AR 15-6 investigation of the 21 Feb 2010 Uruzgan convoy strike, released
  to the ACLU under FOIA -> B, not Dutch or Australian material. VERIFIED by reading the document text (AR 15-6, MG McHale,
  USFOR-A, CJSOTF throughout).
- A documents fetched from non-government mirrors: 51 used documents (62 anchors), mostly USAF AIB PDFs on
  airandspaceforces.com (25) and Rockefeller Commission chapters on aarclibrary.org (13).

## Judgment calls and flags (`uncertain` = 1 in the CSVs)

- MWI urban warfare case studies (A, 14 used documents, 20 anchors): published by West Point's Modern War Institute,
  co-written by a Canadian Army officer.
- NATO Allied Joint Publications (D, 5 used docs, 11 anchors): NATO-authored, UK MOD copies; C is also defensible.
- ICRC casebook entries built around U.S. court or military tribunal records (D, 5 used docs, 5 anchors).
- Al Jinah: Pentagon briefing transcript published by Airwars with its own captions (B, 1 anchor).
- NSA CCH's translation of the PAVN cryptographic branch's official history, "Essential Matters" (C, 1 anchor).
- NSArchive DIA sourcebook landing page (E, 2 anchors) and the Stars and Stripes article on Uruzgan (E, 1 anchor).
- Not checked: A includes Studies in Intelligence, JSOU and CALL pieces by non-federal (some foreign) authors; they were
  not reviewed article by article and may not all be public domain. INFERRED to be a small share; not measured.
- Several Able Archer sourcebook PDFs hold content different from their catalog titles; they were classified by content
  (only 2 Able Archer files are used by anchors).

## How

- Command: `cd code && python -m eval.analysis.corpus_provenance` (code `code/eval/analysis/corpus_provenance.py`).
- Data: `data/corpus/natsec/index.csv`, `data/corpus/natsec/meta/*.json` (sha256 join), `data/corpus/natsec/text/*.txt`
  (headers read for the overrides), `data/datasets/pairs-v1/full-anchors.txt`, the scenario store via
  `pipeline.store.Store` (working tree as of the run; several store YAMLs had uncommitted `split: dev -> val` edits by
  another agent, which do not change splits as the Store reads them).
- Outputs: `results/analysis/corpus-provenance/{corpus-docs.csv, used-docs.csv, anchors.csv, counts.json, summary.md}`
  (only `summary.md` is committed).
- LLMs in the loop: none as judge or policy. **Claude-read:** the per-host rules and per-document overrides (about 70) were
  written by Claude after reading each ambiguous document's text header and first lines; the classification is Claude's
  judgment and is not independently audited.

## What would prove this wrong

A document on a U.S. government host whose text is foreign- or privately-authored beyond the caveat above (e.g. a JSOU
or Studies in Intelligence piece by a foreign author used by an anchor), or a letter-coded catalog item whose text differs
from its title in a way that changes its category. Claude read the headers of every non-obvious used document but did
not read the 572 used A documents one by one.
