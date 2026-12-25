"""German and French shop (25 Dec 2026). Called from build.py after the English and Dutch build.

How it works
- Every page is made by the same page functions as the English site, from an untouched copy of the English data with data/<lang>/ on top
  (catalog.json, vehicles.json, blog/*.json).
- The page is then translated per segment: a run of text with its inline tags. In the dictionary data/<lang>/ui.json those tags are <1>..</1>,
  amounts are {e1}, other variable parts {x}. `ui-aanvraag.json` overrides the same keys while the shop takes requests instead of orders.
- Pages that differ per country (terms, privacy, withdrawal, shipping, legal notice) are written in full in data/<lang>/paginas/*.html.
- data/<lang>/paden.json maps the English path of a page to its own address. A page that is not in that list (or a guide without a translation)
  does not exist in that language: it gets no hreflang, no place in the language menu and no links.
- data/markets.json is the switch. "talen_aan": false (the live state): no German or French page, hreflang, menu, sitemap line, feed or llms.txt line; the one
  German page /de/dachluefter-le-mans.html is then made by page_de_lemans() in build.py. "talen_aan": true: the whole shop in four languages.
  "verkoop": "kassa" sells with the buy button in every country of the list that has its numbers filled in, "aanvraag" sells to all countries of the list by request.
  Both count for the four languages together. Test: PD_TALEN=aan (or uit) and PD_VERKOOP=kassa (or aanvraag) in front of python3 build.py.
- data/markets.json also says per delivery country whether customers order with the buy button or by request. See MARKETS below.
"""
import copy, json, os, re, html as H
from pathlib import Path

NAMES = {'en': 'English', 'nl': 'Nederlands', 'de': 'Deutsch', 'fr': 'Français'}
GUIDES = {'de': 'ratgeber', 'fr': 'guides'}
ONLY_NEW = ('legal-notice.html',)     # pages without an English or Dutch version
G = None                              # globals of build.py
SNAP = {}
L = {}                                # loaded language files
ALL_NEW = ('de', 'fr')
MISS = {c: {} for c in ALL_NEW}           # text without a translation: key -> [count, first page]
LOST = {c: {} for c in ALL_NEW}           # links to a page that does not exist in that language
CUR = {'page': '', 'request': False}
ROOT = Path(__file__).parent

def _json(p, default=None):
    p = ROOT / p
    return json.load(open(p, encoding='utf-8')) if p.exists() else (default if default is not None else {})

# ---------------------------------------------------------------- MARKETS: buy button or request, per delivery country
MARKETS = _json('data/markets.json')
AAN = {'aan': True, 'uit': False}.get(os.environ.get('PD_TALEN'), MARKETS.get('talen_aan') is True or os.environ.get('PD_MARKETS') == 'open')
NEW = ALL_NEW if AAN else ()
VERKOOP = os.environ.get('PD_VERKOOP') or MARKETS.get('verkoop') or 'aanvraag'
assert not AAN or (ROOT / 'data/de/ui.json').exists(), 'talen_aan is on but the German and French files are not in this folder: use aanzetten.sh'
assert VERKOOP in ('kassa', 'aanvraag'), 'data/markets.json: verkoop is "kassa" or "aanvraag"'
TEST_OPEN = os.environ.get('PD_MARKETS') == 'open'      # only for a test build: buy button for every country, checkout in every language
def checkout_locales():
    return list(NEW) + ['nl'] if TEST_OPEN else ((G['SHOPIFY'] or {}).get('checkout_locales') or ['nl'])
def _open(country, code):
    m = (MARKETS.get('countries') or {}).get(country)
    if m is None or not AAN: return True, True           # country not listed, or only the English and Dutch shop is live: order online
    if TEST_OPEN: return True, True
    if VERKOOP == 'aanvraag': return False, False
    ok = bool(m.get('pack_id'))
    lang_ok = code not in NEW or code in checkout_locales()   # no buy button before the checkout speaks the language of the shop
    return ok and lang_ok, ok and lang_ok and bool(m.get('ee_id'))
def closed(code): return [c for c in (MARKETS.get('countries') or {}) if not _open(c, code)[0]]
def closed_el(code): return [c for c in (MARKETS.get('countries') or {}) if not _open(c, code)[1]]
def home(code): return L[code]['winkel']['home']
def request_mode(code, p=None):
    """True: the shop (or this product) cannot be bought online by customers in the home country, they send a request."""
    if code not in NEW: return False
    if home(code) in closed(code): return True
    return p is not None and home(code) in closed_el(code) and all(electric(p['id'], v['sku']) for v in p['variants'])
PASSIVE = {'turbo-ii', 'turbo-iii', 'exhaust-ventilator', 'grill-small', 'grill-large', 'floor-ventilator-129', 'floor-ventilator-80', 'floor-ventilator-rvs',
           'snowfilter', 'seal-foam', 'roof-hatch-manual-small', 'roof-hatch-manual-large'}
def electric(pid, sku):
    """Electrical or electronic article? Judged on the English data."""
    if pid in PASSIVE: return False
    v = next(v for v in SNAP['P'][pid]['variants'] if v['sku'] == sku)
    if v.get('motorless'): return False
    vals = ' '.join((v.get('options') or {}).values())
    if SNAP['P'][pid]['category'] == 'interior-valves': return bool(re.search(r'12|24|Electric|LED (?!$)', vals.replace('No LED', '')))
    return True

