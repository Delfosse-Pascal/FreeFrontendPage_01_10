"""Download every demo + its remote resources into site/demos and site/vendor.

CodePen demos come from https://cdpn.io/pen/debug/<id> (compiled HTML/CSS/JS),
native ones are assembled from the code embedded in the saved pages.
Re-run to resume: finished demos are skipped, the URL cache is kept.

Run: python -I site/tools/fetch.py [slug ...]
"""
import hashlib, html, json, posixpath, re, sys, time, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

SITE = Path(__file__).resolve().parent.parent
TOOLS = SITE / 'tools'
CACHE_FILE = TOOLS / 'cache.json'
STATE_FILE = TOOLS / 'state.json'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
MAX_BYTES = 60 * 1024 * 1024
MAX_DEPTH = 12

ASSET_EXT = set('''.js .mjs .cjs .css .png .jpg .jpeg .gif .webp .avif .svg .ico .bmp .mp4 .webm .mov .ogg .ogv
.mp3 .wav .m4a .aac .flac .woff .woff2 .ttf .otf .eot .json .glb .gltf .bin .obj .mtl .fbx .hdr .exr .ktx2
.basis .wasm .riv .lottie .usdz .csv .glsl .frag .vert .splinecode .atlas .fnt .data .xml'''.split())
CDN_HOSTS = '''esm.sh cdn.jsdelivr.net unpkg.com cdnjs.cloudflare.com cdn.skypack.dev ga.jspm.io jspm.dev
cdn.tailwindcss.com fonts.googleapis.com fonts.gstatic.com fonts.bunny.net assets.codepen.io cpwebassets.codepen.io
public.codepenassets.com s3-us-west-2.amazonaws.com s.cdpn.io images.unsplash.com plus.unsplash.com picsum.photos
fastly.picsum.photos i.imgur.com raw.githubusercontent.com code.jquery.com use.fontawesome.com kit.fontawesome.com
ka-f.fontawesome.com res.cloudinary.com images.pexels.com cdn.pixabay.com upload.wikimedia.org threejs.org
use.typekit.net p.typekit.net api.fontshare.com cdn.fontshare.com rsms.me unpkg.co esm.run'''.split()
EXT_FOR = {'javascript': '.js', 'ecmascript': '.js', 'text/css': '.css', 'json': '.json', 'image/png': '.png',
           'image/jpeg': '.jpg', 'image/gif': '.gif', 'image/webp': '.webp', 'image/avif': '.avif',
           'image/svg': '.svg', 'font/woff2': '.woff2', 'font/woff': '.woff', 'font/ttf': '.ttf', 'font/otf': '.otf',
           'video/mp4': '.mp4', 'video/webm': '.webm', 'audio/mpeg': '.mp3', 'audio/wav': '.wav', 'wasm': '.wasm'}

# "|" allowed: old Google Fonts URLs use it; "()" allowed: file names like "img (1).jpg" (see trim_url)
ABS_URL = re.compile(r'''https?://[^\s"'`<>\\{}$]+''')

def trim_url(raw):
    """Drop trailing punctuation and a ")" that closes css url(...) rather than belonging to the URL."""
    while True:
        raw = raw.rstrip('.,;:!?')
        if raw.endswith(')') and raw.count(')') > raw.count('('):
            raw = raw[:-1]
        else:
            return raw
CSS_URL = re.compile(r'''(url\(\s*)(["']?)([^"')]+)\2(\s*\))|(@import\s+)(["'])([^"']+)\6''')
JS_SPEC = re.compile(r'''(\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)(["'])([^"'\n]+)\2''')

cache = json.loads(CACHE_FILE.read_text(encoding='utf-8')) if CACHE_FILE.exists() else {}
state = json.loads(STATE_FILE.read_text(encoding='utf-8')) if STATE_FILE.exists() else {}

def save():
    # write-then-rename: an interrupted run never leaves a truncated cache behind
    for f, data in ((CACHE_FILE, cache), (STATE_FILE, state)):
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, indent=0), encoding='utf-8')
        tmp.replace(f)

def is_asset(url):
    p = urlsplit(url)
    if p.hostname == 'cdn.tailwindcss.com':
        return True  # the Play CDN script is served at the bare domain
    if not p.hostname or p.path in ('', '/'):
        return False
    return posixpath.splitext(p.path)[1].lower() in ASSET_EXT or p.hostname in CDN_HOSTS

def http_get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    start, chunks, size = time.time(), [], 0
    with urllib.request.urlopen(req, timeout=30) as r:
        while chunk := r.read(1 << 16):
            chunks.append(chunk)
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError('too big')
            if time.time() - start > 180:  # the socket timeout alone never trips on a trickling server
                raise TimeoutError('too slow')
        return b''.join(chunks), r.headers.get('Content-Type', '').lower(), r.geturl()

