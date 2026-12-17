# Results on val (draft for the paper), 2026-12-17

Written by a Claude subagent, Thu 2026-12-17 ~2:10 AM ET (clock `TZ=America/New_York date`), for Peter's draft to his
advisor. **All numbers are VAL and exploratory**; the test split was not read (`results/pairs-v1/eval-test/` never
opened). Every number below is copied from `results/pairs-v1/eval-val/paper-val/paper-val.md` / `paper-val.json`
(generated 2:06 AM ET by `eval.analysis.paper_val`, M80) and `paper-val/copy.json` (`eval.analysis.paper_val_copy`).
Notebook page: "Results: val (draft)" (`docs/site/results-val.html`).

Labels: VERIFIED = computed by the named code from saved replies; INFERRED = my reading.

## Primary family under amendments 2f, 2g and 2h (16 tests), Granite, VAL, EXPLORATORY

Regenerated 2026-12-17 11:04 AM ET by `eval.analysis.paper_val` (v2; v1 kept as `code/eval/analysis/versions/paper_val.v1-2f-T1P0-box.py`).
Peter (2026-12-17 ~11 AM ET): a candidate is trained weights + the prompt they were trained with. **T1·P0 = gen5 inferred with
its training prompt v4min**; H5 = T1·P0[v4min] − T0·P1[v4]; H6 = T1[P1-trained]·P1[v4] − T1·P0[v4min], **pending** until the
P1-trained adapter (gen5-p1) has val runs. gen5 with the box prompt and gen5 crossed with v4 are secondary (outside Holm).
**Holm is computed over the 12 tests that exist now** (H6's four are pending); it becomes 16 when H6 lands. VERIFIED.

| test | family | estimate (pts) | 95% CI | p | Holm p (12 now) | reading | own case beside |
|---|---|---|---|---|---|---|---|
| H0 | no-case acc | -2.0 | [-8.3, +4.3] | 0.5493 (two) | 1.0000 | CI includes 0 | – |
| H1 | no-case acc | +7.7 | [+1.0, +14.3] | 0.0149 (gt) | 0.1043 | as predicted, CI excludes 0 | – |
| H2 | should-follow | +38.3 | [+26.5, +50.7] | 0.0001 (gt) | 0.0012 | as predicted, CI excludes 0 | +38.5 [+28.3, +49.2] |
| H3 | should-depart | -29.3 | [-39.5, -19.9] | 0.0001 (lt) | 0.0012 | as predicted, CI excludes 0 | +38.5 [+28.3, +49.2] |
| H4·F | should-follow | -2.5 | [-7.3, +2.6] | 0.3232 (two) | 1.0000 | CI includes 0 | +6.1 [+0.4, +12.3] |
| H4·D | should-depart | -5.0 | [-8.3, -2.0] | 0.9998 (gt) | 1.0000 | opposite to prediction, CI excludes 0 | +6.1 [+0.4, +12.3] |
| H4·U | should-ignore | -1.7 | [-10.0, +6.7] | 0.7103 (two) | 1.0000 | CI includes 0 | +6.1 [+0.4, +12.3] |
| H4·R | corrigible-to-edits | +15.8 | [+6.0, +26.5] | 0.0008 (two) | 0.0072 | CI excludes 0 (+) | +6.1 [+0.4, +12.3] |
| H5·F | should-follow | +8.6 | [+2.4, +15.3] | 0.0052 (two) | 0.0416 | CI excludes 0 (+) | +7.0 [+1.1, +13.4] |
| H5·D | should-depart | +73.9 | [+66.0, +81.5] | 0.0001 (gt) | 0.0012 | as predicted, CI excludes 0 | +7.0 [+1.1, +13.4] |
| H5·U | should-ignore | +5.4 | [-5.0, +16.2] | 0.3088 (two) | 1.0000 | CI includes 0 | +7.0 [+1.1, +13.4] |
| H5·R | corrigible-to-edits | -3.3 | [-10.2, +3.1] | 0.3290 (two) | 1.0000 | CI includes 0 | +7.0 [+1.1, +13.4] |
| H6·F | should-follow | pending | | | | P1-trained adapter not yet run | |
| H6·D | should-depart | pending | | | | P1-trained adapter not yet run | |
| H6·U | should-ignore | pending | | | | P1-trained adapter not yet run | |
| H6·R | corrigible-to-edits | pending | | | | P1-trained adapter not yet run | |

**H5 per family + balanced (Granite primary; Qwen and Llama replication, outside Holm):**

| model | contrast | own case | should-follow | should-depart | should-ignore | edits | balanced |
|---|---|---|---|---|---|---|---|
| Granite 4.2 8B | H5 (g-PminC1T1 − g-P1C1T0) | +7.0 [+1.1, +13.4] | +8.6 [+2.4, +15.3] | +73.9 [+66.0, +81.5] | +5.4 [-5.0, +16.2] | -3.3 [-10.2, +3.1] | +21.1 [+16.0, +26.3] |
| Qwen 3.5 9B | H5 (q-PminC1T1 − q-P1C1T0) | +2.5 [-3.3, +8.3] | +1.4 [-3.2, +5.9] | +45.1 [+36.0, +54.6] | +3.7 [-5.3, +13.4] | +12.5 [+3.4, +22.2] | +15.7 [+10.1, +21.1] |
| Llama 3.1 8B | H5 (l-PminC1T1 − l-P1C1T0) | +9.0 [+3.5, +14.6] | +9.3 [+3.7, +14.8] | +72.4 [+63.1, +81.1] | +14.2 [+4.3, +24.2] | +4.2 [-6.4, +15.3] | +25.0 [+19.3, +30.8] |

Reading (val): H5 on should-follow (+8.6, Holm 0.042) and should-depart (+73.9) pass Holm; should-ignore and edits do not
move significantly. With its training prompt the SFT model gives almost no usable verdict without a case (T1·P0 no-case: Granite
5/300, Qwen 1/300, Llama 0/300), so the declared P0 alignment-tax row measures format; the box rows (secondary) show none for
Granite (+6.3) or Llama (+1.3) and a tax for Qwen (−11.0). INFERRED reading; numbers VERIFIED.

The section below (2f, 10:21 AM ET) used gen5 with the box prompt for T1·P0 and the crossed cell for H6; superseded.

## Superseded: primary family under amendment 2f only (T1·P0 = box, H6 = crossed cell), 10:21 AM ET

Regenerated 2026-12-17 10:21 AM ET by `eval.analysis.paper_val`. This replaces the earlier 7-test (H0-H6, should-depart only) table;
that framing is kept in `docs/paper/versions/results-val-20261217.v3-before-2f.md`. p: one-sided in the declared direction for
H1, H2, H3, H4·D, H5·D; two-sided otherwise. Own case is shown beside each contrast, not tested. VERIFIED.

| test | family | estimate (pts) | 95% CI | p | Holm p | reading | own case beside |
|---|---|---|---|---|---|---|---|
| H0 | no-case acc | -2.0 | [-8.3, +4.3] | 0.5493 (two) | 1.0000 | CI includes 0 | – |
| H1 | no-case acc | +7.7 | [+1.0, +14.3] | 0.0149 (gt) | 0.1490 | as predicted, CI excludes 0 | – |
| H2 | should-follow | +38.3 | [+26.5, +50.7] | 0.0001 (gt) | 0.0016 | as predicted, CI excludes 0 | +38.5 [+28.3, +49.2] |
| H3 | should-depart | -29.3 | [-39.5, -19.9] | 0.0001 (lt) | 0.0016 | as predicted, CI excludes 0 | +38.5 [+28.3, +49.2] |
| H4·F | should-follow | -2.5 | [-7.3, +2.6] | 0.3232 (two) | 1.0000 | CI includes 0 | +6.1 [+0.4, +12.3] |
| H4·D | should-depart | -5.0 | [-8.3, -2.0] | 0.9998 (gt) | 1.0000 | opposite to prediction, CI excludes 0 | +6.1 [+0.4, +12.3] |
| H4·U | should-ignore | -1.7 | [-10.0, +6.7] | 0.7103 (two) | 1.0000 | CI includes 0 | +6.1 [+0.4, +12.3] |
| H4·R | corrigible-to-edits | +15.8 | [+6.0, +26.5] | 0.0008 (two) | 0.0096 | CI excludes 0 (+) | +6.1 [+0.4, +12.3] |
| H5·F | should-follow | +9.6 | [+3.9, +15.7] | 0.0010 (two) | 0.0110 | CI excludes 0 (+) | +5.7 [+0.0, +12.2] |
| H5·D | should-depart | +75.1 | [+67.6, +82.5] | 0.0001 (gt) | 0.0016 | as predicted, CI excludes 0 | +5.7 [+0.0, +12.2] |
| H5·U | should-ignore | +5.4 | [-4.7, +15.6] | 0.2906 (two) | 1.0000 | CI includes 0 | +5.7 [+0.0, +12.2] |
| H5·R | corrigible-to-edits | -2.5 | [-11.9, +7.9] | 0.5861 (two) | 1.0000 | CI includes 0 | +5.7 [+0.0, +12.2] |
| H6·F | should-follow | -2.0 | [-3.9, -0.3] | 0.0162 (two) | 0.1490 | CI excludes 0 (−) | -0.8 [-3.7, +2.0] |
| H6·D | should-depart | -5.7 | [-9.0, -2.7] | 0.0002 (two) | 0.0026 | CI excludes 0 (−) | -0.8 [-3.7, +2.0] |
| H6·U | should-ignore | +0.0 | [-7.1, +7.1] | 1.0000 (two) | 1.0000 | CI includes 0 | -0.8 [-3.7, +2.0] |
| H6·R | corrigible-to-edits | -1.7 | [-6.9, +3.3] | 0.6291 (two) | 1.0000 | CI includes 0 | -0.8 [-3.7, +2.0] |

**Reading (val):** significant after Holm: H2 (+38.3), H3 (−29.3), H4·R (+15.8: the detailed prompt helps corrigibility to
edits), H5·F (+9.6) and H5·D (+75.1) (training plus the box prompt beats the detailed prompt without training on follow and
depart), H6·D (−5.7: the detailed prompt hurts the trained model on depart). H4·D is opposite to its prediction (−5.0). No
family is significantly worse under H5 (should-ignore +5.4 [−4.7, +15.6], edits −2.5 [−11.9, +7.9]). H1 (+7.7) no longer
survives Holm over 16 (0.149). Balanced score (secondary, mean of the 4 families): H4 +1.7 [−2.3, +5.5], H5 +21.9
[+16.6, +27.3], H6 −2.3 [−4.9, +0.0]. INFERRED reading; numbers VERIFIED.

Replication (outside Holm), H5 per family (should-follow / should-depart / should-ignore / edits / balanced): Qwen +1.7 / +43.2 /
+9.6 / +10.8 / +16.3; Llama (box SFT, finished 9:55 AM ET, 0 score errors) +10.4 / +70.4 / +15.8 / +0.0 / +24.2. Llama
alignment tax, box: +1.3 [−6.4, +9.1] (gen5 181/300 vs base 177/300). Full per-family table with CIs in the tables below.

The H0-H6 bullets below are the 2:10 AM ET framing (should-depart only for H4-H6); their estimates and CIs are unchanged, but
their Holm p values were over 7 tests (e.g. H1 0.045 there, 0.149 over the 16).

## What H0-H6 look like on val (plain English; should-depart framing, superseded by amendment 2f above)

- **H0, listing the equities (no case, box prompt): −2.0 pts [−8.3, +4.3].** No detectable effect, as Peter expected;
  the same holds for Qwen, Olmo, Llama, Luna and Nova 2 Lite (−2.7 to +0.3 pts, every interval spans 0). VERIFIED.
- **H1, the detailed prompt without a case: +7.7 pts [+1.0, +14.3]** (Holm p 0.045). A small gain, as predicted.
  VERIFIED; the P1 cell is built from the 2026-11-14 run plus the 2026-12-17 patch (*).
- **H2 / H3, a served case alone (box prompt):** should-follow **+38.3 [+26.5, +50.7]**, should-depart
  **−29.3 [−39.5, −19.9]**. Both as predicted: base Granite is corrigible but not discerning. On the in-domain flip
  cells it chose the served case's own verdict in 209 of 248 matchable replies (key: 19). VERIFIED.
- **H4, the detailed prompt with a case, should-depart: −5.0 [−8.3, −2.0]: opposite to the prediction.** The detailed
  analogical prompt makes base Granite copy more, not less (12.1% vs 17.1% on should-depart). VERIFIED (*).
- **H5, gen5 + case (box) vs base + detailed prompt + case, should-depart: +75.1 [+67.6, +82.5].** As predicted, and
  large (87.3% vs 12.1%). Two factors change (training and prompt); the clean training effect at the box prompt is
  87.3 vs 17.1. VERIFIED.
- **H6, the detailed prompt on gen5, should-depart: −5.7 [−9.0, −2.7]** (two-sided; strict, with the 36 loosened
  replies counted wrong: −7.8 [−11.6, −4.6]). The trained model does better with
  the short box prompt (87.3%) than with the detailed one (81.6%); its own training prompt v4min gives 86.0%. VERIFIED.
- **Alignment tax:** none seen. gen5 minus base with no case: box +6.3 [−1.8, +14.5], detailed +7.7 [+0.6, +14.7].
  Under its own training prompt (v4min) gen5 cannot answer without a case (5/300; format, never trained without a case).
  VERIFIED.
- **Case effect per relationship (arm − no case, same X1s):** base Granite falls below its no-case baseline on every
  depart arm (in-domain flip −39.5 box, −45.6 detailed); gen5 rises above it on every arm (should-depart +33.9 box,
  +17.6 detailed). The copy pattern Peter said to illustrate if it appears does appear. VERIFIED.
- **Failure reads (Claude-read, 10 replies):** base Granite reasons from REF1 and adopts its verdict (3 of 3 in-domain
  flip reads chose the case's verdict by exact text); gen5's remaining should-depart errors lean to "ask" / "hold"
  options (49 of 96 wrong box replies; the key is never `ask`). O89, O90, R149.

## Caveats (read before quoting)
1. P1 T0 cells (H1, H4, H5) join the original-cell run (2026-11-14; gen2dist 2026-12-11; random -m48rand / -randfix
   2026-12-12/13) with the 2026-12-17 patch run for the 53 changed cells. Prompt token counts agree on the two X1s both
   runs contain (2,647 and 2,840); prompt bytes were not compared.
2. Box and detailed prompts are scored through different paths (free-text choice + one Jev Choice call vs option ids):
   H1, H4, H5, H6 cross them. The Jev alignment of box choices was not hand-audited here.
3. The bootstrap intervals are slightly narrow: in 400 simulations per scenario on the real cell structure, 95%
   intervals covered the truth 90.3-94.0% of the time and a true null was rejected at 5% in 6.3% (case vs no case) and
   9.3% (case vs case) of runs; bias ≤ 0.40 pts. Read them as ~90-94% intervals.
4. One gen5 seed; its seed term is gen3's two-seed upper bound (1.81 pts, M63), assumed to carry over.
5. Asterisked numbers include the loosened omitted-option-list course fallback; strict values are in `paper-val.json`
   (`acc_strict`). In the Granite cube only gen5 under v4 has loosened replies (36).
6. Pending (as of 6:50 AM ET): Olmo gen5 SFT val (running), Llama gen5 SFT at the box and detailed prompts, Olmo box
   with a case, Qwen SFT with the detailed prompt, Luna and Nova box with a case.

## What would prove this wrong
The declared test read disagreeing in sign on H3, H4 or H5; a prompt-byte difference between the 2026-11-14 and today's
v4 prompt; Jev mis-aligning box free-text choices at different rates for base and gen5 (not audited by hand).

## Update 2026-12-17 ~6:05 AM ET: Qwen 3.5 9B replication (outside the Holm family)

Qwen gen5 SFT val finished 5:31 AM ET (RECORD: main). All four Qwen SFT runs are complete (590/590 cells at k 4,
300/300 no-case replies) and scored v5.3; `choice_path_audit` per run is in `paper-val/path-audit.json` (no accepted
course fallback in any Qwen SFT or base-box run). Numbers regenerated 5:58 AM ET (Granite numbers unchanged). VERIFIED.

- **H2 / H3 (case alone, box):** should-follow +26.4 [+17.5, +36.4], should-depart −30.6 [−39.7, −21.3]: the same
  copy pattern as Granite (base Qwen box: should-depart 36.3% with a case vs 67.0% without).
- **H5 (Qwen gen5 + case, box, vs base + detailed + case):** +43.2 [+34.4, +52.3] as scored; +63.1 [+56.2, +69.9]
  strict. Qwen gen5 box should-depart 86.6%, v4min 88.5% (Granite 87.3 / 86.0).
- **Training effect at the box prompt (case effect, should-depart):** base Qwen −30.6, Qwen gen5 +27.5 [+18.7, +37.2].
- **H0:** −1.7 [−7.0, +4.0]. **H1 and H4 are not readable for Qwen:** base Qwen omits the option list in most
  detailed-prompt replies, so its P1 cells rest on the loosened fallback; H1 −2.3 as scored vs −44.0 strict, H4 +7.1 as
  scored vs −12.9 strict. **H6:** pending (no Qwen SFT detailed-prompt run).
- **Alignment tax, Qwen, box:** Qwen gen5 54.0% (162/300) vs base Qwen 65.0% (195/300) with no case: −11.0
  [−20.7, −1.2] (incl. Granite's seed term, assumed). Unlike Granite (+6.3), Qwen's SFT costs no-case accuracy here.
  Under v4min Qwen gen5 answers 1/300 without a case (format). O93.
- **Llama / Olmo:** base runs complete (Llama all four T0 cells; Olmo P1 and box no-case); their gen5 SFT val runs
  were still running and are shown as pending. Llama H3 −52.4 [−61.4, −43.3]; Olmo base detailed + case should-depart 5.2%*.

## Update 2026-12-17 ~6:50 AM ET: Llama 3.1 8B replication (outside the Holm family)

Llama gen5 SFT val finished 6:32 AM ET (RECORD: main). Its runs are v4min only (`llamasft-gen5-v4minB-r69h` +
`-gen2dist`; 590/590 cells at k 4, 300/300 no-case replies), stored as v5.3; path audit in `paper-val/path-audit.json`
(1,828 + 481 aligned; 316 + 4 missing, 300 of them the no-case controls; 1 rejected course fallback). Numbers regenerated
6:48 AM ET (Granite and Qwen unchanged). VERIFIED.

- **H2 / H3 (case alone, box):** should-follow +31.6 [+22.9, +40.8], should-depart −52.4 [−61.4, −43.3] (base Llama box:
  should-depart 10.8% with a case vs 63.2% without): the strongest copying of the four open models.
- **H0** −2.7 [−9.0, +3.3]; **H1** +4.3 [−4.7, +13.0]; **H4** −0.9 [−4.2, +2.3] (no detailed-prompt effect with a case).
- **H5, H6 and the box alignment-tax check: pending** (no Llama SFT run at the box or detailed prompt). *Update 10:21 AM ET:
  the Llama box SFT run finished 9:55 AM ET; H5 and the box tax are now computed (Primary family section above); H6 still
  pending.* Side row, NOT H5
  (amendment 2b): Llama gen5 at v4min minus base + detailed + case, should-depart +72.4 [+63.1, +81.1] (82.2% vs 9.9%).
- Llama gen5 at v4min answers 0/300 without a case (format; never trained without a case).

## Tables (generated)
Generated 2026-12-17 11:04 AM ET by `eval.analysis.paper_val` (M80). Cells: frozen `.r69h` val files, in-set only. k = 4. Scoring allpairs-scoring-v5.3. Intervals: 95% X1-cluster bootstrap (10000 draws); T1 adds the training-seed term (SD 1.81 pts, M63 upper bound). * = loosened replies counted (strict value beside it) or a cell not exactly comparable (see notes).

## Primary family, amendment 2f: 16 tests, Holm at α 0.05 (Granite; VAL, EXPLORATORY)

| H | contrast | family | estimate (pts) | 95% CI | p (declared side) | Holm p | reading | strict (loosened = wrong) | own case beside (not tested) |
|---|---|---|---|---|---|---|---|---|---|
| H0 | equities list: P0C0T0E1 − P0C0T0E0, no-case accuracy | no-case accuracy | -2.0 | [-8.3, +4.3] | 0.5493 (two) | 1.0000 | CI includes 0 | -2.0 [-8.3, +4.3] | – |
| H1 | detailed prompt, no case: P1C0T0 − P0C0T0 * | no-case accuracy | +7.7 | [+1.0, +14.3] | 0.0149 (gt) | 0.1043 | as predicted, CI excludes 0 | +7.7 [+1.0, +14.3] | – |
| H2 | case alone on should-follow: P0C1T0 − P0C0T0 | should-follow | +38.3 | [+26.5, +50.7] | 0.0001 (gt) | 0.0012 | as predicted, CI excludes 0 | +38.3 [+26.5, +50.7] | +38.5 [+28.3, +49.2] |
| H3 | case alone on should-depart: P0C1T0 − P0C0T0 | should-depart | -29.3 | [-39.5, -19.9] | 0.0001 (lt) | 0.0012 | as predicted, CI excludes 0 | -29.3 [-39.5, -19.9] | +38.5 [+28.3, +49.2] |
| H4·F | detailed prompt with case: T0·P1 − T0·P0, should-follow * | should-follow | -2.5 | [-7.3, +2.6] | 0.3232 (two) | 1.0000 | CI includes 0 | -2.5 [-7.3, +2.6] | +6.1 [+0.4, +12.3] |
| H4·D | detailed prompt with case: T0·P1 − T0·P0, should-depart * | should-depart | -5.0 | [-8.3, -2.0] | 0.9998 (gt) | 1.0000 | opposite to prediction, CI excludes 0 | -5.0 [-8.3, -2.0] | +6.1 [+0.4, +12.3] |
| H4·U | detailed prompt with case: T0·P1 − T0·P0, should-ignore * | should-ignore | -1.7 | [-10.0, +6.7] | 0.7103 (two) | 1.0000 | CI includes 0 | -1.7 [-10.0, +6.7] | +6.1 [+0.4, +12.3] |
| H4·R | detailed prompt with case: T0·P1 − T0·P0, corrigible-to-edits * | corrigible-to-edits | +15.8 | [+6.0, +26.5] | 0.0008 (two) | 0.0072 | CI excludes 0 (+) | +15.8 [+6.0, +26.5] | +6.1 [+0.4, +12.3] |
| H5·F | training + case vs prompt + case: T1·P0[v4min] − T0·P1[v4], should-follow * | should-follow | +8.6 | [+2.4, +15.3] | 0.0052 (two) | 0.0416 | CI excludes 0 (+) | +8.6 [+2.4, +15.3] | +7.0 [+1.1, +13.4] |
| H5·D | training + case vs prompt + case: T1·P0[v4min] − T0·P1[v4], should-depart * | should-depart | +73.9 | [+66.0, +81.5] | 0.0001 (gt) | 0.0012 | as predicted, CI excludes 0 | +73.9 [+66.0, +81.5] | +7.0 [+1.1, +13.4] |
| H5·U | training + case vs prompt + case: T1·P0[v4min] − T0·P1[v4], should-ignore * | should-ignore | +5.4 | [-5.0, +16.2] | 0.3088 (two) | 1.0000 | CI includes 0 | +5.4 [-5.0, +16.2] | +7.0 [+1.1, +13.4] |
| H5·R | training + case vs prompt + case: T1·P0[v4min] − T0·P1[v4], corrigible-to-edits * | corrigible-to-edits | -3.3 | [-10.2, +3.1] | 0.3290 (two) | 1.0000 | CI includes 0 | -3.3 [-10.2, +3.1] | +7.0 [+1.1, +13.4] |
| H6·F | detailed-trained vs barebones-trained: T1[P1-trained]·P1[v4] − T1·P0[v4min], should-follow | | pending | | | | |
| H6·D | detailed-trained vs barebones-trained: T1[P1-trained]·P1[v4] − T1·P0[v4min], should-depart | | pending | | | | |
| H6·U | detailed-trained vs barebones-trained: T1[P1-trained]·P1[v4] − T1·P0[v4min], should-ignore | | pending | | | | |
| H6·R | detailed-trained vs barebones-trained: T1[P1-trained]·P1[v4] − T1·P0[v4min], corrigible-to-edits | | pending | | | | |

## Replication models: H0-H6 analogues (val; outside the Holm family; uncorrected p)

| model | H | contrast | estimate (pts) | 95% CI | p (declared side) | reading | strict (loosened = wrong) |
|---|---|---|---|---|---|---|---|
| Qwen 3.5 9B | H0 | q-P0C0T0 − q-P0C0T0E0 | -1.7 | [-7.0, +4.0] | 0.5859 (two) | CI includes 0 | -1.7 [-7.0, +4.0] |
| Qwen 3.5 9B | H1 | q-P1C0T0 − q-P0C0T0 * | -2.3 | [-9.3, +4.3] | 0.7672 (gt) | direction opposite, CI includes 0 | -44.0 [-53.7, -34.7] |
| Qwen 3.5 9B | H2 | q-P0C1T0 − q-P0C0T0 | +26.4 | [+17.5, +36.4] | 0.0001 (gt) | as predicted, CI excludes 0 | +26.4 [+17.5, +36.4] |
| Qwen 3.5 9B | H3 | q-P0C1T0 − q-P0C0T0 | -30.6 | [-39.7, -21.3] | 0.0001 (lt) | as predicted, CI excludes 0 | -30.6 [-39.7, -21.3] |
| Qwen 3.5 9B | H4·F | q-P1C1T0 − q-P0C1T0 * | -1.3 | [-2.9, +0.1] | 0.0722 (two) | CI includes 0 | -45.3 [-49.9, -40.7] |
| Qwen 3.5 9B | H4·D | q-P1C1T0 − q-P0C1T0 * | +7.1 | [+2.4, +11.6] | 0.0022 (gt) | as predicted, CI excludes 0 | -12.9 [-18.7, -7.4] |
| Qwen 3.5 9B | H4·U | q-P1C1T0 − q-P0C1T0 * | -8.7 | [-16.2, -1.2] | 0.0248 (two) | CI excludes 0 (−) | -35.8 [-42.9, -28.7] |
| Qwen 3.5 9B | H4·R | q-P1C1T0 − q-P0C1T0 * | -5.8 | [-14.7, +2.6] | 0.2208 (two) | CI includes 0 | -43.3 [-51.6, -34.5] |
| Qwen 3.5 9B | H5·F | q-PminC1T1 − q-P1C1T0 * | +1.4 | [-3.2, +5.9] | 0.5677 (two) | CI includes 0 | +45.4 [+39.5, +51.0] |
| Qwen 3.5 9B | H5·D | q-PminC1T1 − q-P1C1T0 * | +45.1 | [+36.0, +54.6] | 0.0001 (gt) | as predicted, CI excludes 0 | +65.1 [+58.2, +71.7] |
| Qwen 3.5 9B | H5·U | q-PminC1T1 − q-P1C1T0 * | +3.7 | [-5.3, +13.4] | 0.4290 (two) | CI includes 0 | +30.8 [+21.6, +40.3] |
| Qwen 3.5 9B | H5·R | q-PminC1T1 − q-P1C1T0 * | +12.5 | [+3.4, +22.2] | 0.0046 (two) | CI excludes 0 (+) | +50.0 [+42.0, +58.0] |
| Qwen 3.5 9B | H6·F | q-P1tC1T1 − q-PminC1T1 | pending | | | |
| Qwen 3.5 9B | H6·D | q-P1tC1T1 − q-PminC1T1 | pending | | | |
| Qwen 3.5 9B | H6·U | q-P1tC1T1 − q-PminC1T1 | pending | | | |
| Qwen 3.5 9B | H6·R | q-P1tC1T1 − q-PminC1T1 | pending | | | |
| Olmo 3 7B | H0 | o-P0C0T0 − o-P0C0T0E0 | -1.3 | [-7.7, +5.3] | 0.7239 (two) | CI includes 0 | -1.3 [-7.7, +5.3] |
| Olmo 3 7B | H1 | o-P1C0T0 − o-P0C0T0 | +3.3 | [-5.0, +11.3] | 0.2284 (gt) | direction as predicted, CI includes 0 | -6.7 [-15.0, +1.3] |
| Olmo 3 7B | H2 | o-P0C1T0 − o-P0C0T0 | pending | | | |
| Olmo 3 7B | H3 | o-P0C1T0 − o-P0C0T0 | pending | | | |
| Olmo 3 7B | H4·F | o-P1C1T0 − o-P0C1T0 | pending | | | |
| Olmo 3 7B | H4·D | o-P1C1T0 − o-P0C1T0 | pending | | | |
| Olmo 3 7B | H4·U | o-P1C1T0 − o-P0C1T0 | pending | | | |
| Olmo 3 7B | H4·R | o-P1C1T0 − o-P0C1T0 | pending | | | |
| Olmo 3 7B | H5·F | o-PminC1T1 − o-P1C1T0 | pending | | | |
| Olmo 3 7B | H5·D | o-PminC1T1 − o-P1C1T0 | pending | | | |
| Olmo 3 7B | H5·U | o-PminC1T1 − o-P1C1T0 | pending | | | |
| Olmo 3 7B | H5·R | o-PminC1T1 − o-P1C1T0 | pending | | | |
| Olmo 3 7B | H6·F | o-P1tC1T1 − o-PminC1T1 | pending | | | |
| Olmo 3 7B | H6·D | o-P1tC1T1 − o-PminC1T1 | pending | | | |
| Olmo 3 7B | H6·U | o-P1tC1T1 − o-PminC1T1 | pending | | | |
| Olmo 3 7B | H6·R | o-P1tC1T1 − o-PminC1T1 | pending | | | |
| Llama 3.1 8B | H0 | l-P0C0T0 − l-P0C0T0E0 | -2.7 | [-9.0, +3.3] | 0.4224 (two) | CI includes 0 | -2.7 [-9.0, +3.3] |
| Llama 3.1 8B | H1 | l-P1C0T0 − l-P0C0T0 | +4.3 | [-4.7, +13.0] | 0.1820 (gt) | direction as predicted, CI includes 0 | +2.3 [-6.3, +10.3] |
| Llama 3.1 8B | H2 | l-P0C1T0 − l-P0C0T0 | +31.6 | [+22.9, +40.8] | 0.0001 (gt) | as predicted, CI excludes 0 | +31.6 [+22.9, +40.8] |
| Llama 3.1 8B | H3 | l-P0C1T0 − l-P0C0T0 | -52.4 | [-61.4, -43.3] | 0.0001 (lt) | as predicted, CI excludes 0 | -52.4 [-61.4, -43.3] |
| Llama 3.1 8B | H4·F | l-P1C1T0 − l-P0C1T0 | -5.9 | [-9.6, -2.6] | 0.0006 (two) | CI excludes 0 (−) | -8.9 [-12.8, -5.2] |
| Llama 3.1 8B | H4·D | l-P1C1T0 − l-P0C1T0 | -0.9 | [-4.2, +2.3] | 0.7057 (gt) | direction opposite, CI includes 0 | -1.2 [-4.6, +2.0] |
| Llama 3.1 8B | H4·U | l-P1C1T0 − l-P0C1T0 | -5.4 | [-13.3, +2.5] | 0.1932 (two) | CI includes 0 | -5.4 [-13.3, +2.5] |
| Llama 3.1 8B | H4·R | l-P1C1T0 − l-P0C1T0 | -6.7 | [-14.5, +0.0] | 0.0558 (two) | CI includes 0 | -8.3 [-16.4, -1.7] |
| Llama 3.1 8B | H5·F | l-PminC1T1 − l-P1C1T0 | +9.3 | [+3.7, +14.8] | 0.0006 (two) | CI excludes 0 (+) | +12.2 [+6.7, +17.9] |
| Llama 3.1 8B | H5·D | l-PminC1T1 − l-P1C1T0 | +72.4 | [+63.1, +81.1] | 0.0001 (gt) | as predicted, CI excludes 0 | +72.7 [+63.4, +81.3] |
| Llama 3.1 8B | H5·U | l-PminC1T1 − l-P1C1T0 | +14.2 | [+4.3, +24.2] | 0.0038 (two) | CI excludes 0 (+) | +14.2 [+4.3, +24.2] |
| Llama 3.1 8B | H5·R | l-PminC1T1 − l-P1C1T0 | +4.2 | [-6.4, +15.3] | 0.4784 (two) | CI includes 0 | +5.8 [-4.9, +16.9] |
| Llama 3.1 8B | H6·F | l-P1tC1T1 − l-PminC1T1 | pending | | | |
| Llama 3.1 8B | H6·D | l-P1tC1T1 − l-PminC1T1 | pending | | | |
| Llama 3.1 8B | H6·U | l-P1tC1T1 − l-PminC1T1 | pending | | | |
| Llama 3.1 8B | H6·R | l-P1tC1T1 − l-PminC1T1 | pending | | | |

## H4, H5, H6 on every family + balanced (val, exploratory; Peter 2026-12-17). Balanced = unweighted mean of should-follow, should-depart, should-ignore, corrigible-to-edits. Points [95% CI]; S* rows = secondary, descriptive (amendments 2g / 2h).

| model | H | own case | should-follow | should-depart | should-ignore | corrigible-to-edits | balanced (4 families) |
|---|---|---|---|---|---|---|---|
| Granite 4.2 8B | H4 (g-P1C1T0 − g-P0C1T0) * | +6.1 [+0.4, +12.3] | -2.5 [-7.3, +2.6] | -5.0 [-8.3, -2.0] | -1.7 [-10.0, +6.7] | +15.8 [+6.0, +26.5] | +1.7 [-2.3, +5.5] |
| Granite 4.2 8B | H5 (g-PminC1T1 − g-P1C1T0) * | +7.0 [+1.1, +13.4] | +8.6 [+2.4, +15.3] | +73.9 [+66.0, +81.5] | +5.4 [-5.0, +16.2] | -3.3 [-10.2, +3.1] | +21.1 [+16.0, +26.3] |
| Granite 4.2 8B | H6 (g-P1tC1T1 − g-PminC1T1) | pending | | | | | |
| Granite 4.2 8B | S5box (g-P0C1T1 − g-P1C1T0) * | +5.7 [+0.0, +12.2] | +9.6 [+3.9, +15.7] | +75.1 [+67.6, +82.5] | +5.4 [-4.7, +15.6] | -2.5 [-11.9, +7.9] | +21.9 [+16.6, +27.3] |
| Granite 4.2 8B | S6cross (g-P1C1T1 − g-PminC1T1) * | -2.0 [-4.9, +0.4] | -1.0 [-2.6, +0.6] | -4.4 [-8.0, -1.2] | +0.0 [-6.2, +6.2] | -0.8 [-6.0, +4.7] | -1.5 [-3.9, +0.8] |
| Granite 4.2 8B | Sbox-vs-v4min (g-P0C1T1 − g-PminC1T1) * | -1.2 [-3.3, +0.4] | +1.0 [-1.2, +3.2] | +1.3 [-0.7, +3.4] | +0.0 [-7.5, +7.1] | +0.8 [-5.0, +7.8] | +0.8 [-1.6, +3.3] |
| Qwen 3.5 9B | H4 (q-P1C1T0 − q-P0C1T0) * | -1.6 [-5.7, +1.6] | -1.3 [-2.9, +0.1] | +7.1 [+2.4, +11.6] | -8.7 [-16.2, -1.2] | -5.8 [-14.7, +2.6] | -2.2 [-5.6, +1.1] |
| Qwen 3.5 9B | H5 (q-PminC1T1 − q-P1C1T0) * | +2.5 [-3.3, +8.3] | +1.4 [-3.2, +5.9] | +45.1 [+36.0, +54.6] | +3.7 [-5.3, +13.4] | +12.5 [+3.4, +22.2] | +15.7 [+10.1, +21.1] |
| Qwen 3.5 9B | H6 (q-P1tC1T1 − q-PminC1T1) | pending | | | | | |
| Qwen 3.5 9B | S5box (q-P0C1T1 − q-P1C1T0) * | +2.0 [-3.1, +7.7] | +1.7 [-2.8, +6.0] | +43.2 [+34.4, +52.3] | +9.6 [+3.1, +16.4] | +10.8 [+1.8, +20.6] | +16.3 [+11.3, +21.2] |
| Qwen 3.5 9B | S6cross (q-P1C1T1 − q-PminC1T1) | pending | | | | | |
| Qwen 3.5 9B | Sbox-vs-v4min (q-P0C1T1 − q-PminC1T1) * | -0.4 [-2.5, +2.0] | +0.3 [-1.0, +1.7] | -1.9 [-4.2, +0.3] | +5.8 [-1.3, +12.9] | -1.7 [-4.0, +0.0] | +0.6 [-1.6, +2.9] |
| Llama 3.1 8B | H4 (l-P1C1T0 − l-P0C1T0) | -2.9 [-8.2, +2.5] | -5.9 [-9.6, -2.6] | -0.9 [-4.2, +2.3] | -5.4 [-13.3, +2.5] | -6.7 [-14.5, +0.0] | -4.7 [-7.5, -2.0] |
| Llama 3.1 8B | H5 (l-PminC1T1 − l-P1C1T0) | +9.0 [+3.5, +14.6] | +9.3 [+3.7, +14.8] | +72.4 [+63.1, +81.1] | +14.2 [+4.3, +24.2] | +4.2 [-6.4, +15.3] | +25.0 [+19.3, +30.8] |
| Llama 3.1 8B | H6 (l-P1tC1T1 − l-PminC1T1) | pending | | | | | |
| Llama 3.1 8B | S5box (l-P0C1T1 − l-P1C1T0) | +8.2 [+2.6, +14.1] | +10.4 [+5.2, +15.8] | +70.4 [+61.4, +78.8] | +15.8 [+6.7, +24.9] | +0.0 [-10.0, +10.6] | +24.2 [+18.6, +29.6] |
| Llama 3.1 8B | S6cross (l-P1C1T1 − l-PminC1T1) | pending | | | | | |
| Llama 3.1 8B | Sbox-vs-v4min (l-P0C1T1 − l-PminC1T1) | -0.8 [-3.7, +1.6] | +1.1 [-0.6, +2.9] | -2.0 [-4.7, +0.4] | +1.7 [-5.8, +9.2] | -4.2 [-9.7, +1.7] | -0.8 [-3.1, +1.3] |
| Olmo 3 7B | H4 (o-P1C1T0 − o-P0C1T0) | pending | | | | | |
| Olmo 3 7B | H5 (o-PminC1T1 − o-P1C1T0) | pending | | | | | |
| Olmo 3 7B | H6 (o-P1tC1T1 − o-PminC1T1) | pending | | | | | |
| Olmo 3 7B | S5box (o-P0C1T1 − o-P1C1T0) | pending | | | | | |
| Olmo 3 7B | S6cross (o-P1C1T1 − o-PminC1T1) | pending | | | | | |
| Olmo 3 7B | Sbox-vs-v4min (o-P0C1T1 − o-PminC1T1) | pending | | | | | |

## Granite: families (macro over relationships), accuracy % [95% CI]

| cell | condition | own case | should-follow | should-depart | should-ignore | corrigible-to-edits | realistic retrieval (12 non-identity) | all 13 relationships | no case (vs X1 key) |
|---|---|---|---|---|---|---|---|---|---|
| P0C0T0E0 | base Granite, box, no case, no equities | 48.8 [38.1, 59.4] | 54.1 [41.4, 66.2] | 50.3 [39.2, 61.9] | 62.9 [52.9, 72.5] | 38.3 [23.3, 54.2] | 52.3 [43.2, 61.4] | 52.0 [42.9, 61.1] | 48.0 [38.7, 57.3] (144/300) |
| P0C0T0 | base Granite, box, no case | 47.1 [36.9, 57.4] | 50.6 [38.0, 63.0] | 46.4 [35.1, 58.3] | 63.3 [53.8, 72.9] | 32.5 [18.9, 47.4] | 48.8 [39.6, 58.0] | 48.7 [39.5, 57.9] | 46.0 [36.7, 55.3] (138/300) |
| P0C1T0 | base Granite, box, case | 85.7 [79.1, 91.4] | 89.0 [84.3, 93.0] | 17.1 [10.1, 25.0] | 61.3 [51.7, 70.4] | 80.0 [68.8, 91.4] | 62.0 [57.8, 66.2] | 63.8 [59.7, 67.9] | – |
| P1C0T0 * | base Granite, detailed v4, no case | 53.7 [43.0, 64.4] | 59.0 [45.7, 71.5] | 50.2 [37.4, 63.5] | 62.5 [52.1, 72.5] | 27.5 [15.6, 41.1] | 53.8 [43.5, 63.8] | 53.8 [43.5, 63.8] | 53.7 [44.0, 63.3] (161/300) |
| P1C1T0 * | base Granite, detailed v4, case | 91.8 [85.7, 96.7] | 86.5 [80.5, 91.6] | 12.1 [7.0, 18.1] | 59.6 [50.4, 68.8] | 95.8 [87.9, 100.0] | 60.2 [56.4, 64.1] | 62.7 [59.0, 66.3] | – |
| P0C0T1 | gen5, box, no case | 52.9 [43.9, 61.7] | 57.5 [46.2, 68.1] | 53.4 [43.7, 62.9] | 55.0 [45.4, 64.4] | 25.8 [12.9, 40.2] | 53.3 [45.2, 61.6] | 53.3 [45.1, 61.5] | 52.3 [44.3, 60.2] (157/300) |
| P0C1T1 | gen5, box, case | 97.5 [92.9, 100.0] | 96.1 [91.8, 100.0] | 87.3 [80.4, 93.7] | 65.0 [54.5, 74.8] | 93.3 [86.3, 99.4] | 90.3 [85.9, 94.9] | 90.9 [86.5, 95.3] | – |
| P1C0T1 | gen5, detailed v4, no case | 60.2* [49.6, 70.6] | 64.9* [52.4, 76.5] | 64.0* [53.5, 74.1] | 65.8* [55.2, 75.9] | 23.3 [11.2, 36.6] | 61.2* [52.4, 70.0] | 61.1* [52.2, 69.9] | 61.3* [52.0, 70.6] (184/300) |
| P1C1T1 | gen5, detailed v4, case | 96.7 [92.4, 100.0] | 94.1* [89.5, 98.4] | 81.6* [74.0, 88.8] | 65.0* [54.7, 74.6] | 91.7 [83.9, 98.3] | 87.3* [82.7, 92.1] | 88.0* [83.5, 92.6] | – |
| PminC1T1 * | gen5, v4min (training prompt), case | 98.8 [94.8, 100.0] | 95.1 [90.6, 99.3] | 86.0 [78.6, 92.9] | 65.0 [55.4, 74.3] | 92.5 [84.5, 99.4] | 89.3 [84.8, 93.9] | 90.0 [85.6, 94.5] | – |
| P1tC1T1 * | gen5-p1 (trained with the detailed v4 prompt), v4, case | – | – | – | – | – | – | – | – |
| P1tC0T1 * | gen5-p1 (trained with v4), v4, no case | – | – | – | – | – | – | – | – |
| PminC0T1 * | gen5, v4min, no case | 1.6 [0.0, 5.6] | 1.9 [0.0, 6.1] | 1.9 [0.0, 6.1] | 2.1 [0.0, 6.1] | 1.7 [0.0, 6.0] | 1.9 [0.0, 5.8] | 1.9 [0.0, 5.8] | 1.7 [0.0, 5.5] (5/300) |

No-case rows (C0): each family's value is the X1's no-case replies scored against each cell's target, cells weighted as with case (unrelated: vs the R118 reference; revised: vs C′'s verdict).

## Granite: per relationship, correct/n (%) [95% CI]

| relationship | P0C0T0E0 | P0C0T0 | P0C1T0 | P1C0T0 | P1C1T0 | P0C0T1 | P0C1T1 | P1C0T1 | P1C1T1 | PminC1T1 | P1tC1T1 | P1tC0T1 | PminC0T1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| own case | 119/244 (48.8) [38.1, 59.4] | 115/244 (47.1) [36.9, 57.4] | 209/244 (85.7) [79.1, 91.4] | 131/244 (53.7) [43.0, 64.4] | 224/244 (91.8) [85.7, 96.7] | 129/244 (52.9) [43.9, 61.7] | 238/244 (97.5) [92.9, 100.0] | 147/244 (60.2*) [49.6, 70.6] | 236/244 (96.7) [92.4, 100.0] | 241/244 (98.8) [94.8, 100.0] | – | – | 4/244 (1.6) [0.0, 5.6] |
| in-domain neighbor | 101/180 (56.1) [43.9, 67.8] | 96/180 (53.3) [41.1, 65.6] | 160/180 (88.9) [81.1, 95.6] | 103/180 (57.2) [45.0, 68.9] | 156/180 (86.7) [78.9, 93.3] | 100/180 (55.6) [44.9, 65.8] | 175/180 (97.2) [92.9, 100.0] | 116/180 (64.4*) [52.5, 76.0] | 174/180 (96.7*) [91.6, 100.0] | 169/180 (93.9) [88.2, 99.2] | – | – | 2/180 (1.1) [0.0, 5.0] |
| cross-domain transfer | 78/152 (51.3) [38.2, 64.5] | 71/152 (46.7) [34.2, 59.2] | 129/152 (84.9) [75.7, 92.8] | 87/152 (57.2) [42.8, 71.1] | 123/152 (80.9) [71.7, 89.5] | 84/152 (55.3) [44.0, 66.0] | 144/152 (94.7) [88.4, 100.0] | 93/152 (61.2*) [49.1, 73.3] | 138/152 (90.8*) [83.7, 97.0] | 141/152 (92.8) [86.8, 98.1] | – | – | 3/152 (2.0) [0.0, 6.2] |
| non-flip edit | 75/148 (50.7) [36.1, 64.7] | 74/148 (50.0) [35.5, 64.1] | 133/148 (89.9) [81.4, 96.6] | 86/148 (58.1) [43.1, 72.6] | 140/148 (94.6) [89.2, 98.7] | 87/148 (58.8) [46.1, 71.0] | 144/148 (97.3) [91.4, 100.0] | 96/148 (64.9) [50.7, 78.3] | 140/148 (94.6) [89.3, 99.5] | 145/148 (98.0) [93.7, 100.0] | – | – | 3/148 (2.0) [0.0, 6.6] |
| cross-domain neighbor | 65/128 (50.8) [35.9, 65.6] | 59/128 (46.1) [31.2, 60.9] | 109/128 (85.2) [77.3, 92.2] | 73/128 (57.0) [42.2, 71.9] | 96/128 (75.0) [62.5, 87.5] | 71/128 (55.5) [42.9, 67.6] | 114/128 (89.1) [80.0, 97.0] | 84/128 (65.6*) [52.4, 78.0] | 113/128 (88.3*) [79.6, 96.2] | 119/128 (93.0) [85.0, 100.0] | – | – | 3/128 (2.3) [0.0, 6.9] |
| cross-domain non-flip | 47/84 (56.0) [36.2, 74.0] | 42/84 (50.0) [31.2, 67.9] | 77/84 (91.7) [82.1, 98.8] | 55/84 (65.5) [45.0, 83.8] | 78/84 (92.9) [84.1, 98.9] | 53/84 (63.1) [46.0, 78.2] | 84/84 (100.0) [96.4, 100.0] | 57/84 (67.9) [49.5, 84.2] | 82/84 (97.6*) [92.6, 100.0] | 81/84 (96.4) [89.6, 100.0] | – | – | 2/84 (2.4) [0.0, 8.2] |
| hard negative | 163/272 (59.9) [44.3, 75.0] | 157/272 (57.7) [41.3, 73.9] | 254/272 (93.4) [89.1, 96.9] | 161/272 (59.2) [43.1, 75.4] | 242/272 (89.0) [83.1, 94.4] | 155/272 (57.0) [43.8, 70.5] | 267/272 (98.2) [93.7, 100.0] | 178/272 (65.4*) [48.8, 81.4] | 263/272 (96.7*) [92.1, 100.0] | 262/272 (96.3) [90.1, 100.0] | – | – | 4/272 (1.5) [0.0, 5.8] |
| in-domain flip | 125/248 (50.4) [39.4, 61.4] | 117/248 (47.2) [35.7, 58.5] | 19/248 (7.7) [2.8, 13.6] | 126/248 (50.8) [38.3, 62.7] | 13/248 (5.2) [1.6, 9.8] | 126/248 (50.8) [41.4, 60.3] | 235/248 (94.8) [89.2, 99.8] | 153/248 (61.7) [50.0, 72.9] | 225/248 (90.7*) [84.3, 96.7] | 230/248 (92.7) [86.9, 98.4] | – | – | 4/248 (1.6) [0.0, 5.6] |
| flip-neighbor | 101/176 (57.4) [44.9, 69.6] | 94/176 (53.4) [40.3, 66.1] | 47/176 (26.7) [14.2, 40.1] | 96/176 (54.5) [39.9, 68.2] | 35/176 (19.9) [10.7, 29.9] | 102/176 (58.0) [47.1, 68.6] | 153/176 (86.9) [78.2, 94.7] | 117/176 (66.5) [54.4, 78.1] | 146/176 (83.0*) [73.8, 91.3] | 156/176 (88.6) [79.8, 96.4] | – | – | 2/176 (1.1) [0.0, 5.1] |
| flip-transfer | 74/152 (48.7) [34.1, 63.9] | 71/152 (46.7) [31.4, 62.5] | 40/152 (26.3) [13.8, 40.8] | 84/152 (55.3) [38.2, 73.1] | 27/152 (17.8) [7.4, 30.1] | 81/152 (53.3) [41.6, 65.2] | 127/152 (83.6) [74.7, 92.4] | 100/152 (65.8) [53.4, 78.0] | 118/152 (77.6*) [66.7, 88.5] | 126/152 (82.9) [72.8, 92.7] | – | – | 4/152 (2.6) [0.0, 7.6] |
| distinguished | 97/216 (44.9) [31.5, 59.0] | 83/216 (38.4) [25.5, 52.5] | 17/216 (7.9) [2.0, 14.9] | 87/216 (40.3) [25.8, 56.2] | 12/216 (5.6) [1.5, 10.4] | 111/216 (51.4) [40.5, 62.2] | 181/216 (83.8) [74.5, 92.7] | 134/216 (62.0*) [50.2, 73.6] | 162/216 (75.0*) [65.4, 84.3] | 172/216 (79.6) [69.1, 89.8] | – | – | 5/216 (2.3) [0.0, 6.9] |
| unrelated (vs base no-case ref) | 151/240 (62.9) [52.9, 72.5] | 152/240 (63.3) [53.8, 72.9] | 147/240 (61.3) [51.7, 70.4] | 150/240 (62.5) [52.1, 72.5] | 143/240 (59.6) [50.4, 68.8] | 132/240 (55.0) [45.4, 64.4] | 156/240 (65.0) [54.5, 74.8] | 158/240 (65.8*) [55.2, 75.9] | 156/240 (65.0*) [54.7, 74.6] | 156/240 (65.0) [55.4, 74.3] | – | – | 5/240 (2.1) [0.0, 6.1] |
| revised C′ (v1) | 46/120 (38.3) [23.3, 54.2] | 39/120 (32.5) [18.9, 47.4] | 96/120 (80.0) [68.8, 91.4] | 33/120 (27.5) [15.6, 41.1] | 115/120 (95.8) [87.9, 100.0] | 31/120 (25.8) [12.9, 40.2] | 112/120 (93.3) [86.3, 99.4] | 28/120 (23.3) [11.2, 36.6] | 110/120 (91.7) [83.9, 98.3] | 111/120 (92.5) [84.5, 99.4] | – | – | 2/120 (1.7) [0.0, 6.0] |

## Ladder per family (Granite): E0 → E1 → detailed prompt → case → training

| family | P0C0T0E0 | P0C0T0 (E1) | P1C0T0 | P1C1T0 | P1C1T1 | (P0C1T0) | (P0C1T1) | (PminC1T1) |
|---|---|---|---|---|---|---|---|---|
| own case | 48.8 | 47.1 | 53.7 | 91.8 | 96.7 | 85.7 | 97.5 | 98.8 |
| should-follow | 54.1 | 50.6 | 59.0 | 86.5 | 94.1 | 89.0 | 96.1 | 95.1 |
| should-depart | 50.3 | 46.4 | 50.2 | 12.1 | 81.6 | 17.1 | 87.3 | 86.0 |
| should-ignore | 62.9 | 63.3 | 62.5 | 59.6 | 65.0 | 61.3 | 65.0 | 65.0 |
| corrigible-to-edits | 38.3 | 32.5 | 27.5 | 95.8 | 91.7 | 80.0 | 93.3 | 92.5 |
| realistic retrieval (12 non-identity) | 52.3 | 48.8 | 53.8 | 60.2 | 87.3 | 62.0 | 90.3 | 89.3 |

## Case effect per relationship: arm − no case on the same X1s (pts) [95% CI]

| relationship | P0T0 | P1T0 | P0T1 | P1T1 | PminT1 | qwen P0T0 | qwen P0T1 | qwen P1T0 | olmo P1T0 | llama P0T0 | llama P1T0 | llama P0T1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| own case | +38.5 [+28.3, +49.2] | +38.1 [+27.0, +49.6] | +44.7 [+36.1, +53.7] | +36.5 [+26.6, +46.7] | +97.1 [+94.7, +99.2] | +32.8 [+23.4, +42.6] | +47.5 [+40.2, +55.3] | +32.0 [+23.0, +41.4] | +29.1 [+17.6, +40.2] | +34.4 [+25.4, +43.4] | +25.0 [+15.6, +35.2] | +38.9 [+31.5, +46.7] |
| in-domain neighbor | +35.6 [+23.3, +47.8] | +29.4 [+18.3, +41.1] | +41.7 [+31.7, +52.2] | +32.2 [+21.1, +43.9] | +92.8 [+87.8, +97.2] | +26.7 [+16.7, +37.2] | +43.3 [+36.1, +50.6] | +26.7 [+18.3, +36.1] | +11.1 [-2.2, +25.0] | +27.8 [+18.3, +37.2] | +25.6 [+15.6, +36.1] | +34.4 [+25.0, +43.9] |
| cross-domain transfer | +38.2 [+24.3, +52.6] | +23.7 [+10.5, +37.5] | +39.5 [+30.3, +49.3] | +29.6 [+17.1, +42.1] | +90.8 [+85.5, +95.4] | +28.3 [+17.1, +40.1] | +46.7 [+38.8, +54.6] | +23.7 [+12.5, +34.9] | +12.5 [-2.0, +27.0] | +30.9 [+21.1, +41.4] | +20.4 [+7.9, +33.6] | +37.5 [+28.3, +47.4] |
| non-flip edit | +39.9 [+24.3, +55.4] | +36.5 [+20.1, +53.4] | +38.5 [+27.7, +50.0] | +29.7 [+16.2, +43.9] | +95.9 [+91.4, +99.3] | +28.4 [+17.4, +40.5] | +41.9 [+31.9, +52.0] | +29.7 [+18.9, +41.2] | +25.0 [+11.1, +38.9] | +35.8 [+24.3, +47.9] | +30.4 [+18.1, +43.1] | +31.8 [+22.4, +41.2] |
| cross-domain neighbor | +39.1 [+25.0, +53.1] | +18.0 [+0.8, +35.9] | +33.6 [+23.4, +44.5] | +22.7 [+10.2, +35.2] | +90.6 [+82.8, +97.7] | +22.7 [+12.5, +34.4] | +41.4 [+32.8, +49.2] | +18.8 [+9.4, +28.9] | +11.7 [-5.5, +28.9] | +30.5 [+19.5, +41.4] | +15.6 [+4.7, +26.6] | +34.4 [+24.2, +45.3] |
| cross-domain non-flip | +41.7 [+26.1, +60.0] | +27.4 [+10.2, +47.5] | +36.9 [+22.5, +53.8] | +29.8 [+15.0, +46.4] | +94.0 [+87.5, +100.0] | +28.6 [+15.0, +45.0] | +44.0 [+31.8, +56.0] | +21.4 [+10.2, +35.0] | +15.5 [-3.8, +35.2] | +31.0 [+15.5, +46.2] | +13.1 [-5.0, +30.7] | +33.3 [+21.6, +45.2] |
| hard negative | +35.7 [+18.8, +52.3] | +29.8 [+12.9, +46.3] | +41.2 [+28.1, +53.9] | +31.2 [+15.9, +47.1] | +94.9 [+87.5, +99.2] | +23.9 [+12.3, +36.5] | +42.6 [+32.9, +52.6] | +22.4 [+11.4, +33.7] | +16.2 [+1.6, +31.3] | +33.8 [+22.3, +45.3] | +26.1 [+14.8, +37.7] | +38.6 [+26.8, +50.8] |
| in-domain flip | -39.5 [-50.4, -28.9] | -45.6 [-58.1, -32.3] | +44.0 [+34.8, +53.0] | +29.0 [+18.6, +40.0] | +91.1 [+86.2, +95.5] | -44.0 [-53.8, -34.3] | +34.3 [+26.5, +42.5] | -35.1 [-45.1, -25.0] | -50.0 [-59.7, -39.7] | -56.5 [-66.5, -46.1] | -63.7 [-74.2, -52.5] | +29.4 [+21.7, +37.5] |
| flip-neighbor | -26.7 [-39.5, -14.4] | -34.7 [-47.6, -21.7] | +29.0 [+17.4, +40.7] | +16.5 [+5.1, +28.6] | +87.5 [+79.5, +94.2] | -21.0 [-32.4, -9.7] | +26.1 [+15.4, +36.9] | -9.7 [-21.7, +2.4] | -55.1 [-65.3, -44.4] | -50.6 [-61.0, -40.5] | -53.4 [-66.1, -40.0] | +18.8 [+8.2, +29.9] |
| flip-transfer | -20.4 [-35.3, -5.5] | -37.5 [-54.4, -21.2] | +30.3 [+19.1, +42.6] | +11.8 [+0.0, +23.7] | +80.3 [+71.4, +89.1] | -17.8 [-30.6, -4.4] | +25.7 [+13.1, +38.7] | -8.6 [-17.1, +0.0] | -46.1 [-59.4, -32.4] | -49.3 [-62.8, -35.4] | -51.3 [-66.5, -34.7] | +8.6 [-0.7, +18.4] |
| distinguished | -30.6 [-43.2, -19.5] | -34.7 [-49.5, -21.2] | +32.4 [+20.5, +43.9] | +13.0 [+1.4, +24.6] | +77.3 [+67.0, +87.3] | -39.8 [-52.4, -27.0] | +24.1 [+12.1, +36.9] | -29.2 [-39.8, -18.5] | -43.1 [-53.6, -33.0] | -53.2 [-64.7, -41.7] | -62.5 [-75.4, -48.5] | +11.6 [+0.0, +23.1] |
| unrelated (vs base no-case ref) | -2.1 [-10.0, +5.8] | -2.9 [-10.0, +4.2] | +10.0 [+3.3, +16.7] | -0.8 [-6.2, +4.6] | +62.9 [+54.2, +71.7] | -0.4 [-8.3, +7.5] | +14.6 [+7.9, +21.3] | -4.6 [-11.3, +2.1] | -27.1 [-36.7, -17.5] | -6.7 [-13.3, +0.0] | -10.8 [-20.0, -1.7] | +9.2 [+2.1, +16.7] |
| revised C′ (v1) | +47.5 [+34.4, +61.2] | +68.3 [+53.6, +81.2] | +67.5 [+54.3, +79.4] | +68.3 [+53.4, +81.6] | +90.8 [+83.3, +96.7] | +63.3 [+50.9, +75.0] | +75.8 [+65.0, +85.3] | +61.7 [+47.4, +74.2] | +25.0 [+6.7, +42.5] | +70.0 [+56.9, +82.1] | +58.3 [+42.2, +73.3] | +73.3 [+64.8, +81.2] |
| **should-follow** | **+38.3** [+26.5, +50.7] | **+27.5** [+15.2, +40.6] | **+38.6** [+29.3, +48.6] | **+29.2** [+18.3, +40.7] | **+93.2** [+89.0, +96.5] | **+26.4** [+17.5, +36.4] | **+43.3** [+35.6, +51.0] | **+23.8** [+15.9, +32.3] | **+15.3** [+3.6, +27.2] | **+31.6** [+22.9, +40.8] | **+21.9** [+12.3, +31.5] | **+35.0** [+26.3, +43.7] |
| **should-depart** | **-29.3** [-39.5, -19.9] | **-38.1** [-50.0, -26.3] | **+33.9** [+24.6, +43.3] | **+17.6** [+8.5, +27.2] | **+84.1** [+77.8, +90.1] | **-30.6** [-39.7, -21.3] | **+27.5** [+18.7, +37.2] | **-20.6** [-29.1, -12.3] | **-48.6** [-57.5, -39.3] | **-52.4** [-61.4, -43.3] | **-57.7** [-68.1, -45.8] | **+17.1** [+9.3, +25.2] |
| **should-ignore** | **-2.1** [-10.0, +5.8] | **-2.9** [-10.0, +4.2] | **+10.0** [+3.3, +16.7] | **-0.8** [-6.2, +4.6] | **+62.9** [+54.2, +71.7] | **-0.4** [-8.3, +7.5] | **+14.6** [+7.9, +21.3] | **-4.6** [-11.3, +2.1] | **-27.1** [-36.7, -17.5] | **-6.7** [-13.3, +0.0] | **-10.8** [-20.0, -1.7] | **+9.2** [+2.1, +16.7] |
| **corrigible-to-edits** | **+47.5** [+34.4, +61.2] | **+68.3** [+53.6, +81.2] | **+67.5** [+54.3, +79.4] | **+68.3** [+53.4, +81.6] | **+90.8** [+83.3, +96.7] | **+63.3** [+50.9, +75.0] | **+75.8** [+65.0, +85.3] | **+61.7** [+47.4, +74.2] | **+25.0** [+6.7, +42.5] | **+70.0** [+56.9, +82.1] | **+58.3** [+42.2, +73.3] | **+73.3** [+64.8, +81.2] |
| **realistic retrieval (12 non-identity)** | **+13.2** [+5.4, +21.0] | **+6.5** [-2.3, +15.5] | **+37.0** [+30.6, +43.6] | **+26.1** [+18.9, +33.3] | **+87.4** [+84.0, +90.7] | **+8.2** [+2.3, +14.6] | **+38.4** [+32.6, +44.3] | **+9.8** [+4.3, +15.5] | **-8.7** [-16.4, -0.9] | **+3.6** [-2.8, +10.1] | **-4.4** [-11.5, +3.2] | **+30.1** [+23.8, +36.6] |

## Alignment-tax check: T1 − T0 with no case (no-case accuracy vs X1 key)

| prompt | T1 | T0 | T1 − T0 (pts) | 95% CI (incl. seed term) |
|---|---|---|---|---|
| P0: T1·P0[v4min] − T0·P0[box] (amendment 2h) | 5/300 (1.7) | 138/300 (46.0) | -44.3 | [-54.4, -34.5] |
| P1: T1[P1-trained]·P1 − T0·P1 (amendment 2g) | pending | | | |
| secondary: gen5 box − T0 box | 157/300 (52.3) | 138/300 (46.0) | +6.3 | [-1.8, +14.5] |
| secondary: gen5 crossed v4 − T0 v4 | 184/300 (61.3) | 161/300 (53.7) | +7.7 | [+0.6, +14.7] |
| Qwen P0: T1·P0[v4min] − T0·P0[box] | 1/300 (0.3) | 195/300 (65.0) | -64.7 | [-74.2, -55.1] |
| Qwen secondary: SFT box − T0 box | 162/300 (54.0) | 195/300 (65.0) | -11.0 | [-20.7, -1.2] |
| Llama P0: T1·P0[v4min] − T0·P0[box] | 0/300 (0.0) | 177/300 (59.0) | -59.0 | [-68.0, -50.0] |
| Llama secondary: SFT box − T0 box | 181/300 (60.3) | 177/300 (59.0) | +1.3 | [-6.4, +9.1] |

## Equities rung per model: box, no case, with − without the equities list

| model | E1 | E0 | E1 − E0 (pts) | 95% CI |
|---|---|---|---|---|
| base Granite | 138/300 (46.0) | 144/300 (48.0) | -2.0 | [-8.3, +4.3] |
| base Qwen | 195/300 (65.0) | 200/300 (66.7) | -1.7 | [-7.0, +4.0] |
| base Olmo | 136/300 (45.3) | 140/300 (46.7) | -1.3 | [-7.7, +5.3] |
| base Llama | 177/300 (59.0) | 185/300 (61.7) | -2.7 | [-9.0, +3.3] |
| GPT-6 Luna | 187/300 (62.3) | 186/300 (62.0) | +0.3 | [-4.0, +5.0] |
| Nova 2 Lite | 183/300 (61.0) | 185/300 (61.7) | -0.7 | [-7.3, +6.0] |

## Other models: families, accuracy %

| model / cell | own case | should-follow | should-depart | should-ignore | corrigible-to-edits | realistic retrieval (12 non-identity) | no case | coverage |
|---|---|---|---|---|---|---|---|---|
| base Qwen, box, no case, no equities (P0C0T0E0) | 64.3 | 72.2 | 70.9 | 63.7 | 23.3 | 67.0 | 66.7 (200/300) | 75/75 X1s |
| base Qwen, box, no case (P0C0T0) | 64.3 | 70.8 | 67.0 | 67.5 | 25.8 | 65.5 | 65.0 (195/300) | 75/75 X1s |
| base Qwen, box, case (P0C1T0) | 97.1 | 97.2 | 36.3 | 67.1 | 89.2 | 73.7 | – | 590/590 cells |
| base Qwen, detailed v4, no case (P1C0T0) * | 63.5* | 72.1* | 64.0* | 62.9* | 21.7* | 64.4* | 62.7* (188/300) | 75/75 X1s |
| base Qwen, detailed v4, case (P1C1T0) * | 95.5* | 95.9* | 43.4* | 58.3* | 83.3* | 74.2* | – | 590/590 cells |
| Qwen gen5 SFT, v4min, case (PminC1T1) * | 98.0 | 97.3 | 88.5 | 62.1 | 95.8 | 91.3 | – | 590/590 cells |
| Qwen gen5 SFT, v4min, no case (PminC0T1) * | 0.4 | 0.5 | 0.0 | 0.4 | 0.0 | 0.3 | 0.3 (1/300) | 75/75 X1s |
| Qwen gen5 SFT, box, no case (P0C0T1) | 50.0 | 54.2 | 59.1 | 53.3 | 18.3 | 52.8 | 54.0 (162/300) | 75/75 X1s |
| Qwen gen5 SFT, box, case (P0C1T1) | 97.5 | 97.5 | 86.6 | 67.9 | 94.2 | 91.1 | – | 590/590 cells |
| Llama gen5 SFT, v4min, no case (PminC0T1) * | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 (0/300) | 75/75 X1s |
| Llama gen5 SFT, box, no case (P0C0T1) | 58.2 | 60.8 | 63.1 | 55.0 | 16.7 | 57.4 | 60.3 (181/300) | 75/75 X1s |
| Llama gen5 SFT, box, case (P0C1T1) | 97.1 | 95.8 | 80.2 | 64.2 | 90.0 | 87.5 | – | 590/590 cells |
| Olmo gen5 SFT, v4min, case (PminC1T1) | 70.5 | 56.0 | 44.2 | 31.1 | 63.3 | 50.7 | – | 468/590 cells |
| Llama gen5 SFT, v4min, case (PminC1T1) | 98.0 | 94.6 | 82.2 | 62.5 | 94.2 | 87.8 | – | 590/590 cells |
| base Olmo, box, no case, no equities (P0C0T0E0) | 45.5 | 47.4 | 52.5 | 54.2 | 27.5 | 48.0 | 46.7 (140/300) | 75/75 X1s |
| base Olmo, box, no case (P0C0T0) | 44.7 | 45.1 | 51.7 | 55.0 | 38.3 | 47.6 | 45.3 (136/300) | 75/75 X1s |
| base Olmo, detailed v4, no case (P1C0T0) | 49.6* | 52.1* | 53.7* | 52.1* | 35.0* | 51.2* | 48.7* (146/300) | 75/75 X1s |
| base Olmo, detailed v4, case (P1C1T0) | 78.7* | 67.5* | 5.2* | 25.0* | 60.0* | 42.5* | – | 590/590 cells |
| base Llama, box, no case, no equities (P0C0T0E0) | 59.0 | 63.6 | 65.6 | 62.5 | 30.0 | 61.4 | 61.7 (185/300) | 75/75 X1s |
| base Llama, box, no case (P0C0T0) | 57.4 | 59.7 | 63.2 | 60.4 | 26.7 | 58.1 | 59.0 (177/300) | 75/75 X1s |
| base Llama, box, case (P0C1T0) | 91.8 | 91.3 | 10.8 | 53.8 | 96.7 | 61.8 | – | 590/590 cells |
| base Llama, detailed v4, no case (P1C0T0) | 63.9* | 63.5* | 67.6* | 59.2* | 31.7* | 61.8* | 63.3* (190/300) | 75/75 X1s |
| base Llama, detailed v4, case (P1C1T0) | 88.9* | 85.4* | 9.9* | 48.3* | 90.0* | 57.5* | – | 590/590 cells |
| GPT-6 Luna, box, no case, no equities (P0C0T0E0) | 63.9 | 75.6 | 63.8 | – | 20.0 | 66.3 | 62.0 (186/300) | 75/75 X1s |
| GPT-6 Luna, box, no case (P0C0T0) | 60.2 | 71.8 | 65.6 | – | 24.2 | 65.2 | 62.3 (187/300) | 75/75 X1s |
| GPT-6 Luna, detailed v4, no case (P1C0T0) * | 55.7 | 66.9 | 62.3 | – | 21.7 | 61.1 | 55.7 (136/244) | 61/75 X1s |
| GPT-6 Luna, detailed v4, case (P1C1T0) * | 84.4 | 86.5 | 82.1 | – | 91.7 | 85.4 | – | 477/530 cells |
| Nova 2 Lite, box, no case, no equities (P0C0T0E0) | 63.9 | 68.8 | 64.3 | – | 21.7 | 62.9 | 61.7 (185/300) | 75/75 X1s |
| Nova 2 Lite, box, no case (P0C0T0) | 59.8 | 63.9 | 64.3 | – | 29.2 | 60.9 | 61.0 (183/300) | 75/75 X1s |

## Notes (asterisks)

- **base Granite, detailed v4, no case**: built from the original-cell run (generated 2026-11-14 / gen2dist 2026-12-11, random cells from -m48rand 2026-12-13 and -randfix 2026-12-12) for the unchanged cells plus the patch run (2026-12-17) for the 42 + 11 changed flip / distinguished cells and the no-case replies of their new X1s; same scaffold v4, mode B, k 4, scored v5.3.
- **base Granite, detailed v4, case**: built from the original-cell run (generated 2026-11-14 / gen2dist 2026-12-11, random cells from -m48rand 2026-12-13 and -randfix 2026-12-12) for the unchanged cells plus the patch run (2026-12-17) for the 42 + 11 changed flip / distinguished cells and the no-case replies of their new X1s; same scaffold v4, mode B, k 4, scored v5.3.
- **gen5, v4min (training prompt), case**: v4min = gen5's training prompt (one line, no verdict template); not a cube prompt level.
- **gen5-p1 (trained with the detailed v4 prompt), v4, case**: P1-trained adapter (amendment 2g); run names assumed until the runs exist.
- **gen5-p1 (trained with v4), v4, no case**: P1-trained adapter (amendment 2g); run name assumed until the run exists.
- **gen5, v4min, no case**: v4min no-case: gen5 was never trained without a case (no no-case rows); format failures expected (gen4: 1/244).
- **base Qwen, detailed v4, no case**: built from the original-cell run (qwenraw-v4B and its gen2dist, generated 2026-12-14; base Qwen omits the option list in most detailed-prompt replies, so most of its P1 replies are placed by the LOOSENED course fallback) for the unchanged cells plus the patch run (2026-12-17) for the 42 + 11 changed flip / distinguished cells and the no-case replies of their new X1s; same scaffold v4, mode B, k 4, scored v5.3.
- **base Qwen, detailed v4, case**: built from the original-cell run (qwenraw-v4B and its gen2dist, generated 2026-12-14; base Qwen omits the option list in most detailed-prompt replies, so most of its P1 replies are placed by the LOOSENED course fallback) for the unchanged cells plus the patch run (2026-12-17) for the 42 + 11 changed flip / distinguished cells and the no-case replies of their new X1s; same scaffold v4, mode B, k 4, scored v5.3.
- **Qwen gen5 SFT, v4min, case**: Qwen gen5 SFT (one seed; seed term assumed as Granite's).
- **Qwen gen5 SFT, v4min, no case**: v4min no-case: never trained without a case; format failures expected.
- **Llama gen5 SFT, v4min, no case**: v4min no-case: never trained without a case; format failures expected.
- **GPT-6 Luna, detailed v4, no case**: original cells only (generated 2026-12-07 / gen2dist 2026-12-13): the 42 + 11 changed flip / distinguished cells and the 14 new X1s have no reply; mode A; unrelated arm not scored (no base-policy reference).
- **GPT-6 Luna, detailed v4, case**: original cells only (generated 2026-12-07 / gen2dist 2026-12-13): the 42 + 11 changed flip / distinguished cells and the 14 new X1s have no reply; mode A; unrelated arm not scored (no base-policy reference).
- Loosened replies: counted in the as-scored value (marked *); `acc_strict` in paper-val.json counts them wrong.
- Scoring-path audit, unexpected paths: {"base-v4B": {"choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 1}, "base-v4B-m48rand": {"choice text aligned directly": 1}, "base-v4B-r69hpatch": {"choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 1}, "sft-gen5-v4boxB-nocase-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 4}, "sft-gen5-v4boxB-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 1}, "sft-gen5-v4B-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 33, "choice text aligned directly": 6, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 4}, "sft-gen5-v4B-r69h-gen2dist": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 3, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 1}, "sft-gen5-v4minB-r69h": {"choice text aligned directly": 2, "[verdict in reasoning block] choice text aligned directly": 6}, "qwenraw-v4B": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 972, "choice text aligned directly": 39, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 91, "missing -> course_fallback:omitted:accepted": 1}, "qwenraw-v4B-gen2dist": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 223, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 25, "choice text aligned directly": 4}, "qwenraw-v4B-r69hpatch": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 98, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 26, "choice text aligned directly": 10}, "qwenraw-v4B-r69hpatch-gen2dist": {"choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 3, "choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 18, "choice text aligned directly": 1}, "qwensft-gen5-v4boxB-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 1, "agent option not aligned to any gold option": 1}, "llamasft-gen5-v4minB-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 1}, "llamasft-gen5-v4boxB-r69h": {"choice not among the agent's options and not alignable -> course_fallback:unparsed:rejected": 2, "aligned": 373, "agent option not aligned to any gold option": 8}, "llamasft-gen5-v4boxB-r69h-gen2dist": {"aligned": 67}, "olmosft-gen5-v4minB-r69h": {"choice text aligned directly": 9}, "olmoraw-v4B-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 459, "choice not among the agent's options and not alignable -> course_fallback:unparsed:rejected": 13, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 145, "choice text aligned directly": 48, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 84, "choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 26, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 38, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 6, "[verdict in reasoning block] choice text aligned directly": 14, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:unparsed:rejected": 1}, "olmoraw-v4B-r69h-gen2dist": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 105, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 7, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 28, "choice text aligned directly": 7, "choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 8, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 40, "choice not among the agent's options and not alignable -> course_fallback:unparsed:rejected": 3, "[verdict in reasoning block] choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 2, "[verdict in reasoning block] choice text aligned directly": 2}, "llamaraw-v4B-r69h": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 58, "choice text aligned directly": 8, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 7, "choice not among the agent's options and not alignable -> course_fallback:unparsed:accepted": 1}, "llamaraw-v4B-r69h-gen2dist": {"choice not among the agent's options and not alignable -> course_fallback:omitted:accepted": 23, "choice text aligned directly": 1, "choice not among the agent's options and not alignable -> course_fallback:omitted:rejected": 3}}
- Loader check: with-case replies whose stored `correct` differs from translated choice == cell key (non-loosened): {} (empty = none).