# ---------------------------------------------------------------- setup and data
def setup(ns):
    global G; G = ns
    if not AAN: return
    SNAP['PRODUCTS'] = copy.deepcopy(ns['PRODUCTS']); SNAP['CATS'] = copy.deepcopy(ns['CATS']); SNAP['VEHICLES'] = copy.deepcopy(ns['VEHICLES']); SNAP['BLOG'] = copy.deepcopy(ns['BLOG'])
    SNAP['P'] = {p['id']: p for p in SNAP['PRODUCTS']}
    SNAP['voltages'] = ns['voltages']
    for c in NEW:
        d = f'data/{c}/'
        x = {'winkel': _json(d + 'winkel.json'), 'paden': _json(d + 'paden.json'), 'meta': _json(d + 'meta.json'), 'js': _json(d + 'js.json'), 'js_req': _json(d + 'js-aanvraag.json'),
             'ui': _json(d + 'ui.json'), 'ui_req': _json(d + 'ui-aanvraag.json'), 'catalog': _json(d + 'catalog.json'), 'vehicles': _json(d + 'vehicles.json'), 'blog': {}}
        for a in SNAP['BLOG']:
            f = ROOT / d / 'blog' / Path(a['_file']).name
            if f.exists():
                b = json.load(open(f, encoding='utf-8')); b['_en'] = a['slug']; x['blog'][a['slug']] = b
                x['paden'][f"blog/{a['slug']}.html"] = f"{GUIDES[c]}/{b['slug']}.html"
        fill = {'{{%s}}' % k: v for k, v in _base(c).items()}      # shipping prices and company data stay in brand.json, also inside a translation
        for k in ('ui', 'ui_req', 'js', 'js_req', 'meta', 'blog'): x[k] = _fill_in(x[k], fill)
        x['blog'] = json.loads(re.sub(r'\{\{som:([^}]+)\}\}', lambda m: money(sum(_raw()[i] for i in m.group(1).split('+')), c), json.dumps(x['blog'], ensure_ascii=False)))
        x['exact'], x['pat'] = _compile(x['ui'])
        x['exact_req'], x['pat_req'] = _compile({**x['ui'], **x['ui_req']})
        x['known'] = set()
        L[c] = x

def _raw():
    """Shipping rates and product prices as numbers, for the sums in the guides ({{som:p_02-2200+zone_eu1}})."""
    b = G['BRAND']['shipping']
    return {'luik': b['oversize_price'], **{'zone_' + z['id']: z['price'] for z in b['zones'] if z['price'] is not None}, **{'p_' + v['sku']: v['price'] for p in SNAP['PRODUCTS'] for v in p['variants'] if v.get('price') is not None}}
def _base(code):
    b = G['BRAND']
    return {'naam': b['legal']['name'], 'mail': b['email'], 'kvk': b['legal']['kvk'], 'btw': b['legal']['vat'], 'luik': money(b['shipping']['oversize_price'], code),
            **{'zone_' + z['id']: money(z['price'], code) for z in b['shipping']['zones'] if z['price'] is not None},
            'luik_plus': money(b['shipping']['oversize_price'] + next(z['price'] for z in b['shipping']['zones'] if z['id'] == 'eu1'), code),
            **{'p_' + v['sku']: money(v['price'], code) for p in SNAP['PRODUCTS'] for v in p['variants'] if v.get('price') is not None}}
def _fill_in(x, fill):
    if isinstance(x, str):
        for k, v in fill.items(): x = x.replace(k, v)
        return x
    if isinstance(x, dict): return {k: _fill_in(v, fill) for k, v in x.items()}
    return [_fill_in(v, fill) for v in x] if isinstance(x, list) else x
def exists(code, canon): return canon in L[code]['paden']
def _compile(d):
    ex = {k: v for k, v in d.items() if not re.search(r'\{[a-df-z]\w*\}', k)}
    pt = [(re.compile('^' + re.sub(r'\\\{([a-df-z]\w*)\\\}', r'(?P<\1>.+?)', re.escape(k)) + '$', re.S), v) for k, v in sorted(d.items(), key=lambda kv: -len(re.sub(r'\{\w+\}', '', kv[0]))) if re.search(r'\{[a-df-z]\w*\}', k)]
    return ex, pt

def _strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for k, v in x.items(): yield k; yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x: yield from _strings(v)
def _norm(s): return re.sub(r'[^\S\u202f]+', ' ', H.unescape(s)).strip()      # \u202f = French thousands separator, stays