def sanitize(seg):
    seg = re.sub(r'[^A-Za-z0-9._@+=,~-]', '_', unquote(seg)) or '_'
    if len(seg) > 80:
        seg = seg[:60] + '_' + hashlib.md5(seg.encode()).hexdigest()[:8] + posixpath.splitext(seg)[1][:10]
    return seg

def local_path(url, ctype):
    """Mirror URL under vendor/<host>/<path> so relative refs between vendor files keep working."""
    p = urlsplit(url)
    segs = [sanitize(s) for s in p.path.split('/') if s not in ('', '.', '..')]
    if p.path.endswith('/') or not segs:
        segs.append('index')
    name, want = segs[-1], next((v for k, v in EXT_FOR.items() if k in ctype), '')
    ext = posixpath.splitext(name)[1].lower()
    if ext not in ASSET_EXT or (want == '.js' and ext not in ('.js', '.mjs', '.cjs')) or (want == '.css' and ext != '.css'):
        name += want or '.bin'
    if p.query:
        b, e = posixpath.splitext(name)
        name = f'{b}__{hashlib.md5(p.query.encode()).hexdigest()[:8]}{e}'
    segs[-1] = name
    return '/'.join(['vendor', sanitize(p.hostname)] + segs)

def rel(from_path, to_path):
    r = quote(posixpath.relpath(to_path, posixpath.dirname(from_path)), safe="/@+=,~-._!$&'()*;:")
    return r if r.startswith('.') else './' + r  # ES modules treat "x/y.js" as a bare package name

def write(path, data):
    f = SITE / path
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        return path
    except OSError:
        # a URL needed a file where another URL needed a folder: store it flat instead
        alt = f'vendor/_flat/{hashlib.md5(path.encode()).hexdigest()[:12]}_{posixpath.basename(path)}'
        (SITE / alt).parent.mkdir(parents=True, exist_ok=True)
        (SITE / alt).write_bytes(data)
        return alt

def localize(url, depth=0):
    """Download url (and what it references), return its site-relative path or None."""
    if url.startswith('//'):
        url = 'https:' + url
    if url in cache:
        return cache[url].get('path')
    if depth > MAX_DEPTH:
        return None
    try:
        data, ctype, final = pen_asset(url) or http_get(url)
        if 'text/html' in ctype:
            raise ValueError('html response')
    except Exception as e:
        cache[url] = {'error': str(e)[:200]}
        print('   x', url, '-', str(e)[:80])
        return None
    if final != url and final in cache and cache[final].get('path'):
        cache[url] = cache[final]
        return cache[url]['path']
    path = local_path(final, ctype)
    entry = cache[url] = {'path': path, 'deps': []}  # registered before recursion: import cycles terminate
    cache[final] = entry
    is_css = path.endswith('.css') or 'text/css' in ctype
    is_js = path.endswith(('.js', '.mjs', '.cjs'))
    if is_css or is_js:
        src = data.decode('utf-8', 'surrogateescape')

        def resolve(ref):
            ref = ref.strip()
            if not ref or ref.startswith(('data:', 'blob:', '#', 'about:')):
                return None
            if not (ref.startswith(('/', './', '../', 'http:', 'https:')) or is_css):
                return None  # bare specifier: left to the page's import map
            target = urljoin(final, ref)
            got = localize(target, depth + 1)
            if got:
                entry['deps'].append(target)
                return rel(entry['path'], got)
            return None

        if is_css:
            def css_sub(m):
                if m.group(1):
                    r = resolve(m.group(3))
                    return f'{m.group(1)}{m.group(2)}{r}{m.group(2)}{m.group(4)}' if r else m.group(0)
                r = resolve(m.group(7))
                return f'{m.group(5)}{m.group(6)}{r}{m.group(6)}' if r else m.group(0)
            src = CSS_URL.sub(css_sub, src)
        else:
            def js_sub(m):
                r = resolve(m.group(3))
                return f'{m.group(1)}{m.group(2)}{r}{m.group(2)}' if r else m.group(0)
            src = JS_SPEC.sub(js_sub, src)
        data = src.encode('utf-8', 'surrogateescape')
    entry['path'] = write(entry['path'], data)
    if len(cache) % 100 == 0:
        save()  # some demos pull 1000+ files: don't lose them all if the run is interrupted
    return entry['path']

# ---------- demo pages ----------

def native_doc(n):
    """Same document FreeFrontend's main.js builds for its own (non-CodePen) previews."""
    links = '\n  '.join(f'<link rel="stylesheet" href="{html.escape(u)}">' for u in n['extCss'])
    scripts = '\n  '.join(f'<script src="{html.escape(u)}"></script>' for u in n['extJs'])
    js = n['js']
    typ = ' type="module"' if re.search(r'(import\s+|export\s+)', js) else ''
    js_tag = f'<script id="rendered-js"{typ}>\n{js}\n</script>' if js.strip() else ''
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Preview</title>
  {links}
  <style>
