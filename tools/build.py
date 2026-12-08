"""Write assets/data.js and one ZIP per demo (demo files + the vendor files they need).

Run after fetch.py: python -I site/tools/build.py
"""
import json, re, sys, zipfile
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
TOOLS = SITE / 'tools'
DEMO_FILES = ('index.html', 'style.css', 'script.js')
KEEP = ('slug', 'page', 'title', 'desc', 'tech', 'weight', 'level', 'requires', 'browsers', 'highlights',
        'author', 'authorUrl', 'avatar', 'thumb', 'source')
LEVEL_FR = {'Beginner': 'Débutant', 'Intermediate': 'Intermédiaire', 'Advanced': 'Avancé'}

def load(name):
    f = TOOLS / name
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}

def translate(d, fr):
    """Apply the French text from tools/i18n/fr-*.json; keep English when the translation altered code."""
    t = fr.get(d['slug'])
    code = lambda s: re.findall(r'`[^`]*`', s)
    ok = (isinstance(t, dict) and isinstance(t.get('desc'), str) and t['desc'].strip()
          and code(t['desc']) == code(d['desc']) and len(t.get('highlights') or []) == len(d['highlights']))
    if ok:
        d['desc'], d['highlights'] = t['desc'], t['highlights']
    d['level'] = LEVEL_FR.get(d['level'], d['level'])
    d['weight'] = re.sub(r'(\d)\.(\d)', r'\1,\2', d['weight']).replace('kB', 'ko')
    return ok

def vendor_closure(urls, cache):
    seen, out, todo = set(), set(), list(urls)
    while todo:
        u = todo.pop()
        if u in seen or not cache.get(u, {}).get('path'):
            continue
        seen.add(u)
        out.add(cache[u]['path'])
        todo += cache[u].get('deps', [])
    return sorted(out)

def build_zip(a, files, cache, state):
    slug = a['slug']
    demo = SITE / 'demos' / slug
    zpath = SITE / 'zips' / f'{slug}.zip'
    if zpath.exists() and zpath.stat().st_mtime >= (demo / 'index.html').stat().st_mtime:
        return
    zpath.parent.mkdir(exist_ok=True)
    readme = (f"{a['title']}\nAuteur : {a['author']} {a['authorUrl']}\nSource : {a['source']}\n\n"
              "Ouvrir index.html via un serveur local (ex. python -m http.server) si la demo utilise des modules ES.\n")
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('README.txt', readme)
        for name in files:
            # demo files point to ../../vendor/, the zip keeps vendor/ next to them
            z.writestr(name, (demo / name).read_text(encoding='utf-8').replace('../../vendor/', './vendor/'))
        for p in vendor_closure(state.get(slug, {}).get('urls', []), cache):
            if (SITE / p).exists():
                z.write(SITE / p, p)

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    arts = json.loads((TOOLS / 'articles.json').read_text(encoding='utf-8'))
    cache, state = load('cache.json'), load('state.json')
    fr = {}
    for f in sorted((TOOLS / 'i18n').glob('fr-*.json')):
        fr.update(json.loads(f.read_text(encoding='utf-8')))
    # visual triage of demos with errors: "cassee" leaves the gallery, "partielle" gets a badge
    triage = {k: v for k, v in load('triage.json').items() if not k.startswith('_')}
    out, missing, remote, untranslated, excluded = [], [], {}, [], {}
    for a in arts:
        status, reason = triage.get(a['slug'], ('', ''))
        if status == 'cassee':
            excluded[a['slug']] = reason
            (SITE / 'zips' / f"{a['slug']}.zip").unlink(missing_ok=True)
            continue
        d = {k: a[k] for k in KEEP}
        if status == 'partielle':
            d['partial'] = reason
        elif status == 'internet':
            d['online'] = reason
        if not translate(d, fr):
            untranslated.append(a['slug'])
        files = [n for n in DEMO_FILES if (SITE / 'demos' / a['slug'] / n).exists()]
        d['demo'] = 'index.html' in files
        d['files'] = files
        if d['demo']:
            build_zip(a, files, cache, state)
            if state.get(a['slug'], {}).get('remote'):
                remote[a['slug']] = state[a['slug']]['remote']
        else:
            missing.append({'slug': a['slug'], 'source': a['source'], 'error': state.get(a['slug'], {}).get('error', '')})
        out.append(d)
    js = 'window.ARTICLES = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
    (SITE / 'assets' / 'data.js').write_text(js, encoding='utf-8')
    report = {'demos_ok': len(arts) - len(missing), 'demos_missing': missing, 'untranslated': untranslated,
              'excluded_broken': excluded, 'partial': {d['slug']: d['partial'] for d in out if d.get('partial')},
              'needs_internet': {d['slug']: d['online'] for d in out if d.get('online')},
              'demos_with_remote_urls': remote,
              'failed_urls': {u: v['error'] for u, v in cache.items() if 'error' in v}}
    (TOOLS / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"data.js: {len(out)} articles ({len(excluded)} broken excluded, {len(report['partial'])} partial, "
          f"{len(report['needs_internet'])} need internet), "
          f"{len(out) - len(untranslated)} in French, "
          f"demos ok {report['demos_ok']}, missing {len(missing)}, "
          f"with remote urls {len(remote)}, failed urls {len(report['failed_urls'])}")

if __name__ == '__main__':
    main()