def apply(code):
    """Point the build at one new language: fresh copy of the English data, own texts on top."""
    x = L[code]; w = x['winkel']; skip = set(w['niet_in_winkel'])
    G['LANG'] = code; G['PREFIX'] = code + '/'
    prods = [copy.deepcopy(p) for p in SNAP['PRODUCTS'] if p['category'] not in skip]; ids = {p['id'] for p in prods}
    cats = [copy.deepcopy(c) for c in SNAP['CATS'] if c['id'] not in skip]; vehs = copy.deepcopy(SNAP['VEHICLES'])
    ov = {p['id']: p for p in x['catalog'].get('products', [])}; oc = {c['id']: c for c in x['catalog'].get('categories', [])}; opt = w['opties']
    for c in cats: c.update(oc.get(c['id'], {}))
    for p in prods:
        o = ov.get(p['id'], {}); p.update({k: v for k, v in o.items() if k not in ('id', 'varianten')})
        for k in ('addons', 'accessories', 'fits'):
            if k in p: p[k] = [i for i in p[k] if i in ids]
        for v in p['variants']:
            if v.get('options'): v['options'] = {opt.get(k, k): opt.get(val, val) for k, val in v['options'].items()}
            v['label'] = ' · '.join(opt.get(s, s) for s in v['label'].split(' · '))
            v.update((o.get('varianten') or {}).get(v['sku'], {}))
        if p.get('image_by_option'): p['image_by_option'] = {'|'.join(opt.get(s, s) for s in k.split('|')): v for k, v in p['image_by_option'].items()}
    ovv = {v['id']: v for v in x['vehicles'].get('vehicles', [])}
    for v in vehs:
        v.update({k: y for k, y in ovv.get(v['id'], {}).items() if k != 'id'}); v['products'] = [i for i in v['products'] if i in ids]
    blog = []
    for a in SNAP['BLOG']:
        b = x['blog'].get(a['slug'])
        if not b: continue
        b = copy.deepcopy(b); b['date'] = b.get('date') or a['date']; b['_file'] = a['_file']; b.setdefault('vehicle', a.get('vehicle'))
        x['known'].update(_norm(s) for s in _strings({k: v for k, v in b.items() if k != 'sections'}))
        for s in b.get('sections', []):
            x['known'].add(_norm(s['h2'])); s['html'] = '<!--vast-->' + s['html'].replace('{{shipping_table}}', '<!--/vast-->{{shipping_table}}<!--vast-->') + '<!--/vast-->'
        if b.get('answer'):
            x['known'].add(_norm(re.sub(r'<[^>]+>', '', b['answer']))); b['answer'] = '<!--vast-->' + b['answer'] + '<!--/vast-->'
        b['slug'] = a['slug']            # canonical (English) slug while the page is made; the address follows from paden
        blog.append(b)
    blog.sort(key=lambda a: a['date'], reverse=True)
    x['known'].update(_norm(s) for s in _strings([prods, cats, vehs, list(opt.values())]))
    x['known'].update([_amounts(k)[0] for k in x['known']])
    G.update(PRODUCTS=prods, CATS=cats, VEHICLES=vehs, BLOG=blog, P={p['id']: p for p in prods}, CAT={c['id']: c for c in cats}, VEH={v['id']: v for v in vehs}, SKU={v['sku']: (p, v) for p in prods for v in p['variants']})
    G['voltages'] = lambda p: SNAP['voltages'](SNAP['P'][p['id']])     # the shop filter works on fixed values
    G['FEED_OPT'][code] = w['feed_opties']

# ---------------------------------------------------------------- language of one page: numbers and dates
def money(n, code):
    s = f'{n:,.2f}'
    if s.endswith('.00'): s = s[:-3]
    return s.replace(',', '\x00').replace('.', ',').replace('\x00', '.' if code == 'de' else '\u202f') + '\u00a0€'
def date(d, code):
    m = L[code]['winkel']['maanden'][d.month - 1]
    return f'{d.day}. {m} {d.year}' if code == 'de' else f'{"1er" if d.day == 1 else d.day} {m} {d.year}'

# ---------------------------------------------------------------- translate one page
INLINE = {'a', 'b', 'strong', 'em', 'i', 'small', 'span', 'br', 'sup', 'sub', 'u', 's', 'code'}
_TOK = re.compile(r'(<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>|<!--vast-->[\s\S]*?<!--/vast-->|<svg\b[\s\S]*?</svg>|<!--[\s\S]*?-->|<[^>]+>|__[A-Z][A-Z_]*__)')
_EUR = re.compile(r'€\s?(\d+(?:,\d{3})*(?:\.\d+)?)|(\d{1,3}(?:[.\u202f]\d{3})*(?:,\d{2})?)[ \u00a0]€')
_SKU = re.compile(r'\b\d{2}-(?:\d{4}|L\d\d|[A-Z]+)(?:-[A-Z]+)*\b|\bV-2322\b|\bPD-SW-ROCKER\b|\{e\d+\}')
BRANDS = {'Pegasus Depot', 'Speedcontrol', 'Le Mans', 'Le Mans LL', 'Turbo II', 'Turbo III', 'Winglet', 'Flower Power', 'martin@pegasusdepot.com', 'pegasusdepot.com', 'PEGASUS', 'DEPOT', 'Kazemat 7', 'iDEAL', 'Bancontact', 'PayPal', 'Klarna'}
_MAAT = re.compile(r'(?:Ø )?[\d.,/ x]+\s?(?:mm|cm|m|V|W|A|kg|g|K|lm|mA|dB\(A\)|%|m³/h)')
_LET = re.compile(r'[A-Za-zÀ-ÿ]{2}')
_ATTR = re.compile(r'\b(alt|aria-label|placeholder|title|label)="([^"]*)"')

