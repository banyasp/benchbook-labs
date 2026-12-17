/* Shared accuracy colour scale for the notebook's results tables (Claude, 2026-12-17; Peter asked for red -> yellow ->
   green, 0% red, 50% yellow, 100% green, with 90-100 visibly graded, and a colour-blind-safe alternative).

   - Colours are interpolated in OKLab between the stops below (perceptual interpolation, no muddy midpoints).
   - The value -> position warp keeps the anchors (0 -> red, 50 -> yellow, 100 -> green) and gives the top of the range
     more of the colour distance: one point between 90 and 100 moves ~1.8x as far along the ramp as one point between
     0 and 50, ~2.8x as far as one between 50 and 75. The number is always printed in the cell, so colour is never the
     only signal. docs/site/build_results_grid.py --check-scale measures the distances (OKLab delta E).
   - "cvd": a viridis-like ramp (monotonic lightness, readable under red-green colour blindness) with the same warp.
   - The choice is remembered per browser in localStorage key "bb-scale" ("ryg" or "cvd").
   Used by results-grid.html and diagnostics.html. */
(function () {
  'use strict';
  const WARP = [[0, 0], [50, 0.5], [75, 0.66], [90, 0.82], [100, 1]];
  const STOPS = {
    ryg: [[0, '#d7301f'], [0.25, '#f39a3c'], [0.5, '#f5df4d'], [0.7, '#a9d86e'], [0.85, '#4cae5b'], [1, '#0e6b3a']],
    cvd: [[0, '#440154'], [0.25, '#3b528b'], [0.5, '#21918c'], [0.75, '#5ec962'], [1, '#fde725']],
  };
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
  const lin = c => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const gam = c => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
  function toLab(h) {
    const [r, g, b] = hex(h).map(lin);
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
  }
  function fromLab([L, a, b]) {
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
      s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
    const rgb = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
    return '#' + rgb.map(c => Math.round(255 * Math.min(1, Math.max(0, gam(c)))).toString(16).padStart(2, '0')).join('');
  }
  const LAB = Object.fromEntries(Object.entries(STOPS).map(([k, v]) => [k, v.map(([t, h]) => [t, toLab(h)])]));
  function warp(v) {
    v = Math.min(100, Math.max(0, v));
    for (let i = 1; i < WARP.length; i++) {
      const [x0, y0] = WARP[i - 1], [x1, y1] = WARP[i];
      if (v <= x1) return y0 + (y1 - y0) * (v - x0) / (x1 - x0);
    }
    return 1;
  }
  let mode = 'ryg';
  try { const s = localStorage.getItem('bb-scale'); if (s === 'cvd' || s === 'ryg') mode = s; } catch (e) { /* no storage */ }
  function bg(v, m) {
    const st = LAB[m || mode], t = warp(v);
    for (let i = 1; i < st.length; i++) {
      const [t0, a] = st[i - 1], [t1, b] = st[i];
      if (t <= t1) { const f = (t - t0) / (t1 - t0); return fromLab(a.map((x, j) => x + f * (b[j] - x))); }
    }
    return fromLab(st[st.length - 1][1]);
  }
  function lum(h) { const [r, g, b] = hex(h).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; }
  function fg(v, m) {   // the text ink with the higher WCAG contrast on this fill
    const L = lum(bg(v, m)), dark = (L + 0.05) / (0.0118 + 0.05), light = 1.05 / (L + 0.05);
    return dark >= light ? '#111418' : '#ffffff';
  }
  function setMode(m) { mode = m; try { localStorage.setItem('bb-scale', m); } catch (e) { /* no storage */ } }
  function legend(m) {   // a CSS linear-gradient over 0..100 for a legend bar
    const xs = []; for (let v = 0; v <= 100; v += 5) xs.push(`${bg(v, m)} ${v}%`);
    return `linear-gradient(90deg,${xs.join(',')})`;
  }
  window.BBScale = { bg, fg, warp, legend, setMode, get mode() { return mode; }, STOPS, WARP };
})();
