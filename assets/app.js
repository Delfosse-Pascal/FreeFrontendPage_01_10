(() => {
  const ARTS = window.ARTICLES || [];
  const PER_PAGE = 52; // same as the original pages
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // descriptions mark inline code with backticks (see tools/extract.py)
  const rich = (s) => esc(s).split('`').map((part, i) => (i % 2 ? `<code>${part}</code>` : part)).join('');
  const LEVELS = { 'Débutant': 'beginner', 'Intermédiaire': 'intermediate', 'Avancé': 'advanced' };
  const lvlClass = (l) => 'lvl-' + (LEVELS[l] || 'other');
  const bySlug = new Map(ARTS.map((a) => [a.slug, a]));
  for (const a of ARTS) {
    a._hay = [a.title, a.desc, a.author, ...a.tech, ...a.requires, ...a.highlights].join(' ').toLowerCase();
  }

  // ---------- state lives in the URL hash: #p=2&q=gsap&t=CSS&l=Advanced&a=<slug> ----------
  const readHash = () => new URLSearchParams(location.hash.slice(1));
  function setHash(changes, replace) {
    const h = readHash();
    for (const [k, v] of Object.entries(changes)) (v ? h.set(k, v) : h.delete(k));
    const url = '#' + h.toString();
    if (replace) { history.replaceState(null, '', url); apply(); } else location.hash = url;
  }

  // ---------- filters ----------
  const techCount = {};
  for (const a of ARTS) for (const t of a.tech) techCount[t] = (techCount[t] || 0) + 1;
  const topTechs = Object.entries(techCount).sort((x, y) => y[1] - x[1]).slice(0, 10);
  $('#techs').innerHTML = [['', ARTS.length], ...topTechs]
    .map(([t, n]) => `<button type="button" class="chip" data-tech="${esc(t)}">${t ? esc(t) : 'Tout'}<small>${n}</small></button>`).join('');
  const levels = [...new Set(ARTS.map((a) => a.level).filter(Boolean))];
  const order = Object.keys(LEVELS);
  levels.sort((x, y) => (order.indexOf(x) + 1 || 9) - (order.indexOf(y) + 1 || 9));
  $('#level').insertAdjacentHTML('beforeend', levels.map((l) => `<option>${esc(l)}</option>`).join(''));
  const demoCount = ARTS.filter((a) => a.demo).length;
  $('#summary').textContent = `${ARTS.length} composants HTML, CSS et JavaScript, dont ${demoCount} démos jouables hors ligne, code source et ZIP.`;

  $('#techs').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tech]');
    if (b) setHash({ t: b.dataset.tech, p: '' });
  });
  $('#level').addEventListener('change', (e) => setHash({ l: e.target.value, p: '' }));
  let typing;
  $('#q').addEventListener('input', (e) => {
    clearTimeout(typing);
    typing = setTimeout(() => setHash({ q: e.target.value.trim(), p: '' }, true), 150);
  });

  // ---------- grid ----------
  function card(a) {
    const av = a.avatar
      ? `<img class="avatar" src="${esc(a.avatar)}" alt="" width="24" height="24" loading="lazy">`
      : `<span class="avatar" aria-hidden="true">${esc((a.author || '?')[0])}</span>`;
    const meta = [
      a.level && `<span class="lvl ${lvlClass(a.level)}">${esc(a.level)}</span>`,
      a.requires.length && `<span>${esc(a.requires.slice(0, 3).join(' · '))}</span>`,
      a.weight && `<span>${esc(a.weight)}</span>`,
    ].filter(Boolean).join('');
    return `<article class="card">
  <button type="button" class="thumb" data-open="${esc(a.slug)}" aria-label="Aperçu : ${esc(a.title)}">
    <img src="${esc(a.thumb)}" alt="" loading="lazy" width="640" height="400"><span class="play">Aperçu</span>
    ${a.partial ? `<span class="flag flag-partial" title="${esc(a.partial)}">Partielle</span>` : ''}
    ${a.online ? `<span class="flag flag-net" title="${esc(a.online)}">Internet</span>` : ''}
  </button>
  <div class="card-body">
    <div class="tags">${a.tech.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
    <h3><button type="button" data-open="${esc(a.slug)}">${esc(a.title)}</button></h3>
    <p class="desc">${rich(a.desc)}</p>
    ${meta ? `<div class="meta">${meta}</div>` : ''}
    <div class="card-foot">
      <span class="author">${av}<span>${esc(a.author)}</span></span>
      ${a.demo ? `<button type="button" class="btn primary" data-open="${esc(a.slug)}">Démo</button>` : '<span class="badge-off">Hors ligne indisponible</span>'}
    </div>
  </div>
</article>`;
  }

  function pageLink(n, cur) {
    return n === cur
      ? `<a aria-current="page" href="#${hashWith({ p: n })}">${n}</a>`
      : `<a href="#${hashWith({ p: n })}">${n}</a>`;
  }
  function hashWith(changes) {
    const h = readHash();
    h.delete('a');
    for (const [k, v] of Object.entries(changes)) (v && v !== 1 ? h.set(k, v) : h.delete(k));
    return h.toString();
  }

  let lastList = '';
  function render(h) {
    const q = (h.get('q') || '').toLowerCase();
    const t = h.get('t') || '';
    const l = h.get('l') || '';
    const words = q.split(/\s+/).filter(Boolean);
    const list = ARTS.filter((a) => (!t || a.tech.includes(t)) && (!l || a.level === l) && words.every((w) => a._hay.includes(w)));
    const pages = Math.max(1, Math.ceil(list.length / PER_PAGE));
    const p = Math.min(Math.max(1, parseInt(h.get('p'), 10) || 1), pages);
    const key = [q, t, l, p].join('|');
    if (key === lastList) return;
    const scroll = lastList !== '';
    lastList = key;

    if ($('#q').value.trim().toLowerCase() !== q) $('#q').value = h.get('q') || '';
    for (const b of document.querySelectorAll('[data-tech]')) b.setAttribute('aria-pressed', String(b.dataset.tech === t));
    $('#level').value = l;

    const slice = list.slice((p - 1) * PER_PAGE, p * PER_PAGE);
    $('#grid').innerHTML = slice.length ? slice.map(card).join('') : '<p class="empty">Aucun résultat. Essaie un autre mot-clé.</p>';
    $('#count').textContent = list.length === ARTS.length
      ? `Page ${p} sur ${pages} · ${ARTS.length} articles`
      : `${list.length} résultat${list.length > 1 ? 's' : ''}${pages > 1 ? ` · page ${p} sur ${pages}` : ''}`;

    let nav = '';
    if (pages > 1) {
      if (p > 1) nav += `<a href="#${hashWith({ p: p - 1 })}" aria-label="Page précédente">←</a>`;
      for (let n = 1; n <= pages; n++) {
        if (n === 1 || n === pages || Math.abs(n - p) <= 2) nav += pageLink(n, p);
        else if (Math.abs(n - p) === 3) nav += '<span>…</span>';
      }
      if (p < pages) nav += `<a href="#${hashWith({ p: p + 1 })}" aria-label="Page suivante">→</a>`;
    }
    $('#pager').innerHTML = nav;
    if (scroll) window.scrollTo({ top: 0 });
  }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-open]');
    if (b) setHash({ a: b.dataset.open });
  });

  // ---------- modal ----------
  const modal = $('#modal');
  const frame = $('#m-frame');
  const codeBox = $('#m-code');
  let current = null;
  let tab = 'preview';
  const codeCache = new Map();

  async function getCode(a, kind) {
    const file = { html: 'index.html', css: 'style.css', js: 'script.js' }[kind];
    const key = a.slug + '/' + file;
    if (!codeCache.has(key)) {
      const res = await fetch(`demos/${a.slug}/${file}`);
      let txt = res.ok ? await res.text() : '';
      if (kind === 'html' && txt) {
        // show the markup the author wrote: <body> without the scripts
        const doc = new DOMParser().parseFromString(txt, 'text/html');
        doc.querySelectorAll('script').forEach((s) => s.remove());
        txt = doc.body.innerHTML.replace(/^\s*\n/gm, '').trim();
      }
      codeCache.set(key, txt.trim());
    }
    return codeCache.get(key);
  }

  async function showTab(name) {
    tab = name;
    for (const b of $('#m-tabs').children) b.setAttribute('aria-selected', String(b.dataset.tab === name));
    const a = current;
    if (name === 'preview') {
      codeBox.hidden = true;
      frame.hidden = false;
      const src = `demos/${a.slug}/index.html`;
      if (!frame.src.endsWith(src)) frame.src = src;
      $('#m-copy').setAttribute('aria-disabled', 'true');
      return;
    }
    frame.hidden = true;
    codeBox.hidden = false;
    codeBox.firstChild.textContent = 'Chargement…';
    const txt = await getCode(a, name);
    if (current === a && tab === name) {
      codeBox.firstChild.textContent = txt || '/* vide */';
      codeBox.scrollTop = 0;
      $('#m-copy').setAttribute('aria-disabled', String(!txt));
    }
  }

  function openModal(a) {
    current = a;
    $('#m-title').textContent = a.title;
    $('#m-sub').textContent = `par ${a.author}${a.level ? ' · ' + a.level : ''}`;
    const info = [
      a.partial && 'Démo partielle : ' + a.partial,
      a.online && 'Internet requis : ' + a.online,
      a.highlights.length && 'Points forts : ' + a.highlights.join(', '),
      a.requires.length && 'Requiert : ' + a.requires.join(', '),
      a.browsers.length && 'Navigateurs : ' + a.browsers.join(', '),
    ].filter(Boolean).join('  ·  ');
    $('#m-info').textContent = info;
    $('#m-info').hidden = !info;

    const tabs = a.demo ? [['preview', 'Aperçu'], ['html', 'HTML'], ...(a.files.includes('style.css') ? [['css', 'CSS']] : []), ...(a.files.includes('script.js') ? [['js', 'JS']] : [])] : [];
    $('#m-tabs').innerHTML = tabs.map(([k, label]) => `<button type="button" role="tab" data-tab="${k}">${label}</button>`).join('');
    $('#m-tabs').hidden = !a.demo;
    for (const id of ['#m-open', '#m-zip', '#m-copy']) $(id).hidden = !a.demo;
    $('#m-none').hidden = a.demo;
    if (a.demo) {
      $('#m-open').href = `demos/${a.slug}/index.html`;
      $('#m-zip').href = `zips/${a.slug}.zip`;
      $('#m-zip').setAttribute('download', `${a.slug}.zip`);
      showTab('preview');
    } else {
      frame.hidden = true;
      codeBox.hidden = true;
      $('#m-none').innerHTML = `<img src="${esc(a.thumb)}" alt=""><p>Cette démo n'a pas pu être récupérée pour l'usage hors ligne.</p>`;
    }
    if (!modal.open) modal.showModal();
  }

  function closeModal() {
    current = null;
    frame.removeAttribute('src'); // stop the demo (audio, WebGL, timers)
    if (modal.open) modal.close();
  }

  $('#m-tabs').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tab]');
    if (b && current) showTab(b.dataset.tab);
  });
  $('#m-close').addEventListener('click', () => setHash({ a: '' }));
  modal.addEventListener('click', (e) => { if (e.target === modal) setHash({ a: '' }); });
  modal.addEventListener('cancel', (e) => { e.preventDefault(); setHash({ a: '' }); });
  $('#m-copy').addEventListener('click', async () => {
    const btn = $('#m-copy');
    try {
      await navigator.clipboard.writeText(codeBox.firstChild.textContent);
      btn.textContent = 'Copié ✓';
    } catch (e) {
      btn.textContent = 'Échec';
    }
    setTimeout(() => (btn.textContent = 'Copier'), 1500);
  });

  // ---------- theme ----------
  $('#theme').addEventListener('click', () => {
    const dark = getComputedStyle(document.documentElement).colorScheme === 'dark';
    const next = dark ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (e) {}
  });

  function apply() {
    const h = readHash();
    render(h);
    const a = bySlug.get(h.get('a'));
    if (a) { if (a !== current) openModal(a); } else if (current || modal.open) closeModal();
  }
  window.addEventListener('hashchange', apply);
  apply();
})();