def _look(key):
    x = L[G['LANG']]; r = CUR['request']
    if key in CUR.get('own', {}) and not (r and key in x['ui_req']): return CUR['own'][key]
    ex, pt = (x['exact_req'], x['pat_req']) if r else (x['exact'], x['pat'])
    if key in ex: return ex[key]
    for rx, tpl in pt:
        m = rx.match(key)
        if m: return re.sub(r'\{([a-df-z]\w*)\}', lambda g: _sub(m.group(g.group(1))), tpl)
    return None
def _sub(v):
    r = _look(v) if _LET.search(v) else None
    return v if r is None else r
def _known(key):
    """Own text of this language: straight from data/<lang>/, or a row of such texts with article numbers and prices ('Weiß · 35-2400')."""
    k = L[G['LANG']]['known']
    if key in k: return True
    return all(p in k or p in BRANDS or _MAAT.fullmatch(p) or re.sub(r' \d+$', '', p) in k or not _LET.search(_SKU.sub('', p)) for p in key.split(' · '))
def _miss(key):
    code = G['LANG']
    if _known(key): return
    e = MISS[code].setdefault(key, [0, CUR['page']]); e[0] += 1

def _amounts(s, base=0):
    vals = []
    def f(m):
        vals.append(float(m.group(1).replace(',', '')) if m.group(1) else float(m.group(2).replace('.', '').replace('\u202f', '').replace(',', '.')))
        return '{e%d}' % (base + len(vals))
    return _EUR.sub(f, s), vals
def _fill(s, vals): return re.sub(r'\{e(\d+)\}', lambda m: money(vals[int(m.group(1)) - 1], G['LANG']) if int(m.group(1)) <= len(vals) else m.group(0), s)

def tr(s, quiet=False):
    """One plain string (attribute, title, structured data)."""
    t = _norm(s)
    if not _LET.search(t): return _fill(*_amounts(s))
    key, vals = _amounts(t); r = _look(key)
    if r is None:
        if not quiet: _miss(key)
        return _fill(*_amounts(s))
    lead = s[:len(s) - len(s.lstrip())]; trail = s[len(s.rstrip()):]
    return lead + _fill(r, vals) + trail
_tx = lambda s: H.escape(s, quote=False)

def _attrs(tag):
    if tag.startswith(('<!', '<link')): return tag
    if tag.startswith('<meta'):
        if not re.search(r'name="description"|og:title|og:description|twitter:(?:title|description)|og:image:alt', tag): return tag
        return re.sub(r'\bcontent="([^"]*)"', lambda m: f'content="{H.escape(tr(H.unescape(m.group(1))), quote=True)}"', tag)
    return _ATTR.sub(lambda m: f'{m.group(1)}="{H.escape(tr(H.unescape(m.group(2))), quote=True)}"' if m.group(2).strip() else m.group(0), tag)

def _svg(s):
    if '<text' not in s and 'aria-label=' not in s: return s
    s = re.sub(r'(<text\b[^>]*>)([^<]*)(</text>)', lambda m: m.group(1) + _tx(tr(H.unescape(m.group(2)))) + m.group(3), s)
    return re.sub(r'^<svg\b[^>]*>', lambda m: _attrs(m.group(0)), s)

