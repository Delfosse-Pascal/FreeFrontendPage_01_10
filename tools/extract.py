"""Parse the 10 saved FreeFrontend pages -> tools/articles.json, copy thumbs/avatars.

Run: python -I site/tools/extract.py
"""
import base64, html, json, re, shutil, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
SRC = SITE.parent

def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def first(pattern, s, default=''):
    m = re.search(pattern, s, re.S)
    return m.group(1) if m else default

def split_list(s):
    return [x.strip() for x in text(s).split('·') if x.strip()]

def copy_asset(page, src, sub):
    """Copy ./PageNN_files/<name> to site/<sub>/<name>, return site-relative path."""
    if not src:
        return ''
    name = src.rsplit('/', 1)[-1]
    f = SRC / f'{page}_files' / name
    if not f.exists():
        return ''
    dst = SITE / sub / name
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst)
    return f'{sub}/{name}'

def b64(chunk, kind, name):
    data = first(rf'id="raw-{kind}-{re.escape(name)}"[^>]*data-original="([^"]*)"', chunk)
    return base64.b64decode(data).decode('utf-8') if data else ''

def parse(page_no):
    page = f'FreeFrontendPage{page_no:02d}'
    s = (SRC / f'{page}.html').read_text(encoding='utf-8')
    starts = [m.start() for m in re.finditer(r'<article class="snippet-card"', s)]
    out = []
    for i, st in enumerate(starts):
        # article + its popover sit between this <article> and the next one
        chunk = s[st:starts[i + 1] if i + 1 < len(starts) else s.find('class="pagination', st)]
        slug = first(r'<article class="snippet-card" id="([^"]+)"', chunk).removesuffix('-l')
        target = first(r'card-media-wrapper" popovertarget="([^"]+)"', chunk)
        rows = dict(re.findall(r'data-label="([^"]+)">.*?<dd[^>]*>(.*?)</dd>', chunk, re.S))
        desc = first(r'<div class="card-description">(.*?)</div>', chunk)
        # keep <code> as `...` so the site can render it without trusting HTML
        desc = re.sub(r'<code>(.*?)</code>', lambda m: '`' + m.group(1).replace('`', "'") + '`', desc, flags=re.S)
        a = {
            'slug': slug,
            'page': page_no,
            'title': text(first(r'class="card-title-link">(.*?)</a>', chunk)),
            'desc': text(desc),
            'tech': [text(x) for x in re.findall(r'<span class="meta-tech">(.*?)</span>', chunk)],
            'weight': text(first(r'<span class="meta-weight">(.*?)</span>', chunk)),
            'level': text(rows.get('Level', '')),
            'requires': split_list(rows.get('Requires', '')),
            'browsers': split_list(rows.get('Browsers', '')),
            'highlights': split_list(rows.get('Highlights', '')),
            'author': text(first(r'class="author-link">(.*?)</a>', chunk)),
            'authorUrl': html.unescape(first(r'<a href="([^"]+)"[^>]*class="author-link"', chunk)),
            'avatar': copy_asset(page, first(r'<img src="([^"]+)"[^>]*class="author-avatar-img"', chunk), 'avatars'),
            'thumb': copy_asset(page, first(r'card-media-wrapper"[^>]*><img src="([^"]+)"', chunk), 'thumbs'),
            'source': html.unescape(first(r'data-stash-source="([^"]*)"', chunk)),
        }
        if 'custom-preview-popover' in chunk:
            a['kind'] = 'native'
            a['native'] = {
                'html': b64(chunk, 'html', target), 'css': b64(chunk, 'css', target), 'js': b64(chunk, 'js', target),
                'extCss': [html.unescape(x) for x in re.findall(r'class="ext-css" value="([^"]*)"', chunk)],
                'extJs': [html.unescape(x) for x in re.findall(r'class="ext-js" value="([^"]*)"', chunk)],
            }
        elif 'cp_embed_iframe' in chunk:
            a['kind'] = 'codepen'
            a['pen'] = first(r'id="cp_embed_(\w+)"', chunk) or target
        else:
            a['kind'] = 'none'
        out.append(a)
    return out

def main():
    arts = [a for n in range(1, 11) for a in parse(n)]
    seen = {}
    for a in arts:
        seen.setdefault(a['slug'], []).append(a['page'])
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    kinds = {}
    for a in arts:
        kinds[a['kind']] = kinds.get(a['kind'], 0) + 1
    assert len(arts) == 520, len(arts)
    assert all(a['title'] and a['slug'] for a in arts)
    (SITE / 'tools' / 'articles.json').write_text(json.dumps(arts, ensure_ascii=False, indent=1), encoding='utf-8')
    print('articles', len(arts), kinds, 'duplicates', dup)
    print('missing thumbs', sum(not a['thumb'] for a in arts), 'missing avatars', sum(not a['avatar'] for a in arts))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