body {{ margin: 0; padding: 0; min-height: 100vh; }}
{n['css']}
  </style>
  {scripts}
</head>
<body>
{n['html']}
  {js_tag}
</body>
</html>
'''

def import_map(doc):
    m = re.search(r'<script[^>]*type=["\']importmap["\'][^>]*>(.*?)</script>', doc, re.S)
    try:
        return json.loads(m.group(1)).get('imports', {}) if m else {}
    except ValueError:
        return {}

def localize_text(txt, file_path, imports, is_html, used):
    """Replace remote asset URLs in a demo file by local relative paths."""
    def abs_sub(m):
        raw = m.group(0)
        if is_html:  # an entity such as &quot; ends the URL inside an attribute
            raw = re.split(r'&(?:quot|#34|#39|apos|lt|gt);', raw)[0]
        raw = trim_url(raw)
        tail = m.group(0)[len(raw):]
        url = html.unescape(raw) if is_html else raw
        if not is_asset(url) or url.endswith('/'):
            return m.group(0)
        got = localize(url)
        if not got:
            return m.group(0)
        used.append(url)
        return rel(file_path, got) + tail
    txt = ABS_URL.sub(abs_sub, txt)

    if imports:
        def bare_sub(m):
            spec = m.group(3)
            if spec.startswith(('.', '/', 'http:', 'https:', 'data:')):
                return m.group(0)
            if spec in imports:
                url = imports[spec]
            else:
                pre = max((k for k in imports if k.endswith('/') and spec.startswith(k)), key=len, default=None)
                if not pre:
                    return m.group(0)
                url = imports[pre] + spec[len(pre):]
            if not url.startswith('http'):
                return m.group(0)
            got = localize(url)
            if not got:
                return m.group(0)
            used.append(url)
            return f'{m.group(1)}{m.group(2)}{rel(file_path, got)}{m.group(2)}'
        txt = JS_SPEC.sub(bare_sub, txt)
    return txt

def pen_doc(owner, pen):
    """Compiled result of a public pen, kept in tools/raw/ so rebuilds don't hit cdpn.io again."""
    raw = TOOLS / 'raw' / f'{pen}.html'
    if raw.exists():
        return raw.read_text(encoding='utf-8')
    # public "full page" view: the compiled result sits in <iframe id="result" srcdoc="...">
    url = f'https://cdpn.io/{owner}/fullpage/{pen}'
    for attempt in range(3):
        try:
            data, ctype, _ = http_get(url)
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 2:
                print('   rate limited, waiting 30s')
                time.sleep(30)
                continue
            raise
    time.sleep(0.6)  # be polite with cdpn.io
    m = re.search(r'<iframe[^>]*?\ssrcdoc="([^"]*)"', data.decode('utf-8', 'replace'), re.S)
    if not m:
        raise ValueError('no result in fullpage view')
    doc = html.unescape(m.group(1))
    raw.parent.mkdir(exist_ok=True)
    raw.write_text(doc, encoding='utf-8')
    return doc

PEN_ASSET = re.compile(r'https://codepen\.io/((?:team/)?[\w-]+)/pen/(\w+)\.(css|js)$')

def pen_asset(url):
    """Another pen used as an external resource (codepen.io is bot-protected): take its CSS/JS from cdpn.io."""
    m = PEN_ASSET.match(url.split('?')[0])
    if not m:
        return None
    files = split_pen(pen_doc(m.group(1), m.group(2)))
    name = 'style.css' if m.group(3) == 'css' else 'script.js'
    if name not in files:
        raise ValueError(f'pen has no {m.group(3)}')
    return files[name].encode('utf-8'), 'text/css' if m.group(3) == 'css' else 'text/javascript', url

def build_demo(a):
    slug = a['slug']
    base = f'demos/{slug}'
    if a['kind'] == 'native':
        doc = native_doc(a['native'])
    else:
        doc = pen_doc(urlsplit(a['source']).path.split('/pen/')[0].strip('/') or 'x', a['pen'])
    files = split_pen(doc)
    imports = import_map(files['index.html'])
    used = []
    for name in ('style.css', 'script.js', 'index.html'):  # index.html last: it gets written as the "done" marker
        if name in files:
            files[name] = localize_text(files[name], f'{base}/{name}', imports, name == 'index.html', used)
    remote = sorted({u for t in files.values() for u in map(trim_url, ABS_URL.findall(t)) if is_asset(u) and not u.endswith('/')})
    for name in ('style.css', 'script.js', 'index.html'):
        if name in files:
            write(f'{base}/{name}', files[name].encode('utf-8'))
    state[slug] = {'ok': True, 'urls': sorted(set(used)), 'remote': remote}

def split_pen(doc):
    """Clean a compiled pen page and split it into index.html + style.css + script.js."""
    # CodePen's loop guard + favicons live on a host that refuses scripted downloads: no-op stub instead
    doc = re.sub(r'<script[^>]*stopExecutionOnTimeout[^>]*>\s*</script>',
                 '<script>window.CP={shouldStopExecution:()=>false,exitedLoop:()=>{}};</script>', doc)
    doc = re.sub(r'\s*<link rel="(?:apple-touch-icon|icon|mask-icon)"[^>]*cpwebassets[^>]*>', '', doc)
    doc = re.sub(r'\s*<meta name="apple-mobile-web-app-title" content="CodePen">', '', doc)
    # Font Awesome kits only serve their owner's domain: swap in the free set (Pro-only icons stay blank)
    doc = re.sub(r'<script[^>]*src=["\']https://kit\.fontawesome\.com/\w+\.js["\'][^>]*>\s*</script>',
                 '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">', doc)

    # protocol-relative src/href ("//cdnjs...") would stay remote: make them https so they get localized
    doc = re.sub(r'''((?:src|href)=["'])//(?=[\w-]+\.[\w.-]+/)''', r'\1https://', doc)
    # GSAP's CodePen-only "trial" plugins redirect any other domain to gsap.com; GSAP is free since 3.13
    doc = re.sub(r'https://(?:assets\.codepen\.io|s3-us-west-2\.amazonaws\.com/s\.cdpn\.io)/16327/([\w-]+?)3?\.min\.js',
                 lambda m: 'https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/'
                           + ('gsap' if m.group(1).startswith('gsap') else m.group(1)) + '.min.js', doc)
    # some authors paste a whole page linking their own style.css/script.js (404 on CodePen):
    # drop those, or they would load the extracted files below a second time
    doc = re.sub(r'<script[^>]*\ssrc=["\']?(?:\./)?script\.js["\']?[^>]*>\s*</script>', '', doc)
    doc = re.sub(r'<link[^>]*\shref=["\']?(?:\./)?style\.css["\']?[^>]*>', '', doc)
    # local copies are rewritten (paths), so Subresource Integrity hashes would block them
    doc = re.sub(r'(<(?:link|script)\b[^>]*?)\s+integrity=(["\'])[^"\']*\2', r'\1', doc)

    files = {}
    m = re.search(r'<style[^>]*>(.*?)</style>', doc[:doc.lower().find('</head>')], re.S)
    if m:
        files['style.css'] = m.group(1).strip('\n') + '\n'
        doc = doc[:m.start()] + '<link rel="stylesheet" href="style.css">' + doc[m.end():]
    m = re.search(r'(<script\b[^>]*\bid="rendered-js"[^>]*)>', doc)
    if m:
        # the pen's JS is the page's last script; it may hold a literal "</script>" (Vue source maps),
        # so it ends at the last </script> before </body>, not the first one
        body_end = doc.rfind('</body>')
        end = doc.rfind('</script>', m.end(), body_end if body_end > m.end() else len(doc))
        # [ \t]* only: eating a newline would glue the next statement onto a preceding // comment
        js = re.sub(r'[ \t]*if \(window\.CP\.shouldStopExecution\(\d+\)\) (?:\{\s*break;\s*\}|break;)', '', doc[m.end():end])
        files['script.js'] = re.sub(r'[ \t]*window\.CP\.exitedLoop\(\d+\);', '', js).strip('\n') + '\n'
        doc = doc[:m.start()] + m.group(1) + ' src="script.js"></script>' + doc[end + len('</script>'):]
    files['index.html'] = doc
    return files

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    arts = json.loads((TOOLS / 'articles.json').read_text(encoding='utf-8'))
    only = {x for x in sys.argv[1:] if not x.startswith('--')}
    force = bool(only) or '--force' in sys.argv  # rebuild demos that already exist
    todo = [a for a in arts if (not only or a['slug'] in only)]
    t0 = time.time()
    for i, a in enumerate(todo, 1):
        if not force and (SITE / 'demos' / a['slug'] / 'index.html').exists():
            continue
        print(f'[{i}/{len(todo)}] {a["slug"]} ({a["kind"]})', flush=True)
        try:
            build_demo(a)
        except Exception as e:
            state[a['slug']] = {'ok': False, 'error': str(e)[:200]}
            print('   FAILED', e)
        save()
    save()
    ok = sum(1 for a in arts if (SITE / 'demos' / a['slug'] / 'index.html').exists())
    print(f'done: {ok}/{len(arts)} demos, {sum(1 for v in cache.values() if "error" in v)} urls failed, {time.time() - t0:.0f}s')

if __name__ == '__main__':
    main()