def translate(html):
    tk = [t for t in _TOK.split(html) if t]
    kind = []; stack = []; pair = {}
    for i, t in enumerate(tk):
        if t.startswith('__') and t.endswith('__'): kind.append('x'); continue      # placeholder of the language menu
        if not t.startswith('<'): kind.append('t'); continue
        m = re.match(r'<(/?)([a-zA-Z0-9]+)', t)
        name = m.group(2).lower() if m else ''
        if not m or t.startswith(('<!--', '<script', '<style', '<svg')) or name not in INLINE: kind.append('x'); continue
        if name == 'br': kind.append('v'); continue
        if m.group(1):
            j = next((k for k in range(len(stack) - 1, -1, -1) if stack[k][1] == name), None)
            if j is None: kind.append('x'); continue
            o = stack[j][0]; del stack[j:]; pair[i] = o; pair[o] = i; kind.append(kind[o] if kind[o] == 'x' else 'c')
        else:
            stack.append((i, name)); kind.append('x' if 'data-hol' in t else 'o')
    out = list(tk)
    for i, t in enumerate(tk):
        if t.startswith('<!--vast-->'): out[i] = t[11:-12]
        elif t.startswith('<svg'): out[i] = _svg(t)
        elif t.startswith('<') and not t.startswith(('<script', '<style', '<!--')): out[i] = _attrs(t)
    def seg(a, b):
        """Translate tokens a..b-1: a run without block tags."""
        while a < b and (kind[a] == 'v' or (kind[a] == 't' and not tk[a].strip())): a += 1
        while b > a and (kind[b - 1] == 'v' or (kind[b - 1] == 't' and not tk[b - 1].strip())): b -= 1
        if a >= b: return
        # a tag whose partner lies outside this run is a border, not part of the sentence
        for i in range(a, b):
            if kind[i] in 'oc' and not (a <= pair.get(i, -1) < b): seg(a, i); seg(i + 1, b); return
        if kind[a] == 'o' and pair[a] == b - 1: seg(a + 1, b - 1); return
        # letters outside the inline tags? then it is one sentence, otherwise every tag is a text of its own
        i = a; top = ''; parts = []
        while i < b:
            if kind[i] == 'o': parts.append((i, pair[i] + 1)); i = pair[i] + 1; continue
            if kind[i] == 't': top += H.unescape(tk[i])
            i += 1
        if parts and not _LET.search(top):
            for p in parts: seg(*p)
            return
        no = {}; key = ''
        for i in range(a, b):
            if kind[i] == 't': key += re.sub(r'[^\S\u202f]+', ' ', H.unescape(tk[i]))
            elif kind[i] == 'o': no[i] = len(no) + 1; key += f'<{no[i]}>'
            elif kind[i] == 'c': key += f'</{no[pair[i]]}>'
            else: no[i] = len(no) + 1; key += f'<{no[i]}/>'
        if not _LET.search(re.sub(r'<[^>]+>', '', key)):
            for i in range(a, b):
                if kind[i] == 't': out[i] = _tx(re.sub(r'\b(12|24)V\b', '\\1\u00a0V', _fill(*_amounts(H.unescape(tk[i])))))     # "12V / 24V" in a table
            return
        lead = re.match(r'\s*', H.unescape(tk[a]))[0] if kind[a] == 't' else ''; trail = re.search(r'\s*$', H.unescape(tk[b - 1]))[0] if kind[b - 1] == 't' else ''
        k, vals = _amounts(key.strip()); r = _look(k)
        if r is None:
            if no and not _known(k):           # no sentence in the dictionary: try the pieces
                for i in range(a, b):
                    if kind[i] == 't': out[i] = _tx(tr(H.unescape(tk[i]), True))
                if any(kind[i] == 't' and _LET.search(tk[i]) and _look(_amounts(_norm(tk[i]))[0]) is None and not _known(_amounts(_norm(tk[i]))[0]) for i in range(a, b)): _miss(k)
                return
            _miss(k)
            for i in range(a, b):
                if kind[i] == 't': out[i] = _tx(_fill(*_amounts(H.unescape(tk[i]))))
            return
        inv = {n: i for i, n in no.items()}; res = ''
        for p in re.split(r'(</?\d+/?>)', _fill(r, vals)):
            m = re.fullmatch(r'<(/?)(\d+)(/?)>', p)
            if not m: res += _tx(p); continue
            i = inv[int(m.group(2))]; res += _attrs(tk[pair[i]] if m.group(1) else tk[i])
        out[a] = _tx(lead) + res + _tx(trail)
        for i in range(a + 1, b): out[i] = ''
    a = 0
    for i in range(len(tk) + 1):
        if i == len(tk) or kind[i] == 'x': seg(a, i); a = i + 1
    return ''.join(out)

# ---------------------------------------------------------------- addresses
def path_of(code, canon):
    """Address of a page relative to the site root ('de/kontakt.html'), or None when it does not exist in this language."""
    p = L[code]['paden'].get(canon)
    return None if p is None else code + '/' + ('' if p == 'index.html' else p)
def alternates(canon):
    out = {}; S = G['SITE_URL']
    if canon not in ONLY_NEW:
        out['en'] = f"{S}/{'' if canon == 'index.html' else canon}"
        nl = canon
        if canon.startswith('blog/'): nl = f"blog/{G['SLUG_NL'].get(canon[5:-5], canon[5:-5])}.html"
        out['nl'] = f"{S}/nl/{'' if nl == 'index.html' else G['PAGE_NL'].get(nl, nl)}"
    for c in NEW:
        p = path_of(c, canon)
        if p is not None: out[c] = f'{S}/{p}'
    return out
def canon_of(path, code):
    """English path of a page that is being written in English or Dutch."""
    p = path[len('nl/'):] if code == 'nl' else path
    if code == 'nl':
        p = G['PAGE_EN'].get(p, p)
        if p.startswith('blog/'): p = f"blog/{G['SLUG_EN'].get(p[5:-5], p[5:-5])}.html"
    return p

ARIA = {'en': 'Language', 'nl': 'Taal', 'de': 'Sprache', 'fr': 'Langue'}
HINT = {'en': 'View this page in English', 'nl': 'Bekijk deze pagina in het Nederlands', 'de': 'Diese Seite auf Deutsch ansehen', 'fr': 'Voir cette page en français'}
def links(html, canon, here):
    """hreflang tags and the language choice, on every page of every language. Only languages in which this page exists."""
    if not AAN:
        alt = alternates('index.html' if canon == '404.html' else canon)
        if canon == 'products/le-mans.html': alt['de'] = G['SITE_URL'] + '/de/dachluefter-le-mans.html'
        return links_two(html, here, alt, canon != '404.html')
    alt = alternates('index.html' if canon == '404.html' else canon); track = lambda c, wh: f'data-lang="{c}" data-umami-event="taal-keuze" data-umami-event-naar="{c}" data-umami-event-plek="{wh}"'
    a = lambda c, wh, txt, cls='': f'<a{cls} href="{alt[c]}" hreflang="{c}" lang="{c}" {track(c, wh)}>{txt}</a>'
    other = [c for c in NAMES if c in alt and c != here]
    hl = '' if canon == '404.html' else ''.join(f'<link rel="alternate" hreflang="{c}" href="{u}">' for c, u in alt.items()) + (f'<link rel="alternate" hreflang="x-default" href="{alt["en"]}">' if 'en' in alt else '')
    menu = (f'<details class="langs"><summary aria-label="{ARIA[here]}: {NAMES[here]}"><span>{here.upper()}</span>{G["ICON"]["chev"]}</summary><div class="langs-list"><span class="on" lang="{here}" aria-current="true">{NAMES[here]}</span>'
            + ''.join(a(c, 'kop', NAMES[c]) for c in other) + '</div></details>')
    hint = '<span class="lang-hint">' + ''.join(a(c, 'balk', NAMES[c]) for c in other) + '</span>'
    rows = '<div class="lang-row">' + ''.join(a(c, 'menu', NAMES[c]) for c in other) + '</div>'
    alts = H.escape(json.dumps(alt), quote=True) if canon != '404.html' else '{}'
    return html.replace('__HREFLANG__', hl).replace('__LANG_MENU__', menu).replace('__LANG_HINT__', hint).replace('__LANG_ROWS__', rows).replace('__ALTS__', alts)

