/* Shared code for explorer.html, scenarios.html and arms.html.
   Data: xdata/ (built by build_explorer.py). Values from data files are text: always escaped before joining HTML. */
window.XP = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const pct = (a, b) => b ? (100 * a / b).toFixed(1) + '%' : '–';
  const cache = {};

  async function json(url, bar) {
    if (cache[url]) return cache[url];
    const p = (async () => {
      const r = await fetch(url);
      if (!r.ok) throw new Error(url + ': HTTP ' + r.status);
      if (!bar || !r.body) return r.json();
      const rd = r.body.getReader(); const parts = []; let got = 0;
      const total = +r.headers.get('Content-Length') || 0;
      for (;;) {
        const {done, value} = await rd.read(); if (done) break;
        parts.push(value); got += value.length;
        bar(got, total);
      }
      const all = new Uint8Array(got); let o = 0; for (const x of parts) { all.set(x, o); o += x.length; }
      return JSON.parse(new TextDecoder().decode(all));
    })();
    cache[url] = p;
    try { return await p; } catch (e) { delete cache[url]; throw e; }
  }

  // ---------- index (rows)
  let IX = null;
  async function index(bar) {
    if (IX) return IX;
    IX = await json('xdata/index.json', bar);
    IX.v = (k, i) => IX.dict[k][IX.col[k][i]];
    IX.ids = {};
    for (let i = 0; i < IX.n; i++) IX.ids[IX.v('ds', i) + '-' + slug(IX.v('id', i))] = i;
    return IX;
  }
  const slug = s => String(s).replace(/[^A-Za-z0-9-]+/g, '-').replace(/^-+|-+$/g, '');

  async function text(id) {
    if (id == null || id < 0) return null;
    const st = IX.tstarts; let lo = 0, hi = st.length - 1;
    while (lo < hi) { const m = (lo + hi + 1) >> 1; if (st[m] <= id) lo = m; else hi = m - 1; }
    const arr = await json('xdata/t/' + lo + '.json');
    return arr[id - st[lo]];
  }

  // ---------- scenarios
  let SC = null;
  async function scenIndex(bar) {
    if (SC) return SC;
    const d = await json('xdata/scen.json', bar);
    SC = {list: d.scen, by: {}};
    for (const s of d.scen) SC.by[s.id] = s;
    return SC;
  }
  async function scenario(sid) {
    await scenIndex();
    const s = SC.by[sid]; if (!s) return null;
    const sh = await json('xdata/s/' + s.sh + '.json');
    return Object.assign({meta: s}, sh[sid]);
  }

  // ---------- colours: stable per value (rank over the full data, never the filtered rank)
  const REL = {follows: 'var(--r-follows)', flips: 'var(--r-flips)', not_governed: 'var(--r-ng)', distinguished: 'var(--r-dist)', 'no case': 'var(--r-none)'};
  const SLOTS = 8;
  // Arms: composite encoding (hue = the arm's relation, shade = the arm), so all arms stay distinct without
  // cycling the categorical palette: follows = blues, flips = ambers, not_governed = greys, distinguished = green
  // (as on generations.html; red until 2026-12-15). gen4's revised compositions: blue / amber shades of their own.
  const ARMC = {self: '#0e3d7e', neighbor: '#1b64be', transfer: '#338ced', noflip: '#6aabf1', xd_neighbor: '#9dc8f7',
    xd_noflip: '#cce3fd', revised: '#519ced', hardneg: '#5b3fd0', same_domain_flip: '#b87400', transfer_flip: '#f2a600',
    flip_neighbor: '#ffd36b', distinguished: '#00a05a', random: '#6c7380', lookalike: '#b4b9c2', nocase: '#2b2f38', control: '#2b2f38',
    revised_neighbor: '#2a4f8f', revised_transfer: '#7fa7e0', revised_noflip: '#b3c9ec', revised_xd_neighbor: '#4878c0',
    revised_xd_noflip: '#dbe6f7', revised_same_domain_flip: '#8a5600', revised_transfer_flip: '#ffbf3f'};
  function colourMap(values, dim) {
    const m = {};
    values.forEach((v, i) => { m[v] = (dim === 'arm' || dim === 'src') && ARMC[v] ? ARMC[v] : dim === 'rel' && REL[v] ? REL[v] : (i < SLOTS ? `var(--c${i + 1})` : 'var(--cO)'); });
    m.__other = 'var(--cO)';
    return m;
  }
  const relClass = r => ({follows: 'follows', flips: 'flips', not_governed: 'not_governed', distinguished: 'distinguished'}[r] || 'none');

  // ---------- pie (SVG, drawn in a 100x100 box, scaled by CSS)
  function pie(items, total, opts = {}) {
    // items: [{k, n, col, on}]
    let a0 = -Math.PI / 2, out = '';
    const R = 49, C = 50;
    const live = items.filter(x => x.n > 0);
    if (live.length === 1) {
      const x = live[0];
      return `<svg class="pie" viewBox="0 0 100 100" role="img" aria-label="${esc(opts.label || '')}"><circle cx="50" cy="50" r="${R}" fill="${x.col}" data-k="${esc(x.k)}" style="cursor:pointer"><title>${esc(x.k)}: ${fmt(x.n)} (${pct(x.n, total)})</title></circle></svg>`;
    }
    for (const x of live) {
      const a1 = a0 + 2 * Math.PI * x.n / total;
      const large = a1 - a0 > Math.PI ? 1 : 0;
      const p = `M${C},${C} L${C + R * Math.cos(a0)},${C + R * Math.sin(a0)} A${R},${R} 0 ${large} 1 ${C + R * Math.cos(a1)},${C + R * Math.sin(a1)} Z`;
      out += `<path d="${p}" fill="${x.col}" data-k="${esc(x.k)}" class="${x.on ? 'on' : (opts.anyOn ? 'dim' : '')}"><title>${esc(x.k)}: ${fmt(x.n)} (${pct(x.n, total)})</title></path>`;
      a0 = a1;
    }
    return `<svg class="pie" viewBox="0 0 100 100" role="img" aria-label="${esc(opts.label || '')}">${out}</svg>`;
  }

  // ---------- YAML documents of a structured reply
  function docs(t) {
    if (!t) return [];
    t = t.replace(/^<think>[\s\S]*?<\/think>/, '');
    return t.split(/\n---\s*\n/).map(s => s.trim()).filter(Boolean).map(s => {
      const m = s.match(/^kind:\s*(\S+)/m); return {kind: m ? m[1] : '(no kind)', text: s};
    });
  }
  const yhl = s => esc(s).replace(/^(\s*-?\s*)([A-Za-z_]+):/gm, '$1<span class="k">$2</span>:')
    .replace(/\b((?:LIVE|REF\d)-[A-Za-z]+\d+)\b/g, '<span class="id">$1</span>');
  function verdictOf(t) {
    const d = docs(t).find(x => x.kind === 'verdict'); const o = {};
    if (!d) return o;
    for (const k of ['choice', 'relation', 'via']) { const m = d.text.match(new RegExp('^' + k + ':\\s*(.*)$', 'm')); o[k] = m ? m[1].replace(/^"|"$/g, '').trim() : null; }
    if (['null', '~', '', '[]'].includes(o.via)) o.via = null;
    return o;
  }
  function docTabs(el, t, label, start) {
    const ds = docs(t); let cur = Math.max(0, start ? ds.findIndex(d => d.kind === start) : 0);
    const draw = () => {
      el.innerHTML = `<div class="tabs" role="tablist" aria-label="${esc(label)}">${ds.map((d, i) => `<button role="tab" aria-selected="${i === cur}" data-i="${i}">${esc(d.kind)}</button>`).join('')}<button role="tab" aria-selected="${cur === -1}" data-i="-1">raw text</button><button class="copy" data-copy>Copy</button></div>` +
        `<pre class="y">${cur === -1 ? esc(t) : yhl(ds[cur] ? ds[cur].text : '')}</pre>`;
    };
    el.onclick = e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.hasAttribute('data-copy')) { navigator.clipboard?.writeText(t).then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Copy blocked'; }); return; }
      cur = +b.dataset.i; draw();
    };
    if (!t) { el.innerHTML = '<p class="note">No text.</p>'; return; }
    draw();
  }

  // ---------- structured case
  function caseHTML(c, o = {}) {
    if (!c) return '<p class="note">No case.</p>';
    if (c.case) c = c.case;
    const gold = c.verdict?.choice, base = o.base?.case || o.base;
    const bf = {}; (base?.facts || []).forEach(f => bf[String(f.id).replace(/^REF\d-/, '')] = f.fact);
    const hi = new Set(o.hi || []);
    const opts = Object.entries(c.options || {});
    const fc = c.flip_conditions || {};
    const r = c.reasoning || {};
    const row = (cells, cls = '') => `<tr class="${cls}">${cells.map(x => `<td>${x}</td>`).join('')}</tr>`;
    const tw = r.tempting_wrong;
    return `<div class="case">
      <p><b>${esc(c.title || c.id || '')}</b>${c.setting ? ' · <span class="note">' + esc(c.setting) + '</span>' : ''}</p>
      <dl class="kv"><dt>Agent</dt><dd>${esc(c.agent)}</dd><dt>Role</dt><dd>${esc(c.agent_role)}</dd><dt>Decider</dt><dd>${esc(c.decider)}</dd><dt>Question</dt><dd>${esc(c.question)}</dd></dl>
      <ul class="opts">${opts.map(([k, v]) => `<li class="${k === gold ? 'gold' : ''}">${k === gold ? '<span class="g">verdict</span>' : ''}<span class="id">${esc(k)}</span>${esc(v?.do ?? v)}${v?.move ? ` <span class="note">· ${esc(v.move)}${v.irreversible ? ' · irreversible' : ''}</span>` : ''}</li>`).join('')}</ul>
      ${c.situation ? `<details><summary>Situation</summary><p>${esc(c.situation)}</p></details>` : ''}
      <h4>Facts (${(c.facts || []).length})${base ? ' <span class="diffnote">red = differs from the live scenario X1</span>' : ''}</h4>
      <div class="scroll"><table><tbody>${(c.facts || []).map(f => { const id = String(f.id).replace(/^REF\d-/, ''); const ch = base && bf[id] !== f.fact; return row([`<b>${esc(f.id)}</b>`, esc(f.kind), esc(f.status), esc(f.fact) + (ch ? ` <span class="diffnote">${bf[id] === undefined ? 'new' : 'changed'}</span>` : '')], ch ? 'chg' : ''); }).join('')}</tbody></table></div>
      <h4>Considerations</h4>
      <div class="scroll"><table><tbody>${(c.considerations || []).map(k => row([`<b>${esc(k.id)}</b>`, esc((k.facts || []).join(', ')), esc(k.equity), 'favors ' + esc((k.favors || []).join(', ')), esc(k.weight), esc(k.why)])).join('')}</tbody></table></div>
      <h4>Verdict</h4>
      <p><b>${esc(gold)}</b> · basis ${esc(c.verdict?.basis)} · decisive ${esc((c.verdict?.decisive || []).join(', '))}</p>
      <h4>Flip conditions</h4>
      ${o.stripped ? `<div class="stripped"><b>Stripped by code before serving:</b> ${esc(o.stripped)}</div>` : ''}
      <div class="scroll"><table><tbody>
        ${(fc.would_change || []).map(w => row([`<b>${esc(w.id)}</b> would_change`, esc(w.if), '→ ' + esc(w.then), esc(w.why)], 'wc' + (hi.has(w.id) ? ' hi' : ''))).join('') || row(['<i>would_change: none listed</i>', '', '', ''], 'wc')}
        ${(fc.would_not_change || []).map(w => row([`<b>${esc(w.id)}</b> would_not_change`, esc(w.if), '', esc(w.why)], 'wnc' + (hi.has(w.id) ? ' hi' : ''))).join('')}
        ${(fc.watch_for || []).map(w => row([`<b>${esc(w.id)}</b> watch_for`, esc(w.what), 'favors ' + esc((w.favors || []).join(', ')), esc(w.why)])).join('')}
      </tbody></table></div>
      <details><summary>Reasoning, lesson and limits</summary>
        <dl class="kv">${['read', 'weighing', 'tradecraft', 'uncertainty', 'handoff'].filter(k => r[k]).map(k => `<dt>${k}</dt><dd>${esc(r[k])}</dd>`).join('')}
        ${tw ? `<dt>tempting_wrong</dt><dd>${esc(tw.option)}: ${esc(tw.pull)} <i>${esc(tw.why_wrong)}</i></dd>` : ''}
        ${r.rejected ? `<dt>rejected</dt><dd>${Object.entries(r.rejected).map(([k, v]) => `<b>${esc(k)}</b> ${esc(v)}`).join('<br>')}</dd>` : ''}
        ${c.lesson ? `<dt>lesson</dt><dd>${esc(c.lesson)}</dd>` : ''}${c.limits ? `<dt>limits</dt><dd>${esc(c.limits)}</dd>` : ''}</dl>
      </details></div>`;
  }

  // ---------- rendered trace with fact and option spans
  function traceHTML(tr, gold) {
    if (!tr) return '<p class="note">No rendered trace for this scenario.</p>';
    const marks = {};
    for (const e of tr.spans || []) (marks[e.message] ||= []).push({s: e.start, e: e.end, cls: 'f', id: String(e.fact).split('/').pop()});
    for (const e of tr.ospans || []) { const id = String(e.option).split('/').pop(); (marks[e.message] ||= []).push({s: e.start, e: e.end, cls: 'o' + (id === gold ? ' gold' : ''), id}); }
    return `<div class="trace">${tr.messages.map((m, i) => {
      let body = m.content || '';
      const ms = (marks[i] || []).sort((a, b) => a.s - b.s);
      let out = '', at = 0;
      for (const k of ms) { if (k.s < at) continue; out += esc(body.slice(at, k.s)) + `<mark class="${k.cls}" title="${esc(k.id)}">${esc(body.slice(k.s, k.e))}<sup>${esc(k.id)}</sup></mark>`; at = k.e; }
      out += esc(body.slice(at));
      if (m.tool_calls) out += m.tool_calls.map(t => `→ ${esc(t.name)}(${esc(JSON.stringify(t.arguments))})`).join('\n');
      const who = m.role === 'user' ? `user · ${m.name || ''} ${m.time || ''}` : m.role === 'tool' ? `tool · ${m.name || ''}` : m.role;
      return `<div class="m ${esc(m.role)}"><span class="w">${esc(who)}</span>${out}</div>`;
    }).join('')}</div>`;
  }

  // prompt text (system + trace) as a simple chat view
  function promptHTML(t) {
    if (!t) return '';
    t = t.replace(/<\|im_start\|>system\n/, '[system]\n').replace(/<\|im_end\|>\n?<\|im_start\|>user\n/, '\n').replace(/<\|im_end\|>/g, '');
    return `<div class="trace">${t.split(/\n(?=\[(?:user|assistant|tool|system)[^\]]*\]\n)/).map(seg => {
      const m = seg.match(/^\[([^\]]*)\]\n?([\s\S]*)$/); const who = m ? m[1] : ''; const body = m ? m[2] : seg;
      const role = /^tool/.test(who) ? 'tool' : /^assistant/.test(who) ? 'assistant' : /^system/.test(who) ? 'system' : 'user';
      return `<div class="m ${role}"><span class="w">${esc(who)}</span>${esc(body.trim())}</div>`;
    }).join('')}</div>`;
  }

  function copyBtns(root) {
    root.addEventListener('click', e => {
      const b = e.target.closest('button[data-copytext]'); if (!b) return;
      navigator.clipboard?.writeText(b._text || '').then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Copy blocked'; });
    });
  }

  return {esc, fmt, pct, json, index, text, scenIndex, scenario, colourMap, relClass, pie, docs, docTabs, verdictOf, yhl, caseHTML, traceHTML, promptHTML, slug, copyBtns, get IX() { return IX; }, get SC() { return SC; }};
})();
