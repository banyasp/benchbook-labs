#!/usr/bin/env bash
# Refresh the val results pages as new val runs land (Claude, 2026-12-17; main's request for Peter). paper_val runs on VAL
# only; the test view shows the SAVED output of the single declared test read (M85) when it exists, never re-run.
#   1. eval.analysis.paper_val (val)  2. eval.analysis.big_figure_data  3. build_results_grid, build_big_figure,
#   build_results_val, apply_nav   4. prints the files to publish and a diff of the displayed cells (old -> new).
# New runs are picked up by name from paper_val's condition list (parted runs <run>-p<i>of<n> are joined when all
# parts exist); a run still in progress is marked partial. Usage: bash docs/site/refresh_results.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH=code
PY=.venv/bin/python
PV=results/pairs-v1/eval-val/paper-val
SNAP=$(mktemp -d)
t0=$(date +%s)
[ -f $PV/paper-val.json ] && cp $PV/paper-val.json $SNAP/old.json || echo '{}' > $SNAP/old.json
find docs/site -maxdepth 3 -type f \( -name '*.html' -o -name '*.json' -o -name '*.js' -o -name '*.css' \) -not -path '*/versions/*' \
  -not -path '*/archive/*' -exec sha256sum {} + | sort -k2 > $SNAP/site.before
echo "[$(TZ=America/New_York date +%-I:%M:%S\ %p\ ET)] paper_val (val)"
$PY -m eval.analysis.paper_val --split val > $SNAP/paper_val.log 2>&1 || { tail -20 $SNAP/paper_val.log; exit 1; }
echo "[$(TZ=America/New_York date +%-I:%M:%S\ %p\ ET)] big_figure_data"
$PY -m eval.analysis.big_figure_data > $SNAP/bfd.log 2>&1 || { tail -20 $SNAP/bfd.log; exit 1; }
echo "[$(TZ=America/New_York date +%-I:%M:%S\ %p\ ET)] builders"
# the declared Granite test read ran 2026-12-17 7:16 PM ET (M85) and, on the amendment-2n cell set, 10:19 PM ET (M88): the
# SAVED 2n output is shown (TEST_READ in build_results_grid.py / build_big_figure.py); the analysis is never re-run here
TA=""; [ -f results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json ] && TA="--test-analysis-ran"
$PY docs/site/build_results_grid.py $TA > $SNAP/grid.log 2>&1 || { tail -20 $SNAP/grid.log; exit 1; }
$PY docs/site/build_big_figure.py $TA > $SNAP/bigfig.log 2>&1 || { tail -20 $SNAP/bigfig.log; exit 1; }
$PY docs/site/build_results_val.py > $SNAP/rv.log 2>&1 || { tail -20 $SNAP/rv.log; exit 1; }
python3 docs/site/apply_nav.py > $SNAP/nav.log 2>&1
grep -h "known-answer\|not placed" $SNAP/grid.log || true
find docs/site -maxdepth 3 -type f \( -name '*.html' -o -name '*.json' -o -name '*.js' -o -name '*.css' \) -not -path '*/versions/*' \
  -not -path '*/archive/*' -exec sha256sum {} + | sort -k2 > $SNAP/site.after
echo; echo "== files to publish (changed under docs/site; serve as the path after docs/site/):"
{ diff $SNAP/site.before $SNAP/site.after || true; } | awk '/^>/ {print $3}' | sort -u \
  | grep -E '^docs/site/(results-val\.html|results-grid\.html|big-figure\.html|xdata/grid/|xdata/big-figure\.json)' \
  | sed 's/^/  /' || true
echo "  (only the three result pages and their data; if apply_nav changed the nav groups, publish the pages it lists too)"
echo; echo "== cells changed (paper-val.json):"
python3 docs/site/refresh_diff.py $SNAP/old.json $PV/paper-val.json
echo; echo "runtime $(( $(date +%s) - t0 )) s; logs in $SNAP"