def links_two(html, here, alt, tags=True):
    """The same for a site in two languages: the state while talen_aan is false."""
    o = 'nl' if here == 'en' else 'en'; u = alt[o]
    order = [c for c in (('de', 'en', 'nl') if '<html lang="de"' in html else ('en', 'nl', 'de')) if c in alt]
    hl = ''.join(f'<link rel="alternate" hreflang="{c}" href="{alt[c]}">' for c in order) + f'<link rel="alternate" hreflang="x-default" href="{alt["en"]}">' if tags else ''
    hint = f'<a class="lang-hint" href="{u}" hreflang="{o}" lang="{o}">' + ('Nederlands? Bekijk deze site in het Nederlands' if here == 'en' else 'English? View this site in English') + '</a>'
    menu = (f'<div class="lang" role="group" aria-label="Language / Taal" title="{"Switch to Dutch" if here == "en" else "Overschakelen naar Engels"}">'
            + (f'<span class="on" lang="en">EN</span><a href="{u}" hreflang="nl" lang="nl" data-lang="nl">NL</a>' if here == 'en' else f'<a href="{u}" hreflang="en" lang="en" data-lang="en">EN</a><span class="on" lang="nl">NL</span>') + '</div>')
    row = f'<a class="row lang-row" href="{u}" hreflang="{o}" lang="{o}">' + ('Nederlands: bekijk de site in het Nederlands' if here == 'en' else 'English: view the site in English') + '</a>'
    return html.replace('__HREFLANG__', hl).replace('__LANG_MENU__', menu).replace('__LANG_HINT__', hint).replace('__LANG_ROWS__', row).replace('data-alts="__ALTS__"', f'data-alt="{u}"')

def _target(code, url, canon):
    """Local address for a link on a page: `url` is relative to the English page `canon`, or starts with '/de/'. None: no such page."""
    m = re.match(r'([^?#]*)([?#].*)?$', url); p, rest = m.group(1), m.group(2) or ''
    if p.startswith('/' + code + '/'): p = p[len(code) + 2:] or 'index.html'
    elif p.startswith('/'): return url
    else: p = os.path.normpath(os.path.join(os.path.dirname(canon), p)).replace(os.sep, '/') if p else canon
    if p == 'nl': return url
    loc = path_of(code, p)
    if loc is None: LOST[code].setdefault(p, CUR['page']); return None
    return '/' + loc + rest
def relink(html, code, canon):
    S = re.escape(G['SITE_URL'])
    html = re.sub(r'((?:src|href|poster)=")(?:\.\./)*assets/', r'\1/assets/', html)
    html = re.sub(r"(url\(')(?:\.\./)*assets/", r"\1/assets/", html)
    html = re.sub(r'data-root="[^"]*" data-pages="[^"]*"', f'data-root="/" data-pages="/{code}/"', html, count=1)
    html = html.replace('/assets/js/catalog.js?', f'/assets/js/catalog-{code}.js?')
    def absu(m):
        p = m.group(1)
        if re.match(r'(nl/|assets/|icon-|favicon|apple-touch|site\.webmanifest|sitemap)', p): return m.group(0)
        q = re.match(r'([^?#]*)(.*)$', p); c = q.group(1)
        if c.startswith(code + '/'): c = c[len(code) + 1:]
        loc = path_of(code, c or 'index.html')
        if loc is None: LOST[code].setdefault(c, CUR['page']); return m.group(0)
        return f"{G['SITE_URL']}/{loc}{q.group(2)}"
    html = re.sub(S + r'/([^"\'<>\\\s]*)', absu, html)
    html = re.sub(r'(<a class="glink" href=")([^"]*)("[\s\S]*?</a>)', lambda m: '' if _target(code, m.group(2), canon) is None else m.group(0), html)
    # running text: a link to a page we do not have in this language becomes plain text
    html = re.sub(r'<a\b[^>]*?\bhref=(["\'])(?!https?:|mailto:|tel:|#|/|data:)([^"\']*)\1[^>]*>([\s\S]*?)</a>', lambda m: m.group(3) if _target(code, m.group(2), canon) is None and '<div' not in m.group(3) else m.group(0), html)
    return re.sub(r'\bhref=(["\'])(?!https?:|mailto:|tel:|#|/assets/|data:)([^"\']*)\1', lambda m: f'href="{_target(code, m.group(2), canon) or m.group(2)}"', html)

