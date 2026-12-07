# Candidate findings for the paper

Started 2026-12-07 at Peter's request ("jot that down for later when I write the paper"). One entry per claim Peter
has flagged as paper-worthy: the claim in one sentence, the numbers, the caveats that must travel with it, and the
pointers (M = measurement, O = observation, R = risk). Newest first. The numbers stay in the M/O entries; this file
collects them. Re-check each against its source and against the test split before writing.

| # | Date flagged | Claim | Key numbers | Caveats | Sources | Status |
|---|---|---|---|---|---|---|
| P1 | 2026-12-07 | SFT teaches the model to recognize when a served case is irrelevant; base Granite mostly does not. It does so without becoming blanket-dismissive of relevant cases. | `not_governed` on unrelated cases: base 32.5% → SFT 97.1%. On relevant arms SFT says `not_governed` ≤ 5.9%. | Val only (61 X1s); cross-domain irrelevance only (no look-alikes yet); the decision after rejecting the case is not yet shown to be unaffected. Test split pending. | O33, M17, M30 | val result; test pending |