def _ld(m):
    def walk(x, k=''):
        if isinstance(x, dict): return {a: walk(b, a) for a, b in x.items()}
        if isinstance(x, list): return [walk(y, k) for y in x]
        if isinstance(x, str) and k in ('name', 'headline', 'description', 'text', 'category', 'abstract') and _LET.search(x) and not x.startswith('http'): return tr(x)
        return x
    return m.group(1) + json.dumps(walk(json.loads(m.group(2).replace('<\\/', '</'))), ensure_ascii=False).replace('</', '<\\/') + m.group(3)

def page(html, code, canon, request=None):
    """Finish one page: translate, own title and description, own addresses."""
    CUR['page'] = canon; CUR['request'] = request_mode(code) if request is None else request
    html = re.sub(r'<!--/?raw-->', '', html)
    me = L[code]['meta'].get(canon); CUR['own'] = {}
    if me:                                 # own title and description, before the translation
        t, d = me['title'], me['desc']
        if CUR['request']: t, d = me.get('title_aanvraag', t), me.get('desc_aanvraag', d)
        L[code]['known'].update((_amounts(_norm(t))[0], _amounts(_norm(d))[0]))
        e = lambda s: H.escape(s, quote=True)
        en_t = H.unescape((re.search(r'<title>(.*?)</title>', html) or [None, ''])[1]); en_d = H.unescape((re.search(r'<meta name="description" content="([^"]*)', html) or [None, ''])[1])
        for a, b in ((en_t, t), (en_t.replace(' · Pegasus Depot', ''), t.replace(' · Pegasus Depot', '')), (en_d, d)):     # the same title and description in the structured data
            if a: CUR['own'][_amounts(_norm(a))[0]] = b
        html = re.sub(r'<title>.*?</title>', lambda m: f'<title>{e(t)}</title>', html, count=1)
        html = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + e(d), html, count=1)
        html = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + e(t), html, count=1)
        html = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + e(d), html, count=1)
    html = translate(html)
    html = re.sub(r'(<script type="application/ld\+json">)([\s\S]*?)(</script>)', _ld, html)
    return relink(html, code, canon)

# ---------------------------------------------------------------- pages written in full per country
def fixed(name, code, **fill):
    """data/<lang>/paginas/<name>.html, with {{x}} filled in and blocks <!--aanvraag--> / <!--open--> for the two modes."""
    h = (ROOT / f'data/{code}/paginas/{name}.html').read_text(encoding='utf-8')
    rm = request_mode(code); mail = bool(MARKETS.get('ontvangstmail_herroeping')); eng = code not in checkout_locales()
    for k, on in (('aanvraag', rm), ('open', not rm), ('mail', mail), ('geenmail', not mail), ('kassaengels', eng)):
        h = re.sub(rf'<!--/?{k}-->', '', h) if on else re.sub(rf'<!--{k}-->[\s\S]*?<!--/{k}-->', '', h)
    h = re.sub(r'\{\{ferien:([\s\S]*?)\}\}(?=\n|<|$)', lambda m: G['hol']('', m.group(1)) if G['HOLIDAY'] else '', h)
    img = f'assets/legal/garantie-{code}.jpg'          # official EU notice on the legal guarantee: shown as soon as the file is there
    base = {**_base(code), **_owner(code), 'nummers': ''.join(f'<p class="lead" style="margin:0 0 16px">{x}</p>' for x in _ids(code)), 'adres': tr(G['BRAND']['legal']['address']), 'garantie_beeld': f'<p><img src="{img}" alt="{L[code]["winkel"].get("garantie_alt", "")}" style="max-width:100%;height:auto;border-radius:12px"></p>' if (ROOT / img).exists() else ''}
    h = re.sub(r'\{\{(\w+)\}\}', lambda m: str({**base, **fill}.get(m.group(1), m.group(0))), h)
    return '<!--vast-->' + h + '<!--/vast-->'
def _owner(code):
    """Owner, legal form, phone and mediator from data/markets.json ("bedrijf"). Empty as long as they are not filled in: nothing is made up here."""
    d = {k: H.escape(str(v).strip()) for k, v in (MARKETS.get('bedrijf') or {}).items() if v}; o = d.get('eigenaar', ''); f = d.get('rechtsvorm', ''); n = G['BRAND']['legal']['name']
    firm = bool(re.search(r'\bB\.?V\.?\b|\bN\.?V\.?\b', f + ' ' + n, re.I))
    own = {'de': ('Vertreten durch: ' if firm else 'Inhaber: '), 'fr': ('Représentant légal\u00a0: ' if firm else 'Exploitant\u00a0: ')}[code]
    return {'eigenaar_regel': (f'<br>{own}{o}' if o else '') + (f'<br>{"Rechtsform: " if code == "de" else "Forme juridique" + chr(160) + ": "}{f}' if f else ''),
            'telefoon_regel': f'<br>{"Telefon: " if code == "de" else "Téléphone" + chr(160) + ": "}{d["telefoon"]}' if d.get('telefoon') else '', 'verantwoordelijk': o or n,
            'mediateur': f' Si nous n’en trouvons pas, vous pouvez saisir gratuitement le médiateur de la consommation\u00a0: {d["mediateur"]}.' if d.get('mediateur') else ''}
FERIEN = {'de': 'In der Ferienpause kann die Antwort länger dauern. Ab Montag, 4. Januar, versenden wir wieder.', 'fr': 'Pendant la pause de fin d’année, la réponse peut prendre plus longtemps. Nous expédions de nouveau dès le lundi 4 janvier.'}
def ferien():
    """Sentence on the thank-you page while the holiday bar is on; site.js hides it at HOLIDAY_END."""
    c = G['LANG']
    return f'<!--vast--><p class="muted" data-hol>{FERIEN[c]}</p><!--/vast-->' if c in NEW and G['HOLIDAY'] else ''
ANTWOORD = {'de': 'Schreiben Sie uns gern auf Deutsch. Unsere Antwort kann auf Englisch kommen.', 'fr': 'Écrivez-nous en français. Notre réponse peut être en anglais.'}
def answer_language(): return f'<!--vast--><p class="muted">{ANTWOORD[G["LANG"]]}</p><!--/vast-->' if G['LANG'] in NEW else ''
def _ids(code):
    m = (MARKETS.get('countries') or {}).get(home(code)) or {}
    names = {'de': ('WEEE-Reg.-Nr.', 'Verpackungsregister LUCID'), 'fr': ('Identifiant unique équipements électriques et électroniques', 'Identifiant unique emballages')}[code]
    return [f'{n}: {H.escape(str(m[k]))}' if code == 'de' else f'{n}\u00a0: {H.escape(str(m[k]))}' for n, k in zip(names, ('ee_id', 'pack_id')) if m.get(k)]
def footer_ids(): return ''.join('<br><!--vast-->' + x + '<!--/vast-->' for x in _ids(G['LANG'])) if G['LANG'] in NEW else ''
def footer_link(r=''): return f'<a href="{r}legal-notice.html">Legal notice</a>' if G['LANG'] in NEW else ''
def market_note(p, r=''):
    """Line under the button of a product that customers in the home country can only request."""
    c = G['LANG']
    if c not in NEW or p.get('quote_only') or not request_mode(c, p): return ''
    return f'<p class="market-note">{fixed("aanvraagregel", c)}</p>'

# words on the page that change with the delivery country (src/site.js): open = order, ask = request
ASK = {
 'en': {'Add to cart': 'Add to my request', 'Your cart': 'Your request', 'Secure checkout': 'Continue my request', 'Checkout': 'Request', 'Review your order.': 'Check your list.', 'Added to your cart': 'Added to your request',
        'Restore previous cart': 'Restore previous list', 'Your cart is empty': 'Your request is empty', 'Your cart is empty.': 'Your request is empty.', 'Cart restored': 'List restored', '; change your country at checkout.': '; change your country in the next step.',
        'PAY': 'Free and without obligation. You only pay when you accept our offer.', 'LAND': 'Orders to {land} go by request for now. Send us your list and we reply by email with an offer.'},
 'nl': {'Add to cart': 'Op mijn aanvraag', 'Your cart': 'Je aanvraag', 'Secure checkout': 'Verder met mijn aanvraag', 'Checkout': 'Aanvraag', 'Review your order.': 'Controleer je lijst.', 'Added to your cart': 'Toegevoegd aan je aanvraag',
        'Restore previous cart': 'Vorige lijst herstellen', 'Your cart is empty': 'Je aanvraag is leeg', 'Your cart is empty.': 'Je aanvraag is leeg.', 'Cart restored': 'Lijst hersteld', '; change your country at checkout.': '; je land wijzig je in de volgende stap.',
        'PAY': 'Gratis en vrijblijvend. Je betaalt pas als je akkoord gaat met ons aanbod.', 'LAND': 'Bestellen naar {land} gaat voorlopig op aanvraag. Stuur ons je lijst, dan mailen we je een aanbod.'},
}
OPEN = {'en': {}, 'nl': {'Add to cart': 'In winkelwagen', 'Your cart': 'Je winkelwagen', 'Secure checkout': 'Veilig afrekenen', 'Checkout': 'Afrekenen', 'Review your order.': 'Controleer je bestelling.'}}
def request_extra(code):
    return {'closed': closed(code), 'closedEl': closed_el(code), 'uiAsk': ASK[code], 'uiOpen': OPEN[code]}
def catalog_extra(code):
    x = L[code]
    lab = ('Add to cart', 'Your cart', 'Secure checkout', 'Checkout', 'Review your order.'); pay = next(k for k in x['ui'] if k.startswith('Visa · Mastercard'))
    words = lambda d: {**{k: d[k] for k in lab}, 'PAY': d[pay]}
    opn = words(x['ui']); req = {**opn, **words({**x['ui'], **x['ui_req']})}
    return {'ui': {**opn, **x['js']}, 'uiAsk': {**req, **x['js_req']}, 'ask': request_mode(code), 'syn': x['winkel'].get('zoekwoorden', {}), 'paths': {k: ('' if v == 'index.html' else v) for k, v in x['paden'].items()}, 'home': home(code), 'near': x['winkel']['landen_dichtbij'], 'closed': closed(code), 'closedEl': closed_el(code), 'checkout': f'/{code}' if code in checkout_locales() else ''}
