#!/usr/bin/env python3
"""Pegasus Depot static site generator.
Reads data/*.json, writes HTML pages, optimised images, catalog.js and Shopify import CSVs.
Run:  python3 build.py
"""
import json, os, re, csv, shutil, base64, html as H
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent
DATA = json.load(open(ROOT / 'data/catalog.json'))
BUNDLES = json.load(open(ROOT / 'data/bundles.json'))['bundles']
VEHICLES = json.load(open(ROOT / 'data/vehicles.json'))['vehicles']
BRAND = DATA['brand']
CATS = DATA['categories']
PRODUCTS = DATA['products']
P = {p['id']: p for p in PRODUCTS}
CAT = {c['id']: c for c in CATS}
VEH = {v['id']: v for v in VEHICLES}
SKU = {}
for p in PRODUCTS:
    for v in p['variants']:
        SKU[v['sku']] = (p, v)
B = {b['id']: b for b in BUNDLES}
KIT_REDIRECTS = {b['id']: f"products/{b['items'][0]['product']}.html" for b in BUNDLES}
BUNDLES = []; B = {}
# vehicle pages and product/kit applicability are kept in sync in both directions
for _v in VEHICLES:
    for _i in _v.get('products', []):
        if _i in P and _v['id'] not in P[_i].setdefault('applications', []): P[_i]['applications'].append(_v['id'])
    for _i in _v.get('bundles', []):
        if _i in B and _v['id'] not in B[_i].setdefault('for', []): B[_i]['for'].append(_v['id'])
import glob as _glob, datetime as _dt2
BLOG = []
for _f in sorted(_glob.glob(str(ROOT / 'data/blog/*.json'))):
    try:
        _a = json.load(open(_f)); _a['slug'] = re.sub(r'[^a-z0-9-]+', '-', _a['slug'].lower()).strip('-'); _a['_file'] = _f; BLOG.append(_a)
    except Exception as _e:
        print('BLOG SKIP', _f, _e)
for _i, _a in enumerate(BLOG):
    _a.setdefault('date', (_dt2.date(2026, 6, 4) + _dt2.timedelta(days=9 * _i)).isoformat())
BLOG.sort(key=lambda a: a['date'], reverse=True)
SHOPIFY = json.load(open(ROOT / 'data/shopify-map.json')) if (ROOT / 'data/shopify-map.json').exists() else None

# ---------------------------------------------------------------- i18n
# The site is built twice: English at the root, Dutch under nl/. The Dutch build translates the data
# (data/nl/*.json overlays), the UI strings (data/i18n/nl.json, matched per text node / attribute) and the
# option names and values (OPT_NL). Everything else (ids, SKUs, images, prices) is shared.
LANG = 'en'
PREFIX = ''            # 'nl/' for the Dutch build: output folder and URL prefix
SLUG_NL = {}           # english blog slug -> dutch blog slug
SLUG_EN = {}
# vooraf vullen, zodat ook de Engelse build (vóór apply_nl) de juiste NL-blogslug kent voor hreflang en taalknop
for _a in BLOG:
    _fp = ROOT / 'data/nl/blog' / Path(_a['_file']).name
    try:
        _s = re.sub(r'[^a-z0-9-]+', '-', json.load(open(_fp))['slug'].lower()).strip('-')
        SLUG_NL[_a['slug']] = _s; SLUG_EN[_s] = _a['slug']
    except Exception:
        pass
OPT_NL = {'Colour': 'Kleur', 'Voltage': 'Spanning', 'Diameter': 'Diameter', 'Light': 'Verlichting', 'Operation': 'Bediening', 'Speed control': 'Toerenregeling',
          'White': 'Wit', 'Black': 'Zwart', 'Grey': 'Grijs', 'Light grey': 'Lichtgrijs', 'Dark grey': 'Donkergrijs', 'Motorless': 'Motorloos', 'Manual': 'Handbediend',
          'Electric 12/24V': 'Elektrisch 12/24V', 'Integrated': 'Ingebouwd', 'No': 'Nee', 'Without': 'Zonder', 'No LED': 'Zonder LED', 'LED 12V': 'LED 12V', 'LED 24V': 'LED 24V', '12/24V light': '12/24V verlichting',
          'Large': 'Groot', 'Small': 'Klein', 'Configured on request': 'Samengesteld op aanvraag', 'Control Unit 24V': 'Bedieningsunit 24V', 'with speed control unit': 'met toerenregelaar', 'LED reading light, white': 'LED-leeslamp, wit', 'LED rock light, single': 'LED rock light, per stuk', 'Electric 970 x 530': 'Elektrisch 970 x 530', 'Electric 530 x 530': 'Elektrisch 530 x 530', 'Manual 970 x 530': 'Handbediend 970 x 530', 'Manual 530 x 530': 'Handbediend 530 x 530', 'with light 12/24V': 'met verlichting 12/24V', 'Super Seal foam strip': 'Super Seal schuimstrip', 'Fan Switch': 'Ventilatorschakelaar', 'On/off rocker switch': 'Aan/uit wipschakelaar', 'Round': 'Rond', 'Square': 'Vierkant'}
UI_NL = json.load(open(ROOT / 'data/i18n/nl.json')) if (ROOT / 'data/i18n/nl.json').exists() else {}
_ui_exact = {k: v for k, v in UI_NL.items() if '{' not in k}
_ui_pat = [(re.compile('^' + re.sub(r'\\\{(\w+)\\\}', r'(?P<\1>.+?)', re.escape(k)) + '$', re.S), v) for k, v in sorted(UI_NL.items(), key=lambda kv: -len(re.sub(r'\{\w+\}', '', kv[0]))) if '{' in k]
UNTRANSLATED = {}
def tr(s):
    """Translate one UI string (already unescaped). Returns the input when no translation exists."""
    if LANG in talen.NEW: return talen.tr(s)
    if LANG != 'nl': return s
    t = s.strip()
    if not t or not re.search(r'[A-Za-z]{2}', t): return s
    lead = s[:len(s) - len(s.lstrip())]; trail = s[len(s.rstrip()):]
    if t in _ui_exact: return lead + _ui_exact[t] + trail
    for rx, tpl in _ui_pat:
        m = rx.match(t)
        if m:
            try: return lead + tpl.format(**m.groupdict()) + trail
            except Exception: pass
    UNTRANSLATED[t] = UNTRANSLATED.get(t, 0) + 1
    return s
_ATTRS = ('alt', 'aria-label', 'placeholder', 'title', 'content')
def translate_html(html):
    """Dutch build: translate every text node and the human-readable attributes; scripts and styles are left alone."""
    if LANG != 'nl': return html
    if '<!--raw-->' in html:  # hub.py: text already written per language
        return ''.join(x if i % 2 else translate_html(x) for i, x in enumerate(re.split(r'<!--/?raw-->', html)))
    out = []
    for part in re.split(r'(<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>|<[^>]+>)', html):
        if not part: continue
        if part.startswith('<'):
            if part.startswith(('<script', '<style', '<!')) or part.startswith('<meta property="og:url') or part.startswith('<link'):
                out.append(part); continue
            def fa(m):
                if m.group(1) == 'content' and 'name="description"' not in part and 'og:title' not in part and 'og:description' not in part and 'twitter:' not in part: return m.group(0)
                return f'{m.group(1)}="{esc(tr(H.unescape(m.group(2))))}"'
            out.append(re.sub(r'\b(' + '|'.join(_ATTRS) + r')="([^"]*)"', fa, part))
        else:
            out.append(esc(tr(H.unescape(part))).replace('&#x27;', "'").replace('&quot;', '"') if part.strip() else part)
    return ''.join(out)

def apply_nl():
    """Switch the module data to Dutch in place (called after the English build)."""
    global LANG, PREFIX, BLOG
    LANG = 'nl'; PREFIX = 'nl/'
    ov = {'categories': [], 'products': []}
    for f in ('catalog-part1.json', 'catalog-part2.json', 'catalog.json'):
        fp = ROOT / 'data/nl' / f
        if fp.exists() and f != 'catalog.json' or (f == 'catalog.json' and not ov['products'] and fp.exists()):
            d = json.load(open(fp)); ov['categories'] += d.get('categories', []); ov['products'] += d.get('products', [])
    for c in ov['categories']:
        if c['id'] in CAT: CAT[c['id']].update({k: v for k, v in c.items() if k != 'id'})
    for x in ov['products']:
        if x['id'] in P: P[x['id']].update({k: v for k, v in x.items() if k != 'id'})
    for p in PRODUCTS:
        for v in p['variants']:
            if v.get('options'):
                v['options'] = {OPT_NL.get(k, k): OPT_NL.get(val, val) for k, val in v['options'].items()}
            v['label'] = ' · '.join(OPT_NL.get(x, x) for x in v['label'].split(' · '))
        if p.get('image_by_option'): p['image_by_option'] = {'|'.join(OPT_NL.get(x, x) for x in k.split('|')): v for k, v in p['image_by_option'].items()}
    vf = ROOT / 'data/nl/vehicles.json'
    if vf.exists():
        for x in json.load(open(vf))['vehicles']:
            if x['id'] in VEH: VEH[x['id']].update({k: v for k, v in x.items() if k != 'id'})
    nl_blog = []
    for a in BLOG:
        fp = ROOT / 'data/nl/blog' / Path(a['_file']).name
        if not fp.exists(): continue
        try: b = json.load(open(fp))
        except Exception as e: print('NL BLOG SKIP', fp, e); continue
        b['slug'] = re.sub(r'[^a-z0-9-]+', '-', b['slug'].lower()).strip('-'); b['date'] = a['date']; b['_file'] = a['_file']; b['modified'] = b.get('modified') or a.get('modified')
        SLUG_NL[a['slug']] = b['slug']; SLUG_EN[b['slug']] = a['slug']; nl_blog.append(b)
    BLOG = nl_blog
    BLOG.sort(key=lambda a: a['date'], reverse=True)

# pages whose file name differs per language
import hub, talen
hub.setup(globals())
PAGE_NL = {'withdraw.html': 'herroepen.html', **hub.PAGES_NL}
PAGE_EN = {v: k for k, v in PAGE_NL.items()}
def withdraw_page(): return 'herroepen.html' if LANG == 'nl' else 'withdraw.html'

NL_MONTHS = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december']
def fmt_date(iso):
    d = _dt2.date.fromisoformat(iso)
    if LANG in talen.NEW: return talen.date(d, LANG)
    return f'{d.day} {NL_MONTHS[d.month - 1]} {d.year}' if LANG == 'nl' else d.strftime('%-d %B %Y')
SITE_URL = 'https://' + BRAND['domain']
IMG_OUT = ROOT / 'assets/img'
IMG_OUT.mkdir(parents=True, exist_ok=True)
(ROOT / 'assets/css').mkdir(parents=True, exist_ok=True)
(ROOT / 'assets/js').mkdir(parents=True, exist_ok=True)
for d in ['products', 'bundles', 'vehicles']:
    (ROOT / d).mkdir(exist_ok=True)
VERSION = '22'
import datetime as _dt
BUILD_DATE = _dt.date.today().isoformat()
PAYMENT_METHODS = 'Visa · Mastercard · American Express · Bancontact · Klarna · PayPal · Apple Pay · Google Pay'
SKU_ALIAS = {}  # public code -> Shopify code; empty since the Shopify SKUs were renamed too
ISO = {'Netherlands': 'NL', 'Belgium': 'BE', 'Germany': 'DE', 'France': 'FR', 'Luxembourg': 'LU', 'Austria': 'AT', 'Denmark': 'DK', 'Italy': 'IT', 'Spain': 'ES', 'Sweden': 'SE', 'Ireland': 'IE', 'Poland': 'PL', 'Portugal': 'PT', 'Finland': 'FI', 'Czechia': 'CZ', 'Hungary': 'HU', 'Romania': 'RO', 'Greece': 'GR', 'Slovakia': 'SK', 'Slovenia': 'SI', 'Croatia': 'HR', 'Bulgaria': 'BG', 'Estonia': 'EE', 'Latvia': 'LV', 'Lithuania': 'LT', 'Malta': 'MT', 'Cyprus': 'CY'}
def _handling_max():
    """Largest number of days before dispatch, for Google. During the holiday break that is the wait until 4 January 2027."""
    left = (_dt.date(2027, 1, 4) - _dt.date.today()).days
    return max(1, left) if 0 <= left <= 14 else 1
def _ship_ld(rate, countries, dmin, dmax):
    return {"@type": "OfferShippingDetails", "shippingRate": {"@type": "MonetaryAmount", "value": f"{rate:.2f}", "currency": "EUR"}, "shippingDestination": [{"@type": "DefinedRegion", "addressCountry": ISO[x]} for x in countries if x in ISO], "deliveryTime": {"@type": "ShippingDeliveryTime", "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": _handling_max(), "unitCode": "DAY"}, "transitTime": {"@type": "QuantitativeValue", "minValue": dmin, "maxValue": dmax, "unitCode": "DAY"}}}
_zones = [z for z in BRAND['shipping']['zones'] if z.get('price') is not None]
_days = {'nl': (1, 2), 'be': (1, 2), 'eu1': (2, 3), 'eu': (3, 5)}
SHIPPING_LD = [_ship_ld(z['price'], z['countries'], *_days.get(z['id'], (3, 5))) for z in _zones]
OVERSIZE_LD = [_ship_ld(BRAND['shipping']['oversize_price'], z['countries'], *_days.get(z['id'], (3, 5))) for z in _zones]
RETURN_LD = {"@type": "MerchantReturnPolicy", "returnPolicyCountry": "NL", "applicableCountry": [ISO[x] for z in _zones for x in z['countries'] if x in ISO], "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow", "merchantReturnDays": 30, "returnMethod": "https://schema.org/ReturnByMail", "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility"}
ANALYTICS_HTML = ''
RETIRED = {'__bundles__': 'shop.html', 'rotary-valve': 'shop.html?cat=interior-valves', 'rotary-valve-metal': 'shop.html?cat=interior-valves', 'step-converter': 'products/control-unit.html'}

# ---------------------------------------------------------------- images
_img_cache = {}
# photos recoloured with a generative model (docs/bol-kleurfotos/LEESMIJ.md): Google Merchant requires the IPTC DigitalSourceType mark in the file
AI_IMAGES = ('pd-turbo-ii-white', 'pd-turbo-iii-white', 'pd-round-black', 'pd-winglet-black', 'pd-ceilingflow-frame-black')
AI_XMP = ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
          '<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" Iptc4xmpExt:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"/>'
          '</rdf:RDF></x:xmpmeta><?xpacket end="w"?>').encode('utf-8')
def ai_xmp(path): return {'xmp': AI_XMP} if Path(path).stem.startswith(AI_IMAGES) else {}
def opt(path, maxpx=1100, quality=82):
    """Resize + convert to webp into assets/img/. Returns site-relative path."""
    if not path:
        return None
    key = (path, maxpx)
    if key in _img_cache:
        return _img_cache[key]
    src = ROOT / path
    stem = re.sub(r'[^A-Za-z0-9_-]+', '-', Path(path).stem).strip('-').lower().replace('gc', 'pd')
    name = f'{stem}-{maxpx}.webp'
    dst = IMG_OUT / name
    rel = f'assets/img/{name}'
    if not src.exists():
        if dst.exists():
            _img_cache[key] = rel; return rel
        # fall back to any already-optimised size of the same image
        cands = sorted(IMG_OUT.glob(f'{stem}-*.webp'), key=lambda c: int(c.stem.rsplit('-', 1)[1]))
        if cands:
            pick = next((c for c in reversed(cands) if int(c.stem.rsplit('-', 1)[1]) <= maxpx), cands[-1])
            _img_cache[key] = f'assets/img/{pick.name}'; return _img_cache[key]
        print('MISSING IMAGE', path); return path
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        try:
            im = Image.open(src)
            im = im.convert('RGBA') if im.mode in ('P', 'LA') else im.convert('RGB') if im.mode != 'RGBA' else im
            im.thumbnail((maxpx, maxpx), Image.LANCZOS)
            if im.mode == 'RGBA':
                bg = Image.new('RGB', im.size, (255, 255, 255)); bg.paste(im, mask=im.split()[3]); im = bg
            im.save(dst, 'WEBP', quality=quality, method=6, **ai_xmp(path))
        except Exception as e:
            print('IMG ERR', path, e); return path
    _img_cache[key] = rel
    return rel

def sq(path, maxpx=900):
    return opt(path, maxpx)
def scene(path, maxpx=1800):
    return opt(path, maxpx, 80)
SCENE_KEYS = ['vehicle', 'ventilator-1', 'ventilator-2', 'ventilator-3', '2021', 'PMH', 'Jozef', 'DSC', 'Ceilingflow-at', 'Project1', 'krismar', 'Horse', 'SANY', 'mercedes', 'vanhool', 'Transfer', 'c294', '/51.', 'IMG_', 'b1b68', 'Magazijn', 'magazijn', 'assembly', 'group-photo', 'building', 'le-mans-warehouse', 'MAN-LE4', 'Splash', 'Residence', 'VDL', 'bus-me', 'School', 'kdv']
OG_OUT = ROOT / 'assets/og'
OG_OUT.mkdir(parents=True, exist_ok=True)
_og_cache = {}
def og_jpg(path):
    """1200x630 JPEG for social previews: photos are cover-cropped, product cut-outs sit centred on ivory."""
    if path in _og_cache:
        return _og_cache[path]
    src = ROOT / path
    stem = re.sub(r'[^A-Za-z0-9_-]+', '-', Path(path).stem).strip('-').lower().replace('gc', 'pd')
    dst = OG_OUT / f'{stem}.jpg'; rel = f'assets/og/{stem}.jpg'
    if not src.exists():
        _og_cache[path] = rel if dst.exists() else 'assets/og/og-default.jpg'; return _og_cache[path]
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        im = Image.open(src).convert('RGB'); W, H = 1200, 630
        if is_scene(path) or 'og-default' in path:
            s = max(W / im.width, H / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
            x, y = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x, y, x + W, y + H))
        else:
            canvas = Image.new('RGB', (W, H), (246, 244, 239)); s = min((W - 160) / im.width, (H - 120) / im.height)
            im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2)); im = canvas
        im.save(dst, 'JPEG', quality=86, optimize=True, progressive=True, **ai_xmp(path))
    _og_cache[path] = rel; return rel

_dim_cache = {}
def add_img_dims(html, page_path):
    """Give every local <img> its intrinsic width/height so the layout does not jump while images load."""
    base = Path(page_path).parent
    def fix(m):
        tag = m.group(0)
        if 'width=' in tag or 'height=' in tag: return tag
        s = re.search(r'\ssrc="([^"]+)"', tag)
        if not s or s.group(1).startswith(('http', 'data:')): return tag
        rel = s.group(1).lstrip('/') if s.group(1).startswith('/') else os.path.normpath(str(base / s.group(1)))
        if rel not in _dim_cache:
            try: _dim_cache[rel] = Image.open(ROOT / rel).size
            except Exception: _dim_cache[rel] = None
        d = _dim_cache[rel]
        return tag[:-1] + f' width="{d[0]}" height="{d[1]}">' if d else tag
    return re.sub(r'<img\s[^>]*>', fix, html)

def variant_image_index(p, v):
    """Index in p['images'] of the photo that shows this variant, or None. Keys in image_by_option are one option value, or all values joined with '|'."""
    m = p.get('image_by_option') or {}
    vals = list((v.get('options') or {}).values())
    return m.get('|'.join(vals), next((m[x] for x in vals if x in m), None))

def nb(t):
    i = t.rstrip().rfind(' ')
    return t if i < 0 else t[:i] + '&nbsp;' + t[i + 1:]

def is_scene(path):
    return any(k in path for k in SCENE_KEYS)

# ---------------------------------------------------------------- helpers
VAT = 1.21
def ex_of(n):
    return round(n / VAT, 2)
def ex_price(v):
    if v.get('price') is None: return None
    return v['price_ex'] if v.get('price_ex') is not None else ex_of(v['price'])
def pr2(incl, ex=None, cls='pr'):
    """price block: the price incl. VAT is what the customer pays and is shown largest, ex VAT small underneath (25 Dec 2026)"""
    ex = ex if ex is not None else ex_of(incl)
    return f'<span class="{cls}"><b>{money(incl)}</b><small>incl. VAT</small><em>{money(ex)} ex VAT</em></span>'

def money(n):
    if n is None: return 'Offerte' if LANG == 'nl' else 'Quote'
    if LANG in talen.NEW: return talen.money(n, LANG)
    s = f'{n:,.2f}'
    if s.endswith('.00'): s = s[:-3]
    if LANG == 'nl': s = s.replace(',', '\x00').replace('.', ',').replace('\x00', '.')
    return '€' + s

def esc(s): return H.escape(str(s), quote=True)

def ex_from(p):
    pf = price_from(p)
    return next((ex_price(v) for v in p['variants'] if v.get('price') == pf), None)

def price_from(p):
    """Default (first priced) variant price."""
    v = next((v for v in p['variants'] if v.get('price') is not None), None)
    return v['price'] if v else None

def price_min(p):
    prices = [v['price'] for v in p['variants'] if v.get('price') is not None]
    return min(prices) if prices else None

def bundle_calc(b, choice=None):
    full = 0
    for i, it in enumerate(b['items']):
        sku = it.get('sku') or (choice[i] if choice else it['choices'][0])
        full += SKU[sku][1]['price'] * it['qty']
    import math
    return full, math.floor(full * (1 - b['discount']))

def voltages(p):
    vs = set()
    for v in p['variants']:
        for k, val in (v.get('options') or {}).items():
            if k.lower() in ('voltage', 'spanning'):
                if '12' in val: vs.add('12V')
                if '24' in val: vs.add('24V')
                if 'Motorl' in val: vs.add('Motorless')
            if k in ('Operation', 'Light', 'LED version') and ('12' in val):
                vs.add('12V'); vs.add('24V')
    for sp in (p.get('specs') or {}).values():
        if '12V' in sp and '24V' in sp: vs.update(['12V', '24V'])
    if p['category'] == 'roof-hatches': vs = {'24V'} if 'electric' in p['id'] else {'No power'}
    if p['id'] == 'control-unit': vs = {'24V'}
    if not vs and p['category'] in ('rooftop-ventilators', 'floor-ventilation', 'interior-valves'):
        vs.add('No power')
    return sorted(vs)

def colours(p):
    cols = []
    for v in p['variants']:
        c = colour_of(v.get('options') or {})
        if c and c not in cols: cols.append(c)
    return cols
def colour_of(opts): return next((opts[k] for k in ('Colour', 'Kleur', 'Farbe', 'Couleur') if opts.get(k)), None)
SWATCH = {'white': '#FFFFFF', 'black': '#111111', 'grey': '#9A9A9A', 'light grey': '#CFCFCF', 'dark grey': '#55585C', 'light grey / dark grey': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)', 'wit': '#FFFFFF', 'zwart': '#111111', 'grijs': '#9A9A9A', 'lichtgrijs': '#CFCFCF', 'donkergrijs': '#55585C',
          'weiß': '#FFFFFF', 'schwarz': '#111111', 'grau': '#9A9A9A', 'hellgrau': '#CFCFCF', 'dunkelgrau': '#55585C', 'hellgrau / dunkelgrau': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)',
          'blanc': '#FFFFFF', 'noir': '#111111', 'gris': '#9A9A9A', 'gris clair': '#CFCFCF', 'gris foncé': '#55585C', 'gris clair / gris foncé': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)'}

ICON = {
 'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 5l7 7-7 7"/></svg>',
 'plus': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
 'bag': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8h12l1 13H5L6 8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
 'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
 'menu': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 'close': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>',
 'check': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/></svg>',
 'truck': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="1.6"/><circle cx="17" cy="18" r="1.6"/></svg>',
 'shield': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="m9 12 2 2 4-4"/></svg>',
 'box': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M3 8l9-4 9 4-9 4z"/><path d="M3 8v8l9 4 9-4V8"/><path d="M12 12v8"/></svg>',
 'chat': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M4 5h16v11H8l-4 4z"/></svg>',
 'chev': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
 'doc': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 13h6M9 17h6"/></svg>',
 'bolt': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
 'euro': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M17 6.5A6 6 0 0 0 7.5 9M17 17.5A6 6 0 0 1 7.5 15M4 10.5h9M4 13.5h9"/></svg>',
 'ruler': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="m3 17 14-14 4 4L7 21z"/><path d="m13 7 2 2M10 10l2 2M7 13l2 2"/></svg>',
}

from PIL import Image as _I
_lw, _lh = _I.open(ROOT / 'assets/img/pegasus-logo-200.webp').size
LOGO_IMG = f'<img class="logo-img" src="/assets/img/pegasus-logo-200.webp" alt="" width="{_lw}" height="{_lh}">'
LOGO_SVG = '''<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="24" cy="24" r="23" stroke="url(#pg)" stroke-width="1.4"/><path d="M14 33c2.5-9 8-14 20-15-3 3.5-7 5-9.5 5.5 2 0 5-.5 7.5-2-2 3.5-5.5 5-8.5 5.2 1.5.3 4 .2 6-.8-2.5 3.6-6.3 4.6-9 4.2 1.2.6 2.7.9 4 .8-3 2.6-7 2.8-10.5 2.1z" fill="url(#pg)"/><path d="M14 33l-1.5 3.2" stroke="url(#pg)" stroke-width="1.6" stroke-linecap="round"/></svg>'''
FAV_SVG = LOGO_SVG.replace('aria-hidden="true">', 'aria-hidden="true"><defs><linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E3C990"/><stop offset=".55" stop-color="#C9A96A"/><stop offset="1" stop-color="#9C7B3E"/></linearGradient></defs>', 1)
FAVICON = "data:image/svg+xml," + FAV_SVG.replace('#', '%23').replace('"', "'").replace('<', '%3C').replace('>', '%3E')

def rel(depth):
    return '../' * depth

PRIVATE = json.load(open(ROOT / 'data/private.json')) if (ROOT / 'data/private.json').exists() else {}
ANALYTICS_HTML = PRIVATE.get('analytics_html', '')   # not on the German and French pages: those use only our own counter without cookies
# site verification tags (Search Console, Bing) live in data/private.json: {"gsc_meta": "...", "bing_meta": "..."}
VERIFY_HTML = (f'<meta name="google-site-verification" content="{PRIVATE["gsc_meta"]}">' if PRIVATE.get('gsc_meta') else '') + (f'<meta name="msvalidate.01" content="{PRIVATE["bing_meta"]}">' if PRIVATE.get('bing_meta') else '')
# sinds 15 dec 2026 eigen ontvanger (opslag, push, mail); via FormSubmit kwam nooit iemand op thank-you.html
FORM_ENDPOINT_B64 = base64.b64encode(b'https://formulier.1v1battles.com/sn/pegasus').decode()
def form_open(subject, depth=0, cls='form', extra=''):
    r = rel(depth)
    return (f'<form class="{cls}" action="#" method="POST" data-fs="{FORM_ENDPOINT_B64}" {extra}>'
            f'<input type="hidden" name="formulier" value="{esc(subject)}"><input type="hidden" name="_subject" value="{esc(subject)}"><input type="hidden" name="_template" value="table"><input type="hidden" name="_captcha" value="false">'
            + (f'<input type="hidden" name="taal" value="{LANG}">' if LANG in talen.NEW else '') +
            f'<input type="hidden" name="_next" value="{SITE_URL}/{PREFIX}thank-you.html?form=1"><input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">')

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'

def in_stock(v):
    """`"leverbaar": false` on a variant in data/catalog.json switches button, text, feed and structured data to 'temporarily unavailable'."""
    return v.get('leverbaar', True) not in (False, 'nee', 'no')
def avail(vs): return 'https://schema.org/' + ('InStock' if any(in_stock(v) for v in vs) else 'OutOfStock')
def buyable(v):
    """True when the checkout can hand this variant to Shopify (otherwise the cart sends the customer to the contact page)."""
    if talen.request_mode(LANG): return False  # this shop takes requests for its home country: no offers in structured data, no product feed
    if not SHOPIFY: return True
    sku = SKU_ALIAS.get(v['sku'], v['sku'])
    return sku in SHOPIFY.get('variants', {})
UNBUYABLE = set()
def variant_url(p, v, base):
    """Link that opens the product page on this variant, so the visible price matches the feed. The canonical stays without sku."""
    page = f"products/{p['id']}.html"
    if LANG in talen.NEW and base.endswith('/' + PREFIX): base, page = base[:-len(PREFIX)], talen.path_of(LANG, page)  # feeds: own address per language
    return base + page + ('' if v is p['variants'][0] else '?sku=' + v['sku'])
def product_ld(p):
    if not talen.request_mode(LANG): UNBUYABLE.update(v['sku'] for v in p['variants'] if v.get('price') is not None and not buyable(v))
    offers = [{"@type": "Offer", "sku": v['sku'], "name": v['label'], "price": f"{v['price']:.2f}", "priceCurrency": "EUR", "availability": avail([v]), "itemCondition": "https://schema.org/NewCondition", "url": variant_url(p, v, SITE_URL + '/'), "shippingDetails": {"@type": "OfferShippingDetails", "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "NL"}}, **({"gtin13": v['gtin']} if v.get('gtin') else {})} for v in p['variants'] if v.get('price') is not None and buyable(v)]
    d = {"@context": "https://schema.org", "@type": "Product", "name": p['name'], "sku": p['variants'][0]['sku'], "description": p['summary'], "brand": {"@type": "Brand", "name": p.get("brand") or "Pegasus Depot"}, "image": [f"{SITE_URL}/{sq(p['images'][0], 1400)}"], "category": CAT[p['category']]['name'], "url": f"{SITE_URL}/products/{p['id']}.html"}
    for o in offers:
        o['shippingDetails'] = OVERSIZE_LD if p['category'] in BRAND['shipping'].get('oversize_categories', []) else SHIPPING_LD
        o['hasMerchantReturnPolicy'] = RETURN_LD
    if offers:
        prices = [float(o['price']) for o in offers]
        d["offers"] = {"@type": "AggregateOffer", "lowPrice": f"{min(prices):.2f}", "highPrice": f"{max(prices):.2f}", "priceCurrency": "EUR", "offerCount": len(offers), "offers": offers, "availability": avail([v for v in p['variants'] if v.get('price') is not None and buyable(v)]), "itemCondition": "https://schema.org/NewCondition", "url": f"{SITE_URL}/products/{p['id']}.html", "shippingDetails": offers[0]['shippingDetails'], "hasMerchantReturnPolicy": RETURN_LD}
    ld = ([d] if offers or talen.request_mode(LANG, p) else []) + [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/" + PREFIX}, {"@type": "ListItem", "position": 2, "name": "Shop", "item": SITE_URL + "/shop.html"}, {"@type": "ListItem", "position": 3, "name": CAT[p['category']]['name'], "item": f"{SITE_URL}/shop.html?cat={p['category']}"}, {"@type": "ListItem", "position": 4, "name": p['name']}]}]
    if p.get('faq'):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q['q'], "acceptedAnswer": {"@type": "Answer", "text": q['a']}} for q in p['faq']]})
    return ''.join(jsonld(x) for x in ld)

SOCIAL = [('Instagram', 'https://www.instagram.com/pegasusdepot/'), ('LinkedIn', 'https://www.linkedin.com/company/146603982/')]
ORG_LD = {"@context": "https://schema.org", "@type": "OnlineStore", "name": "Pegasus Depot", "url": SITE_URL, "logo": SITE_URL + "/icon-512.png", "email": BRAND['email'], "sameAs": [u for _, u in SOCIAL], "legalName": BRAND['legal']['name'], "vatID": BRAND['legal']['vat'], "identifier": "KvK " + BRAND['legal']['kvk'], "address": {"@type": "PostalAddress", "streetAddress": "Kazemat 7", "postalCode": "3905 NR", "addressLocality": "Veenendaal", "addressCountry": "NL"}, "contactPoint": {"@type": "ContactPoint", "contactType": "customer service", "email": BRAND['email'], "availableLanguage": ["English", "Dutch"]}, "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": "NL", "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow", "merchantReturnDays": 30}, "areaServed": "EU", "description": "Premium vehicle ventilation, roof hatches and interior LED lighting for vans, campers, horse trailers, buses and ambulances."}

# ---------------------------------------------------------------- layout
def fonts(r):
    """German and French pages load the fonts from our own server: no request to Google before the visitor agrees."""
    if LANG in talen.NEW:
        return f'<link rel="preload" href="{r}assets/fonts/manrope-latin.woff" as="font" type="font/woff" crossorigin>\n<link rel="stylesheet" href="{r}assets/css/letters.css?v={VERSION}">'
    return '''<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Manrope:wght@400;500;600;700;800&display=swap">'''

def head(title, desc, depth=0, og_image=None, canonical=None, noindex=False, preload=None, og_type='website', extra_meta=''):
    r = rel(depth)
    if len(title) > 60 and title.endswith(' · Pegasus Depot'): title = title[:-len(' · Pegasus Depot')]
    if len(desc) < 80: desc = desc.rstrip() + ' ' + tr('In stock in the Netherlands, shipped across Europe.')
    if len(desc) > 158:
        cut = desc[:155]; k = max(cut.rfind('. '), cut.rfind('.'))
        desc = cut[:k + 1] if k > 110 else cut.rsplit(' ', 1)[0] + '…'
    og = og_jpg(og_image or 'assets/img/og-default.webp')
    extra = ('<meta name="robots" content="noindex,nofollow">' if noindex else '') + (f'<link rel="preload" as="image" href="{r}{preload}" fetchpriority="high">' if preload else '')
    return f'''<!DOCTYPE html>
<html lang="{LANG}" data-root="{'/' if PREFIX else r}" data-pages="{r}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE_URL}/{PREFIX}{canonical or ''}">__HREFLANG__
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="{og_type}"><meta property="og:url" content="{SITE_URL}/{PREFIX}{canonical or ''}"><meta property="og:image" content="{SITE_URL}/{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:type" content="image/jpeg"><meta name="twitter:image" content="{SITE_URL}/{og}"><meta property="og:site_name" content="Pegasus Depot"><meta name="twitter:card" content="summary_large_image">{extra}{extra_meta}
<meta name="theme-color" content="#0B0C0E">
<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">{VERIFY_HTML}{"" if LANG in talen.NEW else ANALYTICS_HTML}
<script defer src="https://stats.1v1battles.com/nv.js" data-website-id="60d32155-afb8-4ccb-9e4f-1d437df92088"></script>
{fonts(r)}
<link rel="stylesheet" href="{r}assets/css/site.css?v={VERSION}">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E3C990"/><stop offset=".55" stop-color="#C9A96A"/><stop offset="1" stop-color="#9C7B3E"/></linearGradient></defs></svg>'''

# Holiday break: first parcels leave on Monday 4 January 2027 and reach the Netherlands and Belgium on 5 January.
# From 4 January 15:00 (last order that still arrives on the 5th) the regular texts come back, in site.js without a new build.
XMAS_END = _dt.date(2027, 1, 4)
HOLIDAY_END = '2027-01-04T15:00:00+01:00'
HOLIDAY = _dt.date.today() <= XMAS_END
def hol(regular, holiday):
    """During the holiday break (same date as the bar on top) show the holiday text; site.js swaps back at HOLIDAY_END even without a new build."""
    return f'<span data-hol>{holiday}</span><span data-hol-off hidden>{regular}</span>' if HOLIDAY else regular

def header(depth=0):
    r = rel(depth)
    cat_items = ''.join(f'<a class="m-item" href="{r}shop.html?cat={c["id"]}"><img src="{r}{sq(c["image"],200)}" alt="{esc(c["name"])}"><div><b>{esc(c["name"])}</b><span>{esc(c["short"])}</span></div></a>' for c in CATS)
    veh_items = ''.join(f'<a class="m-item" href="{r}vehicles/{v["id"]}.html"><img src="{r}{scene(v["hero"],200)}" alt="" style="object-fit:cover;padding:0"><div><b>{esc(v["name"])}</b><span>{esc(v["eyebrow"])}</span></div></a>' for v in VEHICLES)
    best = [P['turbo-iii'], P['le-mans'], P['v12-valve'], P['turbo-ii']]
    hero_b = [b for b in BUNDLES if b.get('hero')][:4]
    bundle_items = ''.join(f'<a class="m-item" href="{r}bundles/{b["id"]}.html"><img src="{r}{sq(b["images"][0],200)}" alt=""><div><b>{esc(b["name"])}</b><span>{esc(b["tagline"])}</span></div></a>' for b in hero_b)
    kit_items = ''.join(f'<a class="m-item" href="{r}bundles/{b["id"]}.html"><img src="{r}{sq(b["images"][0],200)}" alt=""><div><b>{esc(b["name"])}</b><span>Save {int(b["discount"]*100)}%</span></div></a>' for b in hero_b[:2])
    best_items = ''.join(f'<a class="m-item" href="{r}products/{p["id"]}.html"><img src="{r}{sq(p["images"][0],200)}" alt="{esc(p["name"])}"><div><b>{esc(p["short_name"])}</b><span>{money(price_from(p))} incl. VAT</span></div></a>' for p in best)
    xmas_bar = ''
    if HOLIDAY:
        if LANG == 'nl':
            xm_txt = '<b>Feestdagen:</b> je kunt gewoon bestellen. Levering in Nederland en België op 5 januari, in andere EU-landen een paar dagen later.'
        else:
            xm_txt = '<b>Holiday break:</b> you can still order. Delivery in the Netherlands and Belgium on 5 January, in other EU countries a few days later.'
        xmas_bar = f'<div class="xmas-bar" style="background:#C9A96A;color:#111;text-align:center;font-size:13px;line-height:1.5;padding:7px 14px">{xm_txt}</div><script>if(new Date()>new Date("{HOLIDAY_END}")){{var x=document.currentScript.previousElementSibling;x&&x.remove()}}</script>'
    return f'''{xmas_bar}
<div class="announce">__LANG_HINT__<span>{hol('EU shipping from €9.50, Netherlands next day', 'EU shipping from €9.50 per order')}</span><span>{hol('Ships within 24h from stock', 'From stock in the Netherlands')}</span><span>Trade &amp; fleet accounts welcome</span><span>EMC tested · Dutch engineered</span></div>
<header class="header"><div class="wrap header-in">
  <a class="logo" href="/{PREFIX}" aria-label="Pegasus Depot home">{LOGO_IMG}<span>PEGASUS<small>DEPOT</small></span></a>
  <ul class="nav">
    <li><a href="{r}shop.html">Shop {ICON['chev']}</a>
      <div class="mega mega--wide">
        <div><h5>By category</h5>{cat_items}</div>
        <div><h5>Bestsellers</h5>{best_items}</div>
        <a class="m-feature" href="{r}products/le-mans.html" style="background-image:url('{r}{scene(P['le-mans']['images'][2],900)}')"><b>Le Mans 850 m³/h</b><span>Suction and blowing, 12V or 24V, 64 mm above the roof. From {money(price_from(P['le-mans']))} incl. VAT.</span></a>
      </div></li>
    <li><a href="{r}vehicles/commercial-vans.html">Shop by vehicle {ICON['chev']}</a>
      <div class="mega mega--cols"><div>{veh_items}</div>
        <a class="m-feature" href="{r}vehicles/horse-trailers.html" style="background-image:url('{r}{scene(VEH['horse-trailers']['hero'],900)}')"><b>Horse trailers</b><span>Calm horses arrive ready to perform.</span></a>
      </div></li>
    <li><a href="{r}trade.html">Trade</a></li>
    <li><a href="{r}blog.html">Guides</a></li>
    <li><a href="{r}about.html">About</a></li>
  </ul>
  <div class="hdr-actions">
    __LANG_MENU__
    <a href="#" class="icon-btn" data-open-search aria-label="Search">{ICON['search']}</a>
    <a href="#" class="icon-btn" data-open-cart aria-label="Cart">{ICON['bag']}<span class="cart-count"></span></a>
    <button class="icon-btn burger" id="burger" aria-label="Menu">{ICON['menu']}</button>
  </div>
</div></header>
<nav class="mnav" id="mnav" aria-label="Mobile">
  <div class="top"><a class="logo" href="/{PREFIX}">{LOGO_IMG}<span>PEGASUS<small>DEPOT</small></span></a><button class="icon-btn" id="mnav-close" aria-label="Close">{ICON['close']}</button></div>
  __LANG_ROWS__
  <a class="row" href="{r}shop.html">Shop all products</a>
  <h5>Categories</h5>{''.join(f'<a class="row" href="{r}shop.html?cat={c["id"]}">{esc(c["name"])}</a>' for c in CATS)}
  <a class="row" href="{r}{hub.url(hub.PARTS)}">Spare parts by article number</a>
  <h5>By vehicle</h5>{''.join(f'<a class="row" href="{r}vehicles/{v["id"]}.html">{esc(v["name"])}</a>' for v in VEHICLES)}
  <h5>Company</h5><a class="row" href="{r}trade.html">Trade &amp; fleet accounts</a><a class="row" href="{r}blog.html">Guides &amp; advice</a><a class="row" href="{r}about.html">About Pegasus Depot</a><a class="row" href="{r}contact.html">Contact</a><a class="row" href="{r}shipping-returns.html">Shipping &amp; returns</a>
</nav>
<div class="search" id="search"><button class="icon-btn search-close" id="search-close" aria-label="Close">{ICON['close']}</button><div class="search-in"><input id="search-input" type="search" aria-label="Search products" placeholder="Search products or article numbers…" autocomplete="off"><div class="search-res" id="search-res"></div></div></div>
<div class="overlay" id="overlay"></div>
<div class="lang-bar" id="lang-bar" hidden data-alts="__ALTS__"></div>
<aside class="drawer" id="drawer" aria-label="Cart">
  <div class="drawer-head"><b>Your cart</b><button class="icon-btn" data-close-cart aria-label="Close" style="color:var(--text)">{ICON['close']}</button></div>
  <div class="ship-bar" style="display:none"><span id="ship-txt"></span></div>
  <div class="drawer-body" id="cart-body"></div>
  <div class="drawer-foot"><div class="row"><span>Subtotal</span><span id="cart-sub">€0</span></div><div class="row"><span id="cart-ship-lbl">Shipping (NL)</span><span id="cart-ship">–</span></div><div class="row total"><span>Total incl. VAT</span><span id="cart-total">€0</span></div>
  <a class="btn btn-gold btn-block" id="checkout-btn" href="{r}checkout.html" style="margin-top:14px">Secure checkout {ICON['arrow']}</a><p class="muted" style="font-size:12px;text-align:center;margin-top:10px"><span id="drawer-note">Shipping shown for the Netherlands; change your country at checkout.</span> One roof hatch ships for €{BRAND['shipping']['oversize_price']} to every EU country; other products in the same order add the normal rate once.</p><p class="muted" style="font-size:12px;text-align:center;margin-top:6px">{PAYMENT_METHODS}</p></div>
</aside>
<div class="toast" id="toast">{ICON['check']}<span></span></div>
'''

def footer(depth=0):
    r = rel(depth)
    return f'''
<footer class="footer"><div class="wrap">
  <div class="footer-grid">
    <div><a class="logo" href="/{PREFIX}">{LOGO_IMG}<span>PEGASUS<small>DEPOT</small></span></a>
      <p style="margin-top:16px;max-width:34ch">Dutch online store for premium ventilation, roof hatches and interior lighting for vehicles that work harder. Shipped across Europe from our stock in the Netherlands.</p>
      <p style="margin-top:14px;color:var(--text-inv)">{esc(BRAND['email'])}<br>{(esc(BRAND['phone']) + '<br>') if BRAND.get('phone') else ''}{esc(BRAND['address'])}</p><p style="margin-top:10px;font-size:12px;color:var(--text-inv)">{esc(BRAND['legal']['name'])} · {esc(BRAND['legal']['address'])}<br>KvK {BRAND['legal']['kvk']} · VAT {BRAND['legal']['vat']}{talen.footer_ids()}</p><p style="margin-top:16px"><a class="undo-link" href="{r}{withdraw_page()}">Undo my purchase</a></p></div>
    <div><h5>Shop</h5>{''.join(f'<a href="{r}shop.html?cat={c["id"]}">{esc(c["name"])}</a>' for c in CATS)}<a href="{r}{hub.url(hub.VAN)}">Roof hatch for van and camper</a><a href="{r}{hub.url(hub.BUS)}">Roof hatch for bus and coach</a><a href="{r}{hub.url(hub.PARTS)}">Spare parts by article number</a></div>
    <div><h5>By vehicle</h5>{''.join(f'<a href="{r}vehicles/{v["id"]}.html">{esc(v["nav"])}</a>' for v in VEHICLES)}</div>
    <div><h5>Company</h5><a href="{r}about.html">About us</a><a href="{r}blog.html">Guides &amp; advice</a><a href="{r}trade.html">Trade &amp; fleet accounts</a><a href="{r}contact.html">Contact</a><a href="{r}shipping-returns.html">Shipping &amp; returns</a><a href="{r}terms.html">Terms &amp; warranty</a><a href="{r}privacy.html">Privacy</a>{talen.footer_link(r)}</div>
    <div><h5>Why Pegasus Depot</h5><p>✓ OEM-grade products<br>✓ EMC tested motors<br>{hol('✓ Ships within 24h from NL', '✓ From stock in NL')}<br>✓ 2-year warranty<br>✓ Trade pricing for fleets and bodybuilders</p>
      <div class="pay" style="margin-top:16px"><span>VISA</span><span>MASTERCARD</span><span>AMEX</span><span>BANCONTACT</span><span>KLARNA</span><span>PAYPAL</span></div>
      <p class="social" style="margin-top:16px">{''.join(f'<a href="{u}" rel="noopener" target="_blank">{n}</a>' for n, u in SOCIAL)}</p></div>
  </div>
  <div class="footer-bottom"><span>© 2026 Pegasus Depot · {esc(BRAND['domain'])} · Prices incl. 21% VAT, ex VAT shown underneath</span><span>Pegasus Depot is a Dutch online store registered with the Netherlands Chamber of Commerce (KvK 91594928).</span></div>
</div></footer>
<script src="{r}assets/js/catalog.js?v={VERSION}"></script>
<script src="{r}assets/js/site.js?v={VERSION}"></script>
</body></html>'''

# ---------------------------------------------------------------- components
def card(p, depth=0, dark=False):
    r = rel(depth)
    pf = price_from(p)
    badges = ''.join(f'<span class="badge {"gold" if b in ("Bestseller","Most popular","New","Populairst","Nieuw","Neu","Meilleure vente","Nouveau") else ""}">{esc(b)}</span>' for b in p.get('badges', [])[:2])
    cols = colours(p)
    sw = ''.join(f'<i class="swatch" style="background:{SWATCH.get(c.lower(),"#ddd")}" title="{esc(c)}"></i>' for c in cols[:4])
    first = next((v for v in p['variants'] if v.get('price') is not None), p['variants'][0])
    prices = sorted(set(v['price'] for v in p['variants'] if v.get('price') is not None))
    multi = len([v for v in p['variants'] if v.get('price') is not None]) > 1
    pr = (pr2(pf, ex_from(p)) if pf is not None else 'On request') + (f'<small>{len(p["variants"])} options</small>' if multi else '')
    add = (f'<a class="add" href="{r}products/{p["id"]}.html" aria-label="Choose options">{ICON["arrow"]}</a>' if multi or p.get('quote_only') or not in_stock(first) or p['id'].startswith('roof-hatch-electric')
           else f'<button class="add" data-add-sku="{first["sku"]}" data-product="{p["id"]}" aria-label="Add to cart">{ICON["plus"]}</button>')
    return f'''<article class="card {'card--dark' if dark else ''}" data-card data-cat="{p['category']}" data-veh="{','.join(p.get('applications',[]))}" data-volt="{','.join(voltages(p))}" data-price="{pf or 99999}" data-name="{esc(p['name'])}" data-order="{PRODUCTS.index(p)}" data-txt="{esc((p['name']+' '+p['tagline']+' '+' '.join(v['sku'] for v in p['variants'])).lower())}">
  <div class="card-media"><div class="card-badges">{badges}</div><img src="{r}{sq(p['images'][0])}" alt="{esc(p['name'])}" loading="lazy"></div>
  <div class="card-body"><div class="card-cat">{esc(CAT[p['category']]['name'])}</div><h3 class="card-title"><a href="{r}products/{p['id']}.html">{esc(p['name'])}</a></h3><p class="card-sub">{esc(p['tagline'])}</p>
  <div class="card-foot"><div><div class="price">{pr}</div>{f'<div class="swatches" style="margin-top:6px">{sw}</div>' if sw else ''}</div>{add}</div></div>
</article>'''

def bundle_card(b, depth=0):
    r = rel(depth)
    full, price = bundle_calc(b)
    imgs = ''.join(f'<img src="{r}{sq(i,500)}" alt="{esc(b["name"])}" loading="lazy">' for i in b['images'][:3])
    parts = [f'{it["qty"]}× ' * (it['qty'] > 1) + P[it['product']]['short_name'] for it in b['items']]
    return f'''<article class="bundle-card">
  <div class="bundle-media"><div class="stack">{imgs}</div><div class="plus">{''.join(f'<span>{esc(x)}</span>' for x in parts[:4])}{'<span>…</span>' if len(parts)>4 else ''}</div></div>
  <div class="bundle-body"><div class="pill-row">{''.join(f'<span class="save-pill">{esc(x)}</span>' for x in b.get('badges',[])[:2])}</div>
  <h3 class="card-title"><a href="{r}bundles/{b['id']}.html">{esc(b['name'])}</a></h3><p class="card-sub">{esc(b['tagline'])}</p>
  <div class="card-foot"><div class="price"><span class="was">{money(ex_of(full))}</span>{money(ex_of(price))}<small>ex VAT</small><em class="incl">{money(price)} incl.</em></div><a class="btn btn-gold btn-sm" href="{r}bundles/{b['id']}.html">Build kit {ICON['arrow']}</a></div></div>
</article>'''

def vehicle_tile(v, depth=0):
    r = rel(depth)
    return f'<a class="veh-tile" href="{r}vehicles/{v["id"]}.html"><img src="{r}{scene(v["hero"],900)}" alt="{esc(v["name"])}" loading="lazy"><span class="arrow">{ICON["arrow"]}</span><div><b>{esc(v["name"])}</b><span>{esc(v["headline"])}</span></div></a>'

def faq_block(items):
    if not items: return ''
    return '<div class="faq">' + ''.join(f'<details><summary>{esc(q["q"])}</summary><p>{esc(q["a"])}</p></details>' for q in items) + '</div>'

def newsletter(depth=0):
    r = rel(depth)
    return f'''<section class="section ivory"><div class="wrap"><div class="band reveal">
  <div><div class="eyebrow">Trade &amp; fleet</div><h2 class="h2" style="margin:12px 0 14px">Bodybuilder, converter or fleet manager?</h2><p class="lead">Open a trade account for volume pricing, ex-VAT invoicing and a dedicated contact who answers within 24 hours.</p></div>
  <div>{form_open('Trade pricing request (band)', depth, cls='')}<input type="email" name="email" placeholder="Your work email" required><button class="btn btn-gold">Request trade pricing</button></form><p class="muted" style="font-size:12.5px;margin-top:12px">Or email {esc(BRAND['email'])}. No spam, no newsletters you did not ask for.</p></div>
</div></div></section>'''

def holiday_line():
    """Feestdagen-regel op home (directeur 19 nov 2026): alleen levertijden die al op shipping-returns.html staan, geen korting, geen deadline of timer."""
    if _dt.date.today() > _dt.date(2026, 12, 20):
        return ''  # voorbij: de regel "In time for the holidays" mag na de feestdagen niet terugkomen
    return '<div class="wrap" style="padding-top:18px;padding-bottom:4px"><p style="margin:0;font-size:14.5px;line-height:1.6;color:var(--text-2)"><b>In time for the holidays.</b> Order before 15:00 Monday to Wednesday or before 12:00 on Thursday and it ships the same day (orders after Thursday 12:00 ship on Monday): Netherlands and Belgium next working day, Germany, France, Austria or Denmark in 2 to 3 working days, the rest of the EU in 3 to 5. Unused items can go back within 30 days. <a class="link" href="shipping-returns.html" data-umami-event="feestdagen-verzending">Shipping &amp; returns</a></p></div>'

def trust_strip():
    return f'''<div class="trust"><div class="wrap trust-in">
  <div class="trust-item">{ICON['truck']}<div><b>{hol('Ships within 24h', 'From Dutch stock')}</b><span>From our Dutch warehouse, across the EU</span></div></div>
  <div class="trust-item">{ICON['shield']}<div><b>EMC tested motors</b><span>Tested for interference with vehicle electronics</span></div></div>
  <div class="trust-item">{ICON['box']}<div><b>Configure on the page</b><span>Switch, valve and floor inlet added in one click</span></div></div>
  <div class="trust-item">{ICON['chat']}<div><b>Specialist advice</b><span>Real answers on cut-outs, voltage and airflow</span></div></div>
</div></div>'''

# ---------------------------------------------------------------- pages
def turbo_spot():
    """Uitgelicht op home: Turbo III (sinds 1 nov 2026, de enige die nu echt verkoopt via bol). Directe kleurknoppen in de eigen winkelwagen."""
    t = P['turbo-iii']
    COL_EN = {'Wit': 'White', 'Zwart': 'Black', 'Weiß': 'White', 'Schwarz': 'Black', 'Blanc': 'White', 'Noir': 'Black'}  # NL-overlay vertaalt het label al; de knoptekst gaat via nl.json
    btns = ''.join(f'<button class="btn {"btn-dark" if i == 0 else "btn-ghost"}" data-add-sku="{v["sku"]}" data-product="turbo-iii">Add {COL_EN.get(v["label"], v["label"]).lower()} to cart</button>' for i, v in enumerate(t['variants']))
    return f'''<section class="section ivory-2" id="turbo-iii"><div class="wrap">
  <div class="split reveal"><div class="media"><img src="{sq(t['images'][0],1000)}" alt="{esc(t['name'])}" loading="lazy"><span class="tag">Turbo III · Ø 80 mm</span></div>
  <div><div class="eyebrow">Winter pick · no power needed</div><h2 class="h2" style="margin:12px 0 16px">Fresh air while you drive. Zero watts.</h2><p class="lead">{esc(t['summary'])}</p>
  <ul class="checks"><li>{ICON['check']}<div><b>Against condensation</b>Keeps air moving in the cold months without draining your battery.</div></li><li>{ICON['check']}<div><b>Small cut-out</b>80 mm hole, roof thickness 1 to 17 mm, no glue.</div></li><li>{ICON['check']}<div><b>Valve included</b>Close it from the inside when you park for the night.</div></li></ul>
  <div class="price" style="margin:6px 0 18px">{pr2(price_from(t), ex_from(t))}</div>
  <div class="hero-cta">{btns}<a class="link" href="products/turbo-iii.html">Specs and winter FAQ {ICON['arrow']}</a></div></div></div>
</div></section>'''

def lemans_spot():
    """Uitgelicht op home naast Turbo III (directeur 22 nov 2026, #10b): 3 Le Mans-orders via bol in 10 dagen. 12V-kleurknoppen in de eigen winkelwagen, NL ook de bol-route. Geen korting, geen timer."""
    t = P['le-mans']
    BTN = {'02-2200': 'Add 12V white to cart', '02-2200-ZW': 'Add 12V black to cart'}  # op sku, want het NL-label is vertaald
    btns = ''.join(f'<button class="btn {"btn-dark" if i == 0 else "btn-ghost"}" data-add-sku="{v["sku"]}" data-product="le-mans">{BTN[v["sku"]]}</button>' for i, v in enumerate(v for v in t['variants'] if v['sku'] in BTN))
    bol = (f'<p class="bol-line" style="font-size:13px;color:var(--text-2);margin:12px 2px 0;line-height:1.6"><b>Prefer to order via bol.com?</b> <a href="{t["bol_url"]}" target="_blank" rel="noopener" data-umami-event="bol-alternatief-klik" data-umami-event-product="le-mans" data-umami-event-plek="home" style="color:var(--gold);text-decoration:underline">The Le Mans is also in our own bol.com store</a>.</p>') if t.get('bol_url') and LANG == 'nl' else ''
    return f'''<section class="section ivory" id="le-mans"><div class="wrap">
  <div class="split reveal"><div class="media"><img src="{sq(t['images'][0],1000)}" alt="{esc(t['name'])}" loading="lazy"><span class="tag">Le Mans · 850 m³/h</span></div>
  <div><div class="eyebrow">Our bestseller · 12V and 24V</div><h2 class="h2" style="margin:12px 0 16px">Serious airflow for vans, horse trucks and ambulances.</h2><p class="lead">{esc(t['summary'])}</p>
  <ul class="checks"><li>{ICON['check']}<div><b>Suction and blowing</b>Reversible, 850 m³/h under a low cover of 64 mm.</div></li><li>{ICON['check']}<div><b>EMC tested</b>Tested for interference with the electronics of your vehicle.</div></li><li>{ICON['check']}<div><b>Complete it on the page</b>Switch, speed control and interior valve added in one click.</div></li></ul>
  <div class="price" style="margin:6px 0 18px">{pr2(price_from(t), ex_from(t))}</div>
  <div class="hero-cta">{btns}<a class="link" href="products/le-mans.html" data-umami-event="home-naar-lemans">All voltages and specs {ICON['arrow']}</a></div>{bol}</div></div>
</div></section>'''

def page_index():
    lm = P['le-mans']
    best_ids = ['le-mans', 'v12-valve', 'turbo-ii', 'winglet', 'speedcontrol', 'switch-fan', 'floor-ventilator-129', 'roof-hatch-electric-large']
    hero_bundles = [b for b in BUNDLES if b.get('hero')]
    reviews = [
        ('Parts from real stock in the Netherlands, so you can plan the job around them.', 'Stock and speed'),
        ('Everything that fits, added on the product page: switch, valve and floor inlet, matched to the same cut-out.', 'Nothing missing on installation day'),
        ('Specialists who answer technical questions with drawings and data sheets, not with a chatbot.', 'Real technical support'),
    ]
    compare_rows = [('le-mans', '850 m³/h', '12V / 24V', '80 W', '52 dB(A)', 'Ø 230 mm', 'Blow &amp; suck'),
                    ('le-mans-ll', '515 to 565 m³/h', '12V / 24V', '34 W', '65 dB(A)', 'Ø 230 mm', 'Suck, brushless'),
                    ('rooftop-round', '850 m³/h', '12V / 24V', '80 W', '52 dB(A)', 'Ø 230 mm', 'Blow &amp; suck'),
                    ('winglet', '65 m³/h', '12V', '3 W', '32 dB(A)', 'Ø 80 mm', 'Suck'),
                    ('turbo-ii', '~245 m³/h at 100 km/h', 'None', '0 W', 'Silent', 'Ø 128 mm', 'Suck while driving'),
                    ('turbo-iii', '~120 m³/h at 100 km/h', 'None', '0 W', 'Silent', 'Ø 80 mm', 'Suck while driving'),
                    ('exhaust-ventilator', 'Venturi', 'None', '0 W', 'Silent', 'max. Ø 140 mm', 'Suck while driving')]
    h = head('Pegasus Depot · Vehicle Ventilation & Roof Hatches', 'Rooftop ventilators, interior valves, switches, roof hatches and LED lighting for vans, campers, horse trailers, buses and ambulances. Dutch engineered, EMC tested, shipped across Europe from Dutch stock.', 0, lm['images'][2], '', preload=scene(lm['images'][2], 2000))
    h += jsonld(ORG_LD) + jsonld({"@context": "https://schema.org", "@type": "WebSite", "name": "Pegasus Depot", "url": SITE_URL})
    h += header(0)
    h += f'''
<section class="hero"><div class="hero-bg" style="background-image:url('{scene(lm['images'][2],2000)}')"></div>
<div class="wrap hero-in">
  <div><div class="eyebrow">{hol('Dutch engineered · EMC tested · Ships in 24h', 'Dutch engineered · EMC tested · From Dutch stock')}</div>
    <h1 class="h-display">Engineered airflow for vehicles that <em>work harder.</em></h1>
    <p class="lead">Rooftop ventilators, closable valves, roof hatches and LED lighting for vans, campers, horse trailers, coaches and ambulances. {hol('OEM-grade parts, in stock, shipped within 24h, backed by specialists who know the products.', 'OEM-grade parts, in stock in the Netherlands, backed by specialists who know the products.')}</p>
    <div class="hero-cta"><a class="btn btn-gold btn-lg" href="shop.html?cat=rooftop-ventilators">Shop rooftop ventilators {ICON['arrow']}</a><a class="btn btn-ghost btn-lg" href="#configure">How configuring works</a></div></div>
  <div class="hero-stats"><div class="stat"><b>850</b><span>m³/h airflow from the Le Mans, our bestseller</span></div><div class="stat"><b>{hol('24h','27')}</b><span>{hol('dispatch from stock in the Netherlands','EU countries where you can order online')}</span></div><div class="stat"><b>3</b><span>add-on groups on every fan page: switch, valve, floor inlet</span></div><div class="stat"><b>{sum(1 for p in PRODUCTS for v in p['variants'] if v.get('price') is not None)}</b><span>article numbers, from roof fan to light</span></div></div>
</div></section>
{trust_strip()}
{holiday_line()}
{turbo_spot()}
{lemans_spot()}

<section class="section dark"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">Shop by category</div><h2 class="h2">Everything between the roof and the floor.</h2></div><a class="link" href="shop.html">View all {len(PRODUCTS)} products {ICON['arrow']}</a></div>
  <div class="cat-grid reveal">{''.join(f'<a class="cat-tile" href="shop.html?cat={c["id"]}"><span class="count">{sum(1 for p in PRODUCTS if p["category"]==c["id"])} products</span><img src="{sq(c["image"],700)}" alt="{esc(c["name"])}" loading="lazy"><b>{esc(c["name"])}</b><span>{esc(c["short"])}</span></a>' for c in CATS)}</div>
</div></section>

<section class="section ivory"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">Bestsellers</div><h2 class="h2">Our most popular parts for vans, campers and buses.</h2></div><a class="link" href="shop.html">Shop all {ICON['arrow']}</a></div>
  <div class="grid reveal">{''.join(card(P[i]) for i in best_ids)}</div>
</div></section>

<section class="section--tight ivory" style="padding-top:0"><div class="wrap">{hub.hatch_band('home')}</div></section>
<section class="section dark-2" id="configure"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">How it works</div><h2 class="h2">One product page. Everything that goes with it.</h2><p class="lead" style="margin-top:12px">No bundles to compare: pick your ventilator, then add the switch, the interior valve and the floor inlet right under the Add to cart button, each with a photo and its price.</p></div><a class="link" href="products/le-mans.html">Try it on the Le Mans {ICON['arrow']}</a></div>
  <div class="pain-grid reveal"><div class="pain"><div class="num">01</div><b>Choose the fan</b><p>Voltage and colour on the product page; the price updates as you go.</p></div><div class="pain"><div class="num">02</div><b>Add what goes with it</b><p>Frequently added shows only parts that fit: switch, interior valve or grille, floor inlet, each with a picture.</p></div><div class="pain"><div class="num">03</div><b>Pick colour or version</b><p>Tap a tile, choose the colour or version, done. Everything lands in one order and ships from stock in the Netherlands.</p></div></div>
</div></section>

<section class="section ivory-2"><div class="wrap">
  <div class="split reveal"><div class="media"><img src="{scene(P['le-mans']['images'][3],1400)}" alt="Le Mans rooftop ventilator installed on a van roof" loading="lazy"><span class="tag">Le Mans · 850 m³/h</span></div>
  <div><div class="eyebrow">The Le Mans system</div><h2 class="h2" style="margin:12px 0 16px">One roof fan that extracts and blows.</h2><p class="lead">The Le Mans moves 850 m³/h in either direction and rises only 64 mm above the roof. Build it into a complete system in four steps.</p>
  <ul class="checks"><li>{ICON['check']}<div><b>1. Choose your fan</b>12V or 24V, white or black, or motorless.</div></li><li>{ICON['check']}<div><b>2. Add a switch</b>Round, square or illuminated with ventilation symbol: blow / off / suck.</div></li><li>{ICON['check']}<div><b>3. Finish the ceiling</b>V12 closable valve (manual or electric), Flower Power LED valve or honeycomb grille.</div></li><li>{ICON['check']}<div><b>4. Control and protect</b>Speedcontrol for silent nights, snow filter and a floor vent for a full airflow loop.</div></li></ul>
  <div class="hero-cta"><a class="btn btn-dark" href="products/le-mans.html">Configure your Le Mans {ICON['arrow']}</a><a class="btn btn-ghost" href="shop.html?cat=rooftop-ventilators">All rooftop ventilators</a></div></div></div>
</div></section>

<section class="section ivory"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">Shop by vehicle</div><h2 class="h2">Built for the way your vehicle works.</h2></div></div>
  <div class="veh-grid reveal">{''.join(vehicle_tile(v) for v in VEHICLES)}</div>
</div></section>

<section class="section white"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">Which roof fan?</div><h2 class="h2">Seven ventilators, one honest comparison.</h2></div><a class="link" href="shop.html?cat=rooftop-ventilators">Shop rooftop ventilators {ICON['arrow']}</a></div>
  <div class="table-wrap reveal"><table class="compare"><thead><tr><th>Model</th><th></th><th>Airflow</th><th>Voltage</th><th>Power</th><th>Noise</th><th>Roof cut-out</th><th>Function</th><th>Price incl. VAT</th></tr></thead><tbody>
  {''.join(f'<tr><td><a href="products/{i}.html">{esc(P[i]["short_name"])}</a></td><td><img src="{sq(P[i]["images"][0],200)}" alt=""></td><td>{a}</td><td>{v}</td><td>{w}</td><td>{n}</td><td>{c}</td><td>{f}</td><td><b>{money(price_from(P[i]))}</b><br><small class="muted">{money(ex_from(P[i]))} ex VAT</small></td></tr>' for i,a,v,w,n,c,f in compare_rows)}
  </tbody></table></div>
</div></section>

<section class="section dark"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">Why buy from Pegasus Depot</div><h2 class="h2">OEM-grade quality. Webshop convenience.</h2></div></div>
  <div class="usp-grid reveal">
    <div class="usp">{ICON['bolt']}<b>EMC tested motors</b><p>Our electric ventilators are EMC tested so they are designed not to interfere with radios, telematics or medical equipment. Reports for our electric roof hatches, control unit and dome lights are available on request.</p></div>
    <div class="usp">{ICON['box']}<b>From Dutch stock</b><p>The range is in stock in the Netherlands. {hol('Order Monday to Wednesday before 15:00 CET, or Thursday before 12:00, and it ships the same day.', 'You can order now, we ship again from Monday 4 January.')}</p></div>
    <div class="usp">{ICON['ruler']}<b>Made to fit</b><p>Standard 230 mm, 128 mm and 80 mm cut-outs, roof thickness ranges up to 70 mm, and dimensional drawings for the main products.</p></div>
    <div class="usp">{ICON['euro']}<b>Configure it your way</b><p>Add the switch, interior valve and floor inlet on the product page, with photos and prices alongside. Trade accounts get volume pricing and ex-VAT invoicing. No hidden surcharges.</p></div>
  </div>
</div></section>

<section class="section ivory"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">What installers value</div><h2 class="h2">Three things every workshop asks for.</h2></div></div>
  <div class="rev-grid reveal">{''.join(f'<div class="rev"><div class="stars">{ICON["check"]}</div><p>{esc(t)}</p><small>{esc(n)}</small></div>' for t,n in reviews)}</div>
</div></section>

<section class="section white"><div class="wrap">
  <div class="sec-head reveal"><div><div class="eyebrow">FAQ</div><h2 class="h2">Straight answers before you drill.</h2></div></div>
  <div class="reveal">{faq_block([
    {"q":"How big a hole do I need to cut?","a":"Le Mans, Le Mans LL and Round rooftop ventilators need Ø 230 mm. Turbo II needs Ø 128 mm. Winglet and Turbo III need Ø 80 mm. Floor ventilators are Ø 129 mm or Ø 80 mm. Every product page has the drawing."},
    {"q":"12V or 24V?","a":"Cars, vans, campers and trailers towed by them are 12V. Trucks, coaches, buses and most horse trucks on a truck chassis are 24V. Roof hatches and the control unit are 24V; for 12V vehicles we supply a converter."},
    {"q":"Do I need a switch and a speed controller?","a":"Electric roof fans need a 3-way switch to select blow / off / suck. The Speedcontrol is optional but recommended: it lets the fan run quietly at reduced speed and draws no current at zero."},
    {"q":"Can I close the vent in winter?","a":"Yes. Choose a closable interior valve: V12 (manual or electric), Flower Power or the rotating valve. The honeycomb grille is fixed and cannot be closed."},
    {"q":"How fast do you ship?","a":("During the holiday break we ship again from Monday 4 January, so orders in the Netherlands and Belgium arrive on 5 January. Outside the holidays: orders" if HOLIDAY else "Orders") + " placed before 15:00 CET Monday to Wednesday, or before 12:00 on Thursday, ship the same day from our warehouse in the Netherlands. Orders after Thursday 12:00 ship on Monday. Shipping starts at €9.50 in the Netherlands. One roof hatch ships for a flat €29 to every EU country."},
    {"q":"Do you offer trade pricing?","a":"Yes. Bodybuilders, converters, fleets and dealers can request a trade account for volume pricing and ex-VAT invoicing."},
  ])}</div>
</div></section>
{newsletter()}
'''
    h += footer(0)
    return h

def light_guide():
    """Link to the guide about ceiling lights; German and French have it only when that guide is translated."""
    s = '12v-24v-led-ceiling-light-for-campers-buses-and-ambulances'
    if LANG in talen.NEW and not talen.exists(LANG, f'blog/{s}.html'): return ''
    return f' <a href="blog/{"12v-24v-led-plafondlamp-voor-camper-bus-en-ambulance" if LANG == "nl" else s}.html" data-umami-event="verlichting-klik" data-umami-event-plek="gids" style="color:var(--gold);text-decoration:underline">Which ceiling light fits?</a>'

def page_shop():
    h = head('Shop all vehicle ventilation products · Pegasus Depot', 'All rooftop ventilators, interior valves, switches, roof hatches, floor vents and LED lighting. Filter by category, vehicle type and voltage.', 0, P['le-mans']['images'][2], 'shop.html')
    h += header(0)
    cat_f = ''.join(f'<label><input type="checkbox" data-f="cat:{c["id"]}"> {esc(c["name"])}</label>' for c in CATS)
    veh_f = ''.join(f'<label><input type="checkbox" data-f="veh:{v["id"]}"> {esc(v["nav"])}</label>' for v in VEHICLES)
    volt_f = ''.join(f'<label><input type="checkbox" data-f="volt:{x}"> {x}</label>' for x in ['12V', '24V', 'Motorless', 'No power'])
    h += f'''
<section class="page-hero" style="min-height:360px"><img class="bg" src="{scene(P['le-mans']['images'][4],1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Shop</span></div><div class="eyebrow">All products</div><h1 class="h1">The complete range, <em class="serif" style="color:var(--gold-2);font-style:italic;font-weight:400">in stock.</em></h1><p class="lead">{len(PRODUCTS)} products across {len(CATS)} categories. Filter by what you drive and what voltage you run.</p></div></section>
<section class="section--tight ivory"><div class="wrap shop" data-shop>
  <aside class="filters">
    <div><h5>Search</h5><input id="shop-q" type="search" aria-label="Filter products" placeholder="Name or article number" style="width:100%;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font:inherit;background:#fff"></div>
    <div><h5>Category</h5>{cat_f}</div>
    <div><h5>Vehicle</h5>{veh_f}</div>
    <div><h5>{'Power supply' if LANG in talen.NEW else 'Power'}</h5>{volt_f}</div>
    <div class="filter-actions"><button class="btn btn-ghost btn-sm" id="clear-f">Clear filters</button><button class="btn btn-dark btn-sm mob-filter" id="apply-f">Show results</button></div>
  </aside>
  <div>
    <div class="shop-top"><div><span id="shop-count" style="font-weight:700"></span> <span class="muted">· prices incl. 21% VAT, ex VAT shown underneath</span></div><div style="display:flex;gap:10px"><button class="btn btn-ghost btn-sm mob-filter" id="mob-filter">Filters</button><select id="sort" aria-label="Sort products"><option value="featured">Sort: Featured</option><option value="price-asc">Price: low to high</option><option value="price-desc">Price: high to low</option><option value="name">Name A to Z</option></select></div></div>
    <p class="light-line" style="font-size:14px;color:var(--text-2);margin:0 2px 16px;line-height:1.6"><b>Also lighting for your vehicle</b> <a href="?cat=lighting" data-umami-event="verlichting-klik" data-umami-event-plek="shop" style="color:var(--gold);text-decoration:underline">LED dome lights, reading lights and rock lights, 12V and 24V</a>.{light_guide()}</p>
    {hub.shop_line()}
    <div class="grid grid-3" id="shop-grid">{''.join(card(p) for p in sorted(PRODUCTS, key=lambda p: {'turbo-iii': 0, 'le-mans': 1}.get(p['id'], 2)))}</div>
  </div>
</div></section>
{newsletter()}'''
    h += footer(0)
    return h

def page_bundles():
    h = head('Kits & bundles · save up to 12% · Pegasus Depot', 'Complete ventilation kits: roof fan + switch + valve + filter, pre-matched and discounted. For vans, campers, horse trailers, buses and ambulances.', 0, B['le-mans-complete-kit']['scene'], 'bundles.html')
    h += header(0)
    h += f'''
<section class="page-hero"><img class="bg" src="{scene(B['le-mans-complete-kit']['scene'],1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Kits &amp; bundles</span></div><div class="eyebrow">Kits &amp; bundles</div><h1 class="h1">Everything in one box, <em class="serif" style="color:var(--gold-2);font-style:italic;font-weight:400">8 to 12% cheaper.</em></h1><p class="lead">We pre-match fan, switch, valve, filter and floor vent so nothing is missing when the hole saw comes out. Choose your voltage and colours on each kit page.</p></div></section>
<section class="section dark-2"><div class="wrap"><div class="grid grid-3">{''.join(bundle_card(b) for b in BUNDLES)}</div></div></section>
<section class="section ivory"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">How kits work</div><h2 class="h2">Pick the kit, pick the options, done.</h2></div></div>
<div class="pain-grid"><div class="pain"><div class="num">01</div><b>Pre-matched by engineers</b><p>Every kit combines parts that share the same cut-out, voltage and connectors. No surprises on the roof.</p></div><div class="pain"><div class="num">02</div><b>Choose colour and voltage</b><p>Select 12V or 24V, white or black covers and the interior valve colour on the kit page. The price updates live.</p></div><div class="pain"><div class="num">03</div><b>One parcel, one invoice</b><p>Your order ships from the Netherlands as a single consignment. Trade customers get the bundle price on top of their account terms.</p></div></div></div></section>
{newsletter()}'''
    h += footer(0)
    return h

def page_product(p):
    depth = 1; r = rel(depth)
    _sq = hub.ship_faq(p)
    if _sq: p = {**p, 'faq': (p.get('faq') or []) + [_sq]}
    c = CAT[p['category']]
    pf = price_from(p)
    first = next((v for v in p['variants'] if v.get('price') is not None), p['variants'][0])
    opt_names = list((p['variants'][0].get('options') or {}).keys())
    gal = []
    for img in p['images']:
        sc = is_scene(img)
        gal.append((scene(img, 1400) if sc else sq(img, 1400), sc, scene(img, 240) if sc else sq(img, 240)))
    if p.get('drawing'):
        gal.append((opt(p['drawing'], 1400), False, opt(p['drawing'], 240)))
    g0 = variant_image_index(p, p['variants'][0]) or 0  # start on the photo of the preselected variant
    thumbs = ''.join(f'<button class="{"on" if i==g0 else ""}" data-src="{r}{src}" {"data-scene=1" if sc else ""} aria-label="Image {i+1}"><img src="{r}{small}" alt="{esc(p["name"])} {i+1}" class="{"scene" if sc else ""}" loading="lazy"></button>' for i, (src, sc, small) in enumerate(gal))
    gal = [(src, sc) for src, sc, _ in gal]
    badges = ''.join(f'<span class="badge {"gold" if b in ("Bestseller","New","Nieuw","Neu","Meilleure vente","Nouveau") else ""}">{esc(b)}</span>' for b in p.get('badges', []))
    opts_html = ''
    for k in opt_names:
        opts_html += f'<div class="opt-group"><h6>{esc(k)} <span data-opt-label="{esc(k)}"></span></h6><div class="opts" data-opt="{esc(k)}"></div></div>'
    addon_ids = [a for a in p.get('addons', []) if a in P and not P[a].get('quote_only')][:6]
    addons = ''
    # add-on groups: one row per group with picture tiles for every product in it, then variant chips (rendered by site.js)
    def addon_group(pid):
        if P[pid]['category'] == 'interior-valves': return ('interior', 'Interior valve or grille', 'Choose your interior finish', [x['id'] for x in PRODUCTS if x['category'] == 'interior-valves' and not x.get('quote_only') and (p['id'] in x.get('fits', []) or x['id'] == pid)])
        if pid.startswith('switch-'): return ('switch', 'Switch', 'Choose your switch', [x['id'] for x in PRODUCTS if x['id'].startswith('switch-') and not x.get('quote_only') and (p['id'] in x.get('fits', []) or x['id'] == pid)])
        if pid.startswith('floor-ventilator-'): return ('floor', 'Floor inlet', 'Choose your floor inlet', [x['id'] for x in PRODUCTS if x['id'].startswith('floor-ventilator-') and not x.get('quote_only')])
        return None
    seen_groups = set()
    for a in addon_ids:
        ap = P[a]; priced = [v for v in ap['variants'] if v.get('price') is not None and in_stock(v)]
        if not priced: continue
        av = priced[0]
        grp = addon_group(a)
        if grp and grp[0] in seen_groups: continue
        if grp and len([a] + [m for m in grp[3] if m != a]) == 1 and len(priced) == 1: seen_groups.add(grp[0]); grp = None
        uid = f'ad-{ap["id"]}'
        checked = ''
        if grp:
            seen_groups.add(grp[0])
            members = [a] + [m for m in grp[3] if m != a]
            groups_html = ''; tiles = ''
            title = grp[1] if len(members) > 1 else ap['short_name']
            caption = f'{grp[2]} · {len(members)} products' if len(members) > 1 else 'Choose your colour or version'
            for m in members:
                mp = P[m]; mv = [v for v in mp['variants'] if v.get('price') is not None and in_stock(v)]
                if not mv: continue
                groups_html += f'<optgroup label="{esc(mp["short_name"])}">' + ''.join(f'<option value="{v["sku"]}"{" selected" if v is av else ""}>{esc(v["label"])} · {money(v["price"])}</option>' for v in mv) + '</optgroup>'
                tiles += f'<button type="button" class="tile{" on" if m == a else ""}" data-pid="{m}"><img src="{r}{sq(mp["images"][0],200)}" alt="{esc(mp["name"])}"><span>{esc(mp["short_name"])}</span><em>{"from " if len(mv) > 1 else ""}{money(min(v["price"] for v in mv))}</em></button>'
            addons += f'<div class="addon addon-group"><input type="checkbox" id="{uid}" data-sku="{av["sku"]}" data-price="{av["price"]}" data-product="{ap["id"]}"{checked}><label class="addon-main" for="{uid}"><img src="{r}{sq(ap["images"][0],200)}" data-pid="{ap["id"]}" alt="{esc(ap["name"])}"><div><b class="addon-title">{esc(title)}</b><span class="addon-sub">{esc(ap["short_name"])}{" · " + esc(av["label"]) if av["label"] != ap["short_name"] else ""} · {av["sku"]}</span></div><span class="p">+ {money(av["price"])}</span></label><div class="addon-pick"><div class="addon-cap">{esc(caption)}</div><div class="addon-tiles">{tiles if len(members) > 1 else ""}</div><div class="addon-vars"></div></div><select class="addon-var" data-user="0" hidden aria-hidden="true" tabindex="-1">{groups_html}</select></div>'
        else:
            sel = ''
            if len(priced) > 1:
                sel = f'<select class="addon-var" data-user="0" aria-label="Choose option for {esc(ap["short_name"])}">' + ''.join(f'<option value="{v["sku"]}"{" selected" if v is av else ""}>{esc(v["label"])} · {money(v["price"])}</option>' for v in priced) + '</select>'
            addons += f'<div class="addon"><input type="checkbox" id="{uid}" data-sku="{av["sku"]}" data-price="{av["price"]}" data-product="{ap["id"]}"{checked}><label class="addon-main" for="{uid}"><img src="{r}{sq(ap["images"][0],200)}" data-pid="{ap["id"]}" alt="{esc(ap["name"])}"><div><b class="addon-title">{esc(ap["short_name"])}</b><span class="addon-sub">{esc(av["label"])} · {av["sku"]}</span></div><span class="p">+ {money(av["price"])}</span></label>{sel}</div>'
    in_bundles = [b for b in BUNDLES if any(it['product'] == p['id'] for it in b['items'])]
    upsell = ''
    if in_bundles:
        b = in_bundles[0]; full, price = bundle_calc(b)
        upsell = f'<div class="upsell"><h6>Complete the set and save {int(b["discount"]*100)}%</h6><div class="up-row"><img src="{r}{sq(b["images"][0],200)}" alt=""><div><b>{esc(b["name"])}</b><span>{esc(b["tagline"])} <b style="display:inline;color:var(--gold-deep)">{money(ex_of(price))} ex VAT</b> <s class="muted">{money(ex_of(full))}</s> <span class="muted">({money(price)} incl.)</span></span></div><a class="btn btn-dark btn-sm" href="{r}bundles/{b["id"]}.html">View kit</a></div></div>'
    specs = ''.join(f'<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>' for k, v in (p.get('specs') or {}).items())
    variants_table = '<table class="spec-table"><thead><tr><th>Article no.</th><th>Variant</th><th>Price incl. 21% VAT</th><th>Ex VAT</th></tr></thead><tbody>' + ''.join(f'<tr><td style="font-weight:700;color:var(--text)">{v["sku"]}</td><td>{esc(v["label"])}{"" if in_stock(v) else "<br><small>Temporarily unavailable</small>"}</td><td><b>{money(v["price"]) if v.get("price") is not None else "On request"}</b></td><td>{money(ex_price(v)) if v.get("price") is not None else "On request"}</td></tr>' for v in p['variants']) + '</tbody></table>'
    dls = ''
    dls += f'<a href="{r}contact.html?datasheet={first["sku"]}">{ICON["doc"]} Request technical datasheet (PDF)</a>'
    if p.get('drawing'): dls += f'<a href="{r}{opt(p["drawing"],2000)}" target="_blank" rel="noopener">{ICON["ruler"]} Dimensional drawing</a>'
    related = [P[a] for a in p.get('accessories', []) if a in P][:4]
    if len(related) < 4:
        related += [x for x in PRODUCTS if x['category'] == p['category'] and x['id'] != p['id'] and x not in related][:4 - len(related)]
    vehicles = [VEH[a] for a in p.get('applications', []) if a in VEH]
    quote = p.get('quote_only')
    ideal = ('<div class="pill-row" style="margin-top:10px"><span class="muted" style="font-size:13px;align-self:center">Ideal for:</span>' + ''.join(f'<a class="pill" href="{r}vehicles/{v["id"]}.html">{esc(v["nav"])}</a>' for v in vehicles) + '</div>') if vehicles else ''
    buy_btn = (f'<a class="btn btn-gold btn-lg" href="{r}contact.html?product={p["id"]}">Request a quote {ICON["arrow"]}</a>' if quote
               else f'<button class="btn btn-gold btn-lg" id="add-btn">Add to cart {ICON["bag"]}</button>')
    addons_html = f'<div class="addons"><h6 class="eyebrow" style="margin-bottom:4px">Frequently added</h6>{addons}<div style="display:flex;justify-content:space-between;font-size:13px;color:var(--text-2);padding:4px 2px"><span>Total with selected add-ons, incl. VAT</span><b id="addon-total"></b></div><div id="addon-kit-hint" style="font-size:12.5px;color:var(--text-2);padding:2px;display:none"></div></div>' if addons and not quote else ''
    unit_html = hub.unit_choice(p, r) if p['id'].startswith('roof-hatch-electric') and not quote else ''
    if unit_html: addons_html = ''
    drawing_html = f'<div class="drawing-box"><img src="{r}{opt(p["drawing"],1400)}" alt="Dimensional drawing {esc(p["name"])}" loading="lazy"></div>' if p.get('drawing') else ''
    faq_tab_btn = '<button data-tab="t-faq">FAQ</button>' if p.get('faq') else ''
    faq_tab = f'<div class="tab-panel" id="t-faq">{faq_block(p["faq"])}</div>' if p.get('faq') else ''
    kits_html = ('<section class="section dark-2"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Kits with this product</div><h2 class="h2">Save up to ' + str(round(max(x['discount'] for x in in_bundles[:3]) * 100)) + '% in a kit.</h2></div></div><div class="grid grid-3">' + ''.join(bundle_card(b, depth) for b in in_bundles[:3]) + '</div></div></section>') if in_bundles else ''
    qty_html = '' if quote else '<div class="qty"><button id="qty-minus" aria-label="Less">−</button><input id="qty" value="1" inputmode="numeric"><button id="qty-plus" aria-label="More">+</button></div>'
    out_html = f'<div class="out-note" id="out-note" hidden><p><b>Temporarily unavailable.</b> Ask us when this version is available again.</p><a class="btn btn-dark" id="out-link" href="{r}contact.html?levertijd={first["sku"]}">Ask for the delivery time</a></div>'
    sticky_btn = f'<a class="btn btn-gold" href="{r}contact.html">Request a quote</a>' if quote else '<button class="btn btn-gold" id="sticky-add">Add to cart</button>'
    oversize = p['category'] in BRAND['shipping'].get('oversize_categories', [])
    _zp = {z['id']: z['price'] for z in _zones}
    _dl = 'style="color:var(--gold-deep);text-decoration:underline"'
    _rates = ' · '.join(f'<span>{lbl}</span> {money(_zp[zid])}' for zid, lbl in (('nl', 'Netherlands'), ('be', 'Belgium'), ('eu1', 'DE, FR, AT, LU, DK'), ('eu', 'Rest of EU')) if _zp.get(zid) is not None)
    _over = money(BRAND['shipping']['oversize_price'])
    ship_line = ('<p class="ship-line" style="font-size:13px;color:var(--text-2);margin:10px 2px 0;line-height:1.6"><b>Shipping</b>: '
                 + (f'<span>one roof hatch</span> <b>{_over}</b> <span>to every EU country.</span> <span>Other products in the same order add the normal rate once:</span> {_rates}. <span>Two hatches: you see the exact amount in the next step. Three or more: pallet quote.</span>' if oversize
                    else f'{_rates} · <span>outside the EU on quote</span>')
                 + f' <a href="{r}shipping-returns.html" {_dl}>Cost and delivery time per country</a><br>'
                 + hol('Order before 15:00 CET Monday to Wednesday or before 12:00 on Thursday: ships the same day, Netherlands and Belgium next working day. Ordered after Thursday 12:00? It ships on Monday and arrives on Tuesday.',
                       'Holiday break: you can still order. We ship again from Monday 4 January: delivery in the Netherlands and Belgium on 5 January, in other EU countries 2 to 5 working days after dispatch.') + '</p>')
    biz_line = f'<p class="biz-line" style="font-size:13px;color:var(--text-2);margin:8px 2px 0;line-height:1.6"><b>Ordering for a business or 10+ units?</b> <a href="{r}trade.html#trade-form" data-umami-event="zakelijk-pdp" style="color:var(--gold);text-decoration:underline">Request a proforma invoice</a> in your company name.</p>'
    bol_line = (f'<p class="bol-line" style="font-size:13px;color:var(--text-2);margin:6px 2px 0;line-height:1.6"><b>Prefer to order via bol.com?</b> <a href="{p["bol_url"]}" target="_blank" rel="noopener" data-umami-event="bol-alternatief-klik" data-umami-event-product="{p["id"]}" style="color:var(--gold);text-decoration:underline">The {esc(p["short_name"])} is also in our own bol.com store</a>.</p>') if p.get('bol_url') and LANG == 'nl' else ''
    parts_line = (f'<p class="parts-line" style="font-size:13px;color:var(--text-2);margin:8px 2px 0;line-height:1.6"><b>Need a part for your Le Mans?</b> '
                  + ' · '.join(f'<a href="{r}{href}" data-umami-event="onderdeel-klik" data-umami-event-onderdeel="{oid}" style="color:var(--gold);text-decoration:underline">{lbl}</a>' for oid, href, lbl in (
                      ('v12-valve', 'products/v12-valve.html', 'Interior valve V12'), ('switch-fan', 'products/switch-fan.html', 'Fan switch'), ('speedcontrol', 'products/speedcontrol.html', 'Speed controller'), ('seal-foam', 'products/seal-foam.html', 'Seal foam strip'),
                      ('reparatiegids', 'blog/' + ('12v-dakventilator-werkt-niet-repareren-of-vervangen' if LANG == 'nl' else '12v-roof-fan-not-working-repair-or-replace') + '.html', 'Fan not working? Read the guide'), ('onderdelenpagina', hub.url(hub.PARTS), 'All parts by article number')))
                  + '</p>') if p['id'] == 'le-mans' else ''
    _pf0 = price_from(p)
    vat_txt = ('<b id="pdp-ex">' + money(ex_from(p)) + '</b> ex VAT · ' if _pf0 is not None else '') + ('shipping ' + money(BRAND['shipping']['oversize_price']) + ' for one hatch, to every EU country' if oversize else 'shipping from €9.50 · ex-VAT invoicing for trade accounts')
    rating_txt = ('EMC test report available · ' if p.get('emc_report') else ('Dimensional drawing on this page · ' if p.get('drawing') else '')) + '2-year warranty · 30-day returns'
    if {'New', 'Nieuw', 'Neu', 'Nouveau'} & set(p.get('badges', [])): rating_txt = 'New in the range · 2-year warranty · 30-day returns'
    elif p['category'] == 'indoor-climate': rating_txt = 'Indoor climate · 2-year warranty · 30-day returns'
    _pv = [v for v in p['variants'] if v.get('price') is not None]
    _pm = (f'<meta property="product:price:amount" content="{_pv[0]["price"]:.2f}"><meta property="product:price:currency" content="EUR">' if _pv else '') + f'<meta property="og:image:alt" content="{esc(p["name"])}">'
    h = head(f'{p.get("meta_title") or p["name"]} · Pegasus Depot', p.get('meta') or p['summary'], depth, p['images'][0], f'products/{p["id"]}.html', og_type='product', extra_meta=_pm)
    h += product_ld(p)
    h += header(depth)
    h += f'''
<div class="wrap"><div class="crumbs light-crumbs"><a href="/{PREFIX}">Home</a> / <a href="{r}shop.html">Shop</a> / <a href="{r}shop.html?cat={c['id']}">{esc(c['name'])}</a> / <span>{esc(p['short_name'])}</span></div></div>
<section class="wrap pdp" data-pdp="{p['id']}">
  <div class="gallery"><div class="gallery-main"><div class="badge-wrap">{badges}</div><img id="gallery-img" src="{r}{gal[g0][0]}" alt="{esc(p['name'])}" class="{'scene' if gal[g0][1] else ''}"></div><p class="photo-note" id="photo-note" hidden>This photo shows another colour or version of the same product.</p><div class="thumbs">{thumbs}</div></div>
  <div class="buy">
    <div class="eyebrow">{esc(c['name'])}</div>
    <h1 class="h1">{esc(p['name'])}</h1>
    <p class="tagline">{esc(p['tagline'])}</p>
    <div class="buy-price"><span class="now" id="pdp-price">{money(pf) if pf is not None else 'On request'}</span><span class="ex-lbl">{"incl. 21% VAT" if pf is not None else ""}</span></div>
    <div class="vat">{'Price on request, configured per application.' if quote else vat_txt}</div>
    <div class="rating">{ICON['shield']}<span>{rating_txt}</span></div>
    <div class="sku" id="pdp-sku">Article no. {first['sku']}</div>
    {opts_html}
    {'<p class="motorless-note" id="motorless-note" hidden><b>This version has no motor.</b> It is a passive vent opening without powered airflow. Choose ' + ('12V' if p['id'] == 'winglet' else '12V or 24V') + ' if you want the fan to extract air.</p>' if any(v.get('motorless') for v in p['variants']) else ''}
    {unit_html}
    <div class="buy-row">{qty_html}{buy_btn}</div>
    {'' if quote else out_html}
    {talen.market_note(p, r)}{'' if quote else ship_line + hub.product_line(p, r)}
    {'' if quote else biz_line + bol_line + parts_line}
    {upsell}
    {addons_html}
    <ul class="buy-meta"><li>{ICON['truck']}<span>{hol('<b>Ships within 24h</b> from stock in the Netherlands', '<b>From stock in the Netherlands</b>, we ship again from 4 January')}</span></li><li>{ICON['shield']}<span><b>2-year warranty</b> and 30-day returns on unused items</span></li><li>{ICON['chat']}<span><b>Installation advice</b> by email, within one working day</span></li></ul>
    <p style="margin-top:18px;font-size:15px;color:var(--text-2);line-height:1.65">{esc(p['summary'])}</p>
    <p class="seller-line" style="margin-top:14px;font-size:12.5px;color:var(--text-3);line-height:1.6"><span>Sold by</span> {esc(BRAND['legal']['name'])}, {esc(BRAND['legal']['address'])}, {esc(BRAND['email'])}. <span id="seller-sku">Article no. {first['sku']}</span></p>
  </div>
</section>
<div class="wrap"><div class="tabs">
  <div class="tab-nav"><button class="on" data-tab="t-desc">Description</button><button data-tab="t-spec">Specifications</button><button data-tab="t-var">Variants &amp; article numbers</button><button data-tab="t-dl">Downloads &amp; drawing</button>{faq_tab_btn}</div>
  <div class="tab-panel on" id="t-desc">{''.join(f'<p>{esc(x)}</p>' for x in p['description'])}<h4 class="h4" style="margin:18px 0 10px">Key features</h4><ul class="feat">{''.join(f'<li>{esc(f)}</li>' for f in p['features'])}</ul>{ideal}</div>
  <div class="tab-panel" id="t-spec"><table class="spec-table">{specs}</table></div>
  <div class="tab-panel" id="t-var">{variants_table}</div>
  <div class="tab-panel" id="t-dl"><div class="dl">{dls}</div>{drawing_html}</div>
  {faq_tab}
</div></div>
<section class="section ivory"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Complete the system</div><h2 class="h2">Goes well with the <span class="nw">{esc(p['short_name'])}.</span></h2></div><a class="link" href="{r}shop.html">Shop all {ICON['arrow']}</a></div><div class="grid">{''.join(card(x, depth) for x in related)}</div></div></section>
{kits_html}
{newsletter(depth)}
<div class="sticky-buy"><div class="price" id="sticky-price">{money(pf) if pf is not None else 'Quote'}{'<small> incl. VAT</small>' if pf is not None else ''}</div>{sticky_btn}</div>
'''
    h += footer(depth)
    return h

def page_bundle(b):
    depth = 1; r = rel(depth)
    full, price = bundle_calc(b)
    items = ''
    for i, it in enumerate(b['items']):
        p = P[it['product']]
        sku = it.get('sku') or it['choices'][0]
        v = SKU[sku][1]
        opts = '<div class="b-opts"></div>' if it.get('choices') else f'<div class="qtyb">{esc(v["label"])}</div>'
        vg = f'<span class="qtyb">{esc(it.get("variant_group",""))}</span>' if it.get('variant_group') else ''
        items += f'<div class="b-item" data-bitem="{i}"><img src="{r}{sq(p["images"][0],200)}" alt=""><div><b>{it["qty"]}× {esc(p["name"])}</b>{vg}{opts}<a class="link" style="font-size:12px;margin-top:8px" href="{r}products/{p["id"]}.html">Product details {ICON["arrow"]}</a></div><div class="b-price"></div></div>'
    gal = [(scene(b['scene'], 1400), True, scene(b['scene'], 240))] + [(sq(i, 1200), False, sq(i, 240)) for i in b['images']]
    thumbs = ''.join(f'<button class="{"on" if i==0 else ""}" data-src="{r}{src}" {"data-scene=1" if sc else ""} aria-label="Image {i+1}"><img src="{r}{small}" alt="" class="{"scene" if sc else ""}" loading="lazy"></button>' for i, (src, sc, small) in enumerate(gal))
    gal = [(src, sc) for src, sc, _ in gal]
    included = ''.join(f'<li>{ICON["check"]}<div><b>{it["qty"]}× {esc(P[it["product"]]["name"])}</b>{esc(P[it["product"]]["tagline"])}</div></li>' for it in b['items'])
    vehicles = [VEH[a] for a in b.get('for', []) if a in VEH]
    other = sorted([x for x in BUNDLES if x['id'] != b['id'] and set(x.get('for', [])) & set(b.get('for', []))], key=lambda x: -len(set(x.get('for', [])) & set(b.get('for', []))))[:3] or [x for x in BUNDLES if x['id'] != b['id']][:3]
    ideal = ('<div class="pill-row" style="margin-top:10px"><span class="muted" style="font-size:13px;align-self:center">Ideal for:</span>' + ''.join(f'<a class="pill" href="{r}vehicles/{v["id"]}.html">{esc(v["nav"])}</a>' for v in vehicles) + '</div>') if vehicles else ''
    h = head(f'{b["name"]} · save {int(b["discount"]*100)}% · Pegasus Depot', b['summary'], depth, b['scene'], f'bundles/{b["id"]}.html', og_type='product', extra_meta=f'<meta property="product:price:amount" content="{bundle_calc(b)[1]:.2f}"><meta property="product:price:currency" content="EUR"><meta property="og:image:alt" content="{esc(b["name"])}">')
    h += jsonld({"@context": "https://schema.org", "@type": "Product", "name": b['name'], "description": b['summary'], "brand": {"@type": "Brand", "name": "Pegasus Depot"}, "image": [f"{SITE_URL}/{scene(b['scene'], 1400)}"], "url": f"{SITE_URL}/bundles/{b['id']}.html", "offers": {"@type": "Offer", "price": f"{price:.2f}", "priceCurrency": "EUR", "availability": "https://schema.org/InStock", "url": f"{SITE_URL}/bundles/{b['id']}.html"}})
    h += header(depth)
    h += f'''
<div class="wrap"><div class="crumbs light-crumbs"><a href="/{PREFIX}">Home</a> /  / <span>{esc(b['name'])}</span></div></div>
<section class="wrap pdp" data-bundle="{b['id']}">
  <div class="gallery"><div class="gallery-main"><div class="badge-wrap">{''.join(f'<span class="badge gold">{esc(x)}</span>' for x in b.get('badges',[]))}</div><img id="gallery-img" class="scene" src="{r}{gal[0][0]}" alt="{esc(b['name'])}"></div><div class="thumbs">{thumbs}</div></div>
  <div class="buy">
    <div class="eyebrow">Complete kit · {len(b['items'])} components</div>
    <h1 class="h1">{esc(b['name'])}</h1>
    <p class="tagline">{esc(b['tagline'])}</p>
    <p style="margin-top:16px;font-size:15.5px;color:var(--text-2);line-height:1.65">{esc(b['summary'])}</p>
    <h6 class="eyebrow" style="margin-top:26px">Configure your kit</h6>
    <div class="bundle-items">{items}</div>
    <div class="b-total"><div><div class="lbl">Kit price ex VAT</div><div class="sum"><span class="was" id="b-full">{money(ex_of(full))}</span><span id="b-price">{money(ex_of(price))}</span></div><div class="lbl" id="b-incl">{money(price)} incl. 21% VAT</div><div class="saving" id="b-save"></div></div><button class="btn btn-gold btn-lg" id="add-btn">Add kit to cart {ICON['bag']}</button></div>
    <ul class="buy-meta"><li>{ICON['truck']}<span><b>Ships within 24h</b> as one parcel, from stock in the Netherlands</span></li><li>{ICON['shield']}<span><b>2-year warranty</b> on every component</span></li><li>{ICON['chat']}<span><b>Installation advice</b> included: email our specialists</span></li></ul>
  </div>
</section>
<div class="wrap"><div class="tabs">
  <div class="tab-nav"><button class="on" data-tab="t-desc">Why this kit</button><button data-tab="t-inc">What's included</button></div>
  <div class="tab-panel on" id="t-desc">{''.join(f'<p>{esc(x)}</p>' for x in b['description'])}{ideal}</div>
  <div class="tab-panel" id="t-inc"><ul class="checks">{included}</ul></div>
</div></div>
<section class="section dark-2"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">More kits</div><h2 class="h2">Other kits for the same job.</h2></div><a class="link" href="{r}shop.html">All kits {ICON['arrow']}</a></div><div class="grid grid-3">{''.join(bundle_card(x, depth) for x in other)}</div></div></section>
{newsletter(depth)}
<div class="sticky-buy"><div class="price" id="sticky-price">{money(ex_of(price))}<small> ex VAT</small></div><button class="btn btn-gold" id="sticky-add">Add kit to cart</button></div>
'''
    h += footer(depth)
    return h

def page_vehicle(v):
    depth = 1; r = rel(depth)
    prods = [P[i] for i in v['products'] if i in P]; nav_l = v.get('nav_in_zin') or v['nav'].lower()  # German nouns keep their capital
    bundles = [B[i] for i in v['bundles'] if i in B]
    faq_html = ('<section class="section white"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">FAQ</div><h2 class="h2">Questions about ' + esc(nav_l) + '.</h2></div></div>' + faq_block(v['faq']) + '</div></section>') if v.get('faq') else ''
    h = head(f'Ventilation for {v["name"]} · Pegasus Depot', v['intro'], depth, v['hero'], f'vehicles/{v["id"]}.html')
    h += header(depth)
    h += f'''
<section class="page-hero"><img class="bg" src="{r}{scene(v['hero'],1800)}" alt="{esc(v['name'])}"><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Shop by vehicle</span> / <span>{esc(v['name'])}</span></div><div class="eyebrow">{esc(v['eyebrow'])}</div><h1 class="h1">{nb(esc(v['headline']))}</h1><p class="lead">{esc(v['intro'])}</p><div class="hero-cta"><a class="btn btn-gold" href="#products">Recommended products {ICON['arrow']}</a><a class="btn btn-ghost" href="#products">All products for {esc(nav_l)}</a></div></div></section>
<section class="section ivory"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">The challenge</div><h2 class="h2">What goes wrong without proper airflow.</h2></div></div>
<div class="pain-grid">{''.join(f'<div class="pain"><div class="num">0{i+1}</div><b>{esc(x["title"])}</b><p>{esc(x["text"])}</p></div>' for i,x in enumerate(v['pains']))}</div></div></section>
<section class="section ivory" id="products"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Products</div><h2 class="h2">Everything we recommend for {esc(nav_l)}.</h2></div><a class="link" href="{r}shop.html?veh={v['id']}">Filter the shop {ICON['arrow']}</a></div><div class="grid">{''.join(card(p, depth) for p in prods)}</div>{('<div style="margin-top:34px">' + hub.hatch_band('voertuig-' + v['id'], r) + '</div>') if 'roof-hatch-manual-large' in v['products'] or v['id'] == 'ambulance-emergency' else ''}</div></section>
{faq_html}
<section class="section ivory-2"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Other vehicles</div><h2 class="h2">Also built for.</h2></div></div><div class="veh-grid">{''.join(vehicle_tile(x, depth) for x in VEHICLES if x['id']!=v['id'])}</div></div></section>
{newsletter(depth)}'''
    h += footer(depth)
    return h

def simple_page(slug, title, desc, body, og=None, noindex=False):
    h = head(f'{title} · Pegasus Depot', desc, 0, og, slug, noindex=noindex)
    h += header(0) + body + footer(0)
    return h

def page_about():
    body = f'''
<section class="page-hero"><img class="bg" src="{scene('assets/media/magazijn-6.webp',1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>About</span></div><div class="eyebrow">About Pegasus Depot</div><h1 class="h1">The ventilation specialist with the stock to prove it.</h1><p class="lead">Pegasus Depot is a Dutch online store for premium vehicle ventilation, roof hatches and interior lighting, based in Veenendaal, the Netherlands. We keep the range in stock in the Netherlands and ship across Europe.</p></div></section>
<section class="section ivory"><div class="wrap"><div class="split"><div><div class="eyebrow">Our story</div><h2 class="h2" style="margin:12px 0 16px">Built for bodybuilders. Now open to everyone.</h2><p class="lead">The ventilators, valves, hatches and lights in this shop have been fitted for years by bus builders, ambulance converters, horsebox manufacturers and van outfitters across Europe, usually through trade channels only. Pegasus Depot opens that same OEM-grade catalogue to every workshop, fleet and owner who wants to order online, at a fair price, from stock.</p>
<ul class="checks"><li>{ICON['check']}<div><b>OEM-grade quality</b>Every product comes from the same production line the vehicle builders rely on.</div></li><li>{ICON['check']}<div><b>Real stock, real speed</b>The range is in stock in the Netherlands. {hol('Order Monday to Wednesday before 15:00 CET, or Thursday before 12:00, and it ships the same day.', 'You can order now, we ship again from Monday 4 January.')}</div></li><li>{ICON['check']}<div><b>Specialists, not call centres</b>Questions about cut-outs, airflow or voltage are answered by people who know the products inside out.</div></li></ul></div>
<div class="story-grid"><img src="{scene('assets/media/Le-Mans-ventilator-2.webp',1200)}" alt="Le Mans ventilators in the warehouse"><img src="{scene('assets/media/magazijn-6.webp',800)}" alt="Assembly of rooftop ventilators"><img src="{scene('assets/media/Magazijn-1.webp',800)}" alt="Stock shelves"></div></div></div></section>
<section class="section dark"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">In numbers</div><h2 class="h2">Small company. Serious footprint.</h2></div></div><div class="hero-stats stats-4"><div class="stat"><b>{len(PRODUCTS)}</b><span>products, {sum(1 for p in PRODUCTS for v in p['variants'] if v.get('price') is not None)} article numbers</span></div><div class="stat"><b>3</b><span>add-on groups on every fan page: switch, valve, floor inlet</span></div><div class="stat"><b>{len(VEHICLES)}</b><span>vehicle types, from campers to coaches</span></div><div class="stat"><b>27</b><span>EU countries you can order from online</span></div></div></div></section>
<section class="section ivory"><div class="wrap"><div class="story-grid"><img src="{scene('assets/media/IMG_010422.webp',1400)}" alt="Warehouse logistics"><img src="{scene('assets/media/magazijn-6.webp',800)}" alt="Stock shelves"><img src="{scene('assets/media/assembly-line.webp',800)}" alt="Assembly of rooftop ventilators"></div></div></section>
<section class="section ivory"><div class="wrap" style="max-width:820px"><div class="eyebrow">Company details</div><h2 class="h2" style="margin:12px 0 16px">Who you are buying from.</h2><div class="info-card"><b>Company</b><span>{esc(BRAND['legal']['name'])}, registered with the Netherlands Chamber of Commerce (KvK {BRAND['legal']['kvk']})</span><b>VAT number</b><span>{esc(BRAND['legal']['vat'])}</span><b>Address</b><span>{esc(BRAND['legal']['address'])}</span><b>Email</b><span>{esc(BRAND['email'])} · Mon to Fri 08:30 to 17:00 CET</span>{('<b>Phone</b><span>' + esc(BRAND['phone']) + '</span>') if BRAND.get('phone') else ''}<b>Payments and returns</b><span>Checkout and payments are processed securely by Shopify. Unused items can be returned within 30 days, see <a href="shipping-returns.html" style="text-decoration:underline">shipping &amp; returns</a> and our <a href="terms.html" style="text-decoration:underline">terms</a>.</span></div></div></section>
{newsletter()}'''
    return simple_page('about.html', 'About us', 'Pegasus Depot is a Dutch online store for OEM-grade vehicle ventilation, roof hatches and LED lighting, based in Veenendaal and shipping across Europe.', body, 'assets/media/le-mans-warehouse.webp')

def page_trade():
    body = f'''
<section class="page-hero"><img class="bg" src="{scene('assets/media/IMG_010422.webp',1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Trade</span></div><div class="eyebrow">Trade &amp; fleet accounts</div><h1 class="h1">Volume pricing for the people who fit it for a living.</h1><p class="lead">Bodybuilders, van converters, horsebox manufacturers, ambulance outfitters, fleet workshops and dealers: open a trade account and buy at trade prices, ex-VAT, with a dedicated contact.</p></div></section>
<section class="section"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Business orders</div><h2 class="h2">Order on proforma, without a trade account.</h2></div></div>
<p class="lead" style="max-width:760px;margin:0 0 22px">Ordering for a company, a fleet or more than a handful of units? You do not have to go through the webshop. Send us what you need and we prepare a proforma invoice in your company name.</p>
<div class="grid grid-3"><div class="info-card"><b>1. Send your list</b><p class="muted" style="margin-top:8px">Products, quantities, company name, VAT number and delivery address. Use the form below or email {esc(BRAND['email'])}.</p></div><div class="info-card"><b>2. Receive your proforma</b><p class="muted" style="margin-top:8px">Within one working day: a proforma invoice in your company name, prices ex VAT and shipping included.</p></div><div class="info-card"><b>3. Pay and we ship</b><p class="muted" style="margin-top:8px">{hol('Once paid, your order ships from stock in the Netherlands, usually within one working day, with an invoice for your administration.', 'Once paid, your order ships from stock in the Netherlands with an invoice for your administration. During the holiday break we ship again from Monday 4 January.')}</p></div></div>
<p style="margin-top:18px"><a class="btn btn-gold" href="#trade-form" data-umami-event="zakelijk-proforma-knop">Request a proforma {ICON['arrow']}</a></p></div></section>
<section class="section ivory"><div class="wrap contact-grid"><div><div class="eyebrow">What you get</div><h2 class="h2" style="margin:12px 0 18px">Built around your workshop, not our webshop.</h2>
<ul class="checks"><li>{ICON['check']}<div><b>Tiered volume pricing</b>Discounts from the first 10 units, better at 50 and project pricing above.</div></li><li>{ICON['check']}<div><b>Ex-VAT invoicing and 30-day terms</b>For approved EU businesses with a valid VAT number.</div></li><li>{ICON['check']}<div><b>Project support</b>Drawings, EMC reports, cut-out templates and airflow advice for new vehicle designs.</div></li><li>{ICON['check']}<div><b>Custom colours and OEM options</b>Grilles and valves in your fleet colour and motorless versions, available on request for larger programmes.</div></li><li>{ICON['check']}<div><b>Call-off stock</b>Reserve quantities for a build programme and call them off as you need them.</div></li></ul></div>
<div class="info-card" id="trade-form">{form_open('Trade account or proforma request')}<div class="field"><label>What do you need?</label><select name="request"><option>Proforma for an order</option><option>Trade account</option><option>Quote for a project</option></select></div><div class="form-row"><div class="field"><label>Company</label><input name="company" required></div><div class="field"><label>VAT number</label><input name="vat"></div></div><div class="form-row"><div class="field"><label>Name</label><input name="name" required></div><div class="field"><label>Email</label><input type="email" name="email" required></div></div><div class="field"><label>What do you build or run?</label><select name="segment"><option>Van conversions / bodybuilding</option><option>Horseboxes / animal transport</option><option>Buses / coaches</option><option>Ambulances / emergency vehicles</option><option>Campers / leisure</option><option>Marine</option><option>Fleet workshop</option><option>Dealer / reseller</option></select></div><div class="field"><label>Expected annual volume</label><select name="volume"><option>10 to 50 units</option><option>50 to 250 units</option><option>250+ units</option></select></div><div class="field"><label>Message</label><textarea name="message" rows="4" placeholder="Which products, which vehicles, which timeline?"></textarea></div><button class="btn btn-gold btn-block" data-umami-event="zakelijk-formulier">Send request {ICON['arrow']}</button><p class="note">We reply within one working day.</p></form></div></div></section>
{newsletter()}'''
    return simple_page('trade.html', 'Trade & fleet accounts', 'Order on proforma, trade pricing, ex-VAT invoicing and project support for bodybuilders, converters, fleets and dealers.', body)

def page_contact():
    body = f'''
<section class="page-hero" style="min-height:340px"><img class="bg" src="{scene('assets/media/Magazijn-1.webp',1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Contact</span></div><div class="eyebrow">Contact</div><h1 class="h1">Talk to an engineer, not a bot.</h1><p class="lead">Cut-out sizes, 12V or 24V, how many fans for a 7-metre body: ask us.</p><p class="muted">{hol('We answer within 24 hours on working days.', 'During the holiday break our answer can take longer.')}</p>{talen.answer_language()}</div></section>
<section class="section ivory"><div class="wrap contact-grid"><div class="info-card">{form_open('Contact form')}<div class="form-row"><div class="field"><label>Name</label><input name="name" required></div><div class="field"><label>Email</label><input type="email" name="email" required></div></div><div class="form-row"><div class="field"><label>Phone</label><input name="phone"></div><div class="field"><label>Vehicle type</label><select name="vehicle">{''.join(f'<option>{esc(v["name"])}</option>' for v in VEHICLES)}<option>Other</option></select></div></div><div class="field"><label>Message</label><textarea name="message" rows="6" placeholder="Tell us about the vehicle, the products you have in mind and any article numbers."></textarea></div><button class="btn btn-gold btn-block">Send message {ICON['arrow']}</button></form></div>
<div style="display:grid;gap:16px"><div class="info-card"><b>Email</b><span>{esc(BRAND['email'])} · Mon to Fri 08:30 to 17:00 CET</span>{('<b>Phone</b><span>' + esc(BRAND['phone']) + '</span>') if BRAND.get('phone') else ''}<b>Address</b><span>{esc(BRAND['legal']['name'])}<br>{esc(BRAND['address'])}<br>KvK {BRAND['legal']['kvk']} · VAT {BRAND['legal']['vat']}</span></div><div class="info-card"><b>Technical documents</b><span>Most product pages carry a dimensional drawing; technical datasheets are sent on request within one working day. Need an EMC test report? Ask us which ones are available for your product.</span></div><div class="info-card"><b>Returns</b><span>Unused items in original packaging can be returned within 30 days. See <a href="shipping-returns.html" style="text-decoration:underline">shipping &amp; returns</a>.</span></div></div></div></section>'''
    return simple_page('contact.html', 'Contact Us: Technical Advice & Quotes', 'Contact Pegasus Depot for technical advice on roof fans, roof hatches and wiring, for quotes and trade accounts. We reply within 24 hours on working days.', body)

DAYS_TXT = {'nl': 'Next working day', 'be': 'Next working day', 'eu1': '2 to 3 working days', 'eu': '3 to 5 working days'}
def eu_countries():
    """(zone, country) for the 27 EU countries the checkout ships to: nearest zones first, the rest alphabetical in the page language."""
    out = []
    for z in _zones:
        cs = [c for c in z['countries'] if c in ISO]
        out += [(z, c) for c in (sorted(cs, key=tr) if z['id'] == 'eu' else cs)]
    return out
NONEU = next(z for z in BRAND['shipping']['zones'] if z.get('price') is None)['countries']

def page_shipping():
    over = money(BRAND['shipping']['oversize_price'])
    rows = ''.join(f'<tr><th>{esc(c)}</th><td>{money(z["price"])}</td><td>{over}</td><td>{DAYS_TXT[z["id"]]}</td></tr>' for z, c in eu_countries())
    notice = hol('', '<p class="note" style="margin:0 0 22px"><b>Holiday break.</b> You can still order. We ship again from Monday 4 January. Delivery in the Netherlands and Belgium is on 5 January; for the other countries, count the delivery time in the table from 4 January.</p>') if HOLIDAY else ''
    body = f'''
<section class="section ivory"><div class="wrap" style="max-width:860px"><div class="crumbs light-crumbs" style="padding:0 0 20px"><a href="/{PREFIX}">Home</a> / <span>Shipping &amp; returns</span></div><div class="eyebrow">Shipping &amp; returns</div><h1 class="h1" style="margin:12px 0 24px">Fast out, easy back.</h1>
{notice}<h2 class="h3">Shipping</h2><p class="lead" style="margin:10px 0 22px">Orders placed before 15:00 CET Monday to Wednesday, or before 12:00 CET on Thursday, ship the same day from our warehouse in the Netherlands. Orders placed after Thursday 12:00 ship on Monday. Netherlands and Belgium: next working day after dispatch, so orders after Thursday 12:00 arrive on Tuesday.</p>
<h2 class="h3" id="countries">Shipping cost and delivery time per country</h2><p class="lead" style="margin:10px 0 16px">You can order and pay online in all 27 EU countries. The rate is per order, not per product.</p>
<div class="table-wrap"><table class="spec-table ship-table" style="margin-bottom:18px"><thead><tr><th>Country</th><th>Per order</th><th>One roof hatch</th><th>Delivery time after dispatch</th></tr></thead><tbody>{rows}</tbody></table></div>
<ul class="post-list" style="margin:0 0 30px;padding-left:20px;line-height:1.8;color:var(--text-2)"><li>A roof hatch together with other products: the hatch rate plus the normal rate for your country, once. Example for Germany: a hatch and a Le Mans ship for €53.50.</li><li>Two roof hatches: you see the exact shipping cost in our secure checkout, before you pay.</li><li>Three or more roof hatches ship on a pallet. You receive a quote before you order.</li></ul>
<h2 class="h3" id="outside-eu">Outside the EU</h2><p class="lead" style="margin:10px 0 14px">United Kingdom, Switzerland, Norway, Iceland, United States, Canada, Australia, New Zealand and other countries: put the products in your cart, choose your country at checkout and leave your details. Within one working day you receive a price by email including shipping. {hol('', 'During the holiday break our answer can take longer.')} <span>You only pay after you have agreed.</span></p><p class="lead" style="margin:0 0 14px">Import duties, local taxes and customs handling are not included in that price. The carrier or customs in your country charges them to you. The prices on this site include 21% Dutch VAT; your quote states whether Dutch VAT applies to your order.</p><p style="margin:0 0 30px"><a class="btn btn-dark btn-sm" href="checkout.html">Go to checkout and choose your country {ICON['arrow']}</a></p>
<h2 class="h3">Returns &amp; warranty</h2><p class="lead" style="margin:10px 0 22px">Unused products in original packaging can be returned within 30 days for a full refund. Under this 30-day scheme, products that have been installed or cut to size cannot be returned unless defective. All products carry a 2-year manufacturer warranty against defects in materials and workmanship. </p>
<p class="lead" style="margin:0 0 22px"><b>Changed your mind?</b> Consumers can always cancel an order within 14 days of delivery, without giving a reason. If a product shows installation marks, a lower amount may be refunded.</p><p class="lead" style="margin:0 0 22px"><a href="{withdraw_page()}" style="text-decoration:underline">Undo my purchase</a></p>
<p class="note">Trade customers: returns and warranty claims are handled through your account contact. Keep the article number and the batch label from the box.</p></div></section>'''
    return simple_page('shipping-returns.html', 'Shipping & returns', 'Shipping cost and delivery time for all 27 EU countries, from €9.50 per order, roof hatches €29. 30-day returns, 2-year warranty, quotes outside the EU.', body)

def page_withdraw():
    """Withdrawal function (herroepingsknop), mandatory for consumer webshops since 19 June 2026: name, e-mail and order number, a separate confirm step and a dated confirmation the customer can save."""
    slug = withdraw_page()
    body = f'''
<section class="section ivory"><div class="wrap" style="max-width:760px"><div class="crumbs light-crumbs" style="padding:0 0 20px"><a href="/{PREFIX}">Home</a> / <span>Undo my purchase</span></div><div class="eyebrow">Right of withdrawal</div><h1 class="h1" style="margin:12px 0 18px">Undo my purchase</h1>
<p class="lead" style="margin-bottom:24px">You bought something as a consumer and want to cancel the order? You can, until 14 days after delivery and without giving a reason. Fill in three fields and confirm.</p>
<noscript><p class="note" style="margin-bottom:20px">This form needs JavaScript. You can also cancel by email: send your name and order number to {esc(BRAND['email'])}.</p></noscript>
<div class="info-card" id="wd"><form id="wd-form" class="form" data-endpoint="{FORM_ENDPOINT_B64}" novalidate><input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off" aria-hidden="true">
<div id="wd-step1"><div class="field"><label>Your name</label><input name="name" autocomplete="name" required maxlength="120"></div><div class="field"><label>Email address</label><input type="email" name="email" autocomplete="email" required maxlength="180"></div><div class="field"><label>Order number</label><input name="order" required maxlength="60" placeholder="#1234"></div><p class="muted" style="font-size:13px;line-height:1.6;margin:-4px 2px 14px">The order number is in the confirmation email of your order. We send our reply to the email address you enter here.</p><p class="form-err" id="wd-err1" role="alert" hidden>Please fill in your name, a valid email address and your order number.</p><button class="btn btn-gold btn-block" type="submit">Continue {ICON['arrow']}</button></div>
<div id="wd-step2" hidden><h2 class="h4" id="wd-h2" tabindex="-1" style="margin-bottom:10px">Check and confirm</h2><p id="wd-text" style="line-height:1.65;margin-bottom:12px">I hereby give notice that I withdraw from my contract of sale for the order below.</p><table class="spec-table" style="margin-bottom:16px"><tr><th>Order number</th><td id="wd-s-order"></td></tr><tr><th>Name</th><td id="wd-s-name"></td></tr><tr><th>Email address</th><td id="wd-s-email"></td></tr></table><p class="form-err" id="wd-err2" role="alert" hidden>Your withdrawal could not be sent and has not been registered yet. Try again, or email your name and order number to {esc(BRAND['email'])}.</p><button class="btn btn-gold btn-block" type="button" id="wd-confirm">Confirm withdrawal</button><button class="btn btn-ghost btn-block" type="button" id="wd-back" style="margin-top:10px">Change details</button></div>
</form>
<div id="wd-done" hidden><h2 class="h4" id="wd-h3" tabindex="-1" style="margin-bottom:10px">We have received your withdrawal</h2><p style="line-height:1.65;margin-bottom:12px">Keep this confirmation. It shows what you sent us and when.</p><table class="spec-table" style="margin-bottom:16px"><tr><th>Received on</th><td id="wd-d-time"></td></tr><tr><th>Order number</th><td id="wd-d-order"></td></tr><tr><th>Name</th><td id="wd-d-name"></td></tr><tr><th>Email address</th><td id="wd-d-email"></td></tr></table><button class="btn btn-dark btn-block" type="button" id="wd-save">Save this confirmation</button></div></div>
<h2 class="h3" style="margin:36px 0 10px">What happens next</h2><ol style="padding-left:20px;line-height:1.8;color:var(--text-2)"><li>Send the products back within 14 days of your withdrawal to: {esc(BRAND['legal']['name'])}, {esc(BRAND['legal']['address'])}. Put your order number in the box.</li><li>Return shipping is at your cost, unless the product is faulty or we sent the wrong one.</li><li>We refund the purchase price and the standard shipping cost within 14 days of your withdrawal, with the payment method you used. We may wait with the refund until we have received the products or your proof of dispatch.</li></ol>
<p class="lead" style="margin:22px 0 10px">Rather use email? Write to {esc(BRAND['email'])} with your name, order number and the sentence that you want to cancel the order. That counts just as much.</p>
<h2 class="h3" style="margin:36px 0 10px" id="model-form">Model withdrawal form</h2><p style="line-height:1.7;color:var(--text-2);margin-bottom:12px">You do not have to use this form. If you prefer paper or email, complete it and send it back only if you want to withdraw from the contract.</p><div class="info-card model-form"><p>To: {esc(BRAND['legal']['name'])}, {esc(BRAND['legal']['address'])}, {esc(BRAND['email'])}</p><p>I hereby give notice that I withdraw from my contract of sale of the following goods:</p><p>Ordered on / received on:</p><p>Name of consumer:</p><p>Address of consumer:</p><p>Signature of consumer (only if this form is sent on paper):</p><p>Date:</p></div>
<p class="note" style="margin-top:22px">Ordered as a business? The legal right of withdrawal is for consumers. You can return unused products in original packaging within 30 days, see <a href="shipping-returns.html" style="text-decoration:underline">shipping &amp; returns</a>.</p></div></section>'''
    return simple_page(slug, 'Undo my purchase', 'Cancel your Pegasus Depot order within 14 days of delivery: fill in your name, email address and order number, confirm and save the dated confirmation.', body)

def page_terms():
    body = f'''<section class="section ivory"><div class="wrap" style="max-width:860px"><div class="eyebrow">Terms &amp; warranty</div><h1 class="h1" style="margin:12px 0 24px">Terms of sale</h1>
<p class="lead" style="margin-bottom:18px">These terms apply to all orders placed on pegasusdepot.com. By placing an order you agree to them.</p>
<h3 class="h3">Seller</h3><p class="lead" style="margin:8px 0 18px">Pegasus Depot, Kazemat 7, 3905 NR Veenendaal, the Netherlands. Chamber of Commerce (KvK) 91594928, VAT NL004902591B17. E-mail martin@pegasusdepot.com.</p>
<h3 class="h3">Prices and payment</h3><p class="lead" style="margin:8px 0 18px">All prices are in euro and include 21% Dutch VAT; the price ex VAT is shown underneath for business customers. The checkout charges the price including VAT. Trade accounts with a valid EU VAT number can be invoiced ex VAT. Payment by credit or debit card (Visa, Mastercard, American Express), Bancontact, Klarna, PayPal, Apple Pay or Google Pay; approved trade accounts may pay on 30-day terms.</p>
<h3 class="h3">Delivery</h3><p class="lead" style="margin:8px 0 18px">Delivery times are estimates. Risk passes to you on delivery. Check the parcel on receipt and report transport damage within 48 hours.</p>
<h3 class="h3">Right of withdrawal</h3><p class="lead" style="margin:8px 0 18px">Consumers in the EU may cancel an order within 14 days of delivery without giving a reason. Use the page <a href="{withdraw_page()}" style="text-decoration:underline">Undo my purchase</a> or tell us by e-mail within that period and return the goods within 14 days of your notice; we refund the order including standard delivery within 14 days of your withdrawal, and may wait until we have received the goods or your proof of dispatch. Return shipping is at your cost unless the item is faulty. Items that show installation marks or are no longer complete may be refunded at a reduced value.</p><h3 class="h3">Warranty</h3><p class="lead" style="margin:8px 0 18px">Two years against defects in materials and workmanship from the date of delivery. Excluded: wear, incorrect installation, incorrect voltage, mechanical damage and modifications. Warranty is repair or replacement at our discretion. This does not affect your statutory rights under EU consumer law.</p>
<h3 class="h3">Specifications</h3><p class="lead" style="margin:8px 0 18px">Technical data is taken from the manufacturer's datasheets and may be updated without notice. Always check the current drawing before cutting a roof.</p>
<h3 class="h3">Governing law</h3><p class="lead" style="margin:8px 0 18px">Dutch law applies. Disputes are submitted to the competent court in the Netherlands.</p></div></section>'''
    return simple_page('terms.html', 'Terms & warranty', 'Terms of sale and warranty of Pegasus Depot: prices, payment, delivery, the 14-day right of withdrawal and two years of warranty on defects.', body)

def page_privacy():
    body = '''<section class="section ivory"><div class="wrap" style="max-width:860px"><div class="eyebrow">Privacy</div><h1 class="h1" style="margin:12px 0 24px">Privacy policy</h1>
<p class="lead" style="margin-bottom:18px">We only collect the data needed to process your order, answer your questions and, if you opt in, send you occasional product updates. We never sell your data.</p>
<h3 class="h3">What we store</h3><p class="lead" style="margin:8px 0 18px">Name, company, address, email, phone, order history and, for trade accounts, VAT number. Payment details are processed by our payment provider and never stored on our servers.</p>
<h3 class="h3">Cookies</h3><p class="lead" style="margin:8px 0 18px">Your cart is stored in your browser's local storage. We use privacy-friendly analytics without cross-site tracking.</p>
<h3 class="h3">Who processes your data</h3><p class="lead" style="margin:8px 0 18px">Orders and payments are handled by Shopify (Shopify International Ltd., Ireland) on our behalf; the contact, quote, trade and withdrawal forms are received on our own server in Germany (hosted by Hetzner). Both act as processors and only receive the data needed to complete your order or answer your message. Carriers receive your name, address and phone number for delivery.</p><h3 class="h3">Your rights</h3><p class="lead" style="margin:8px 0 18px">You can request, correct or delete your data at any time by emailing martin@pegasusdepot.com.</p></div></section>'''
    return simple_page('privacy.html', 'Privacy Policy', 'How Pegasus Depot handles your personal data: what we store for orders and questions, who processes it on our behalf, cookies and your rights.', body)

def page_checkout():
    eu_opts = ''.join(f'<option value="{c}">{c}</option>' for _, c in eu_countries())
    out_opts = ''.join(f'<option value="{c}">{c}</option>' for c in NONEU)
    body = f'''
<section class="section ivory"><div class="wrap checkout"><div><div class="eyebrow">Checkout</div><h1 class="h1" style="margin:12px 0 8px">Review your order.</h1><p class="muted" style="margin-bottom:26px" id="co-next">Next: delivery address and payment on our secure checkout.</p>
<form class="form" id="checkout-form"><h2 class="h4">Delivery country</h2><div class="field"><label>Country</label><select id="co-country"><optgroup label="European Union: order online">{eu_opts}</optgroup><optgroup label="Outside the EU: quote first">{out_opts}</optgroup></select></div><p class="muted" id="co-delivery" style="font-size:13px;margin:-4px 2px 14px;line-height:1.6" aria-live="polite"></p>
<div id="co-pay"><h2 class="h4" style="margin-top:10px">Payment</h2><div class="pill-row"><span class="pill">Visa / Mastercard</span><span class="pill">American Express</span><span class="pill">Bancontact</span><span class="pill">Klarna</span><span class="pill">PayPal</span><span class="pill">Apple Pay / Google Pay</span></div>
<button class="btn btn-gold btn-lg btn-block" id="co-btn" style="margin-top:18px"><span id="co-btn-lbl">Continue to secure checkout</span> {ICON['arrow']}</button><p class="muted" style="font-size:12.5px;text-align:center;margin-top:10px">{hol('Secured by Shopify · Ships within 24h · 30-day returns', 'Secured by Shopify · We ship from 4 January · 30-day returns')}</p><p class="note">You will be taken to our secure checkout to enter your delivery address and payment. All prices include VAT. Delivery outside the EU? Choose your country above and you receive a price by email first.</p>{'<p class="note" style="margin-top:10px">The checkout page itself is in English for now.</p>' if LANG in talen.NEW and LANG not in talen.checkout_locales() else ''}</div></form>
<div id="co-quote" hidden><h2 class="h4" id="cq-title" style="margin-bottom:8px">Request a price with shipping</h2><p class="muted" style="font-size:14px;line-height:1.65;margin-bottom:16px"><span id="cq-why"></span> <span>Leave your details and you receive a price by email including shipping, within one working day.</span> {hol('', 'During the holiday break our answer can take longer.')} <span>The request commits you to nothing.</span></p>
{form_open('Shipping quote', 0, 'form', 'id="quote-form"')}<input type="hidden" name="country"><input type="hidden" name="order"><input type="hidden" name="order_value"><div class="field" id="cq-other" hidden><label>Which country?</label><input name="other_country" autocomplete="country-name" maxlength="80"></div><div class="form-row"><div class="field"><label>Name</label><input name="name" autocomplete="name" required maxlength="120"></div><div class="field"><label>Email</label><input type="email" name="email" autocomplete="email" required maxlength="180"></div></div><div class="form-row"><div class="field" id="cq-postcode"><label>Postcode</label><input name="postcode" autocomplete="postal-code" required maxlength="20"></div><div class="field"><label>City</label><input name="city" autocomplete="address-level2" required maxlength="80"></div></div><div class="field"><label>Company (optional)</label><input name="company" autocomplete="organization" maxlength="120"></div><p class="form-err" id="cq-err" role="alert" hidden>Your request could not be sent. Try again, or email your order to {esc(BRAND['email'])}.</p><button class="btn btn-gold btn-lg btn-block" id="cq-btn">Request my price {ICON['arrow']}</button></form><p class="note" id="cq-duties" style="margin-top:14px">Import duties, local taxes and customs handling are not included in our price. The carrier or customs in your country charges them to you. The prices on this site include 21% Dutch VAT; your quote states whether Dutch VAT applies to your order.</p></div></div>
<aside class="summary"><h2 class="h4" style="margin-bottom:14px">Order summary</h2><div id="co-lines"></div><div class="hr" style="margin:16px 0"></div><div class="row"><span>Subtotal</span><b id="co-sub">€0</b></div><div class="row"><span>Shipping</span><b id="co-ship">–</b></div><div class="row total"><span>Total incl. VAT</span><b id="co-total">€0</b></div><p class="muted" style="font-size:12.5px;margin-top:14px">{hol('Ships within 24h · 30-day returns · 2-year warranty', 'From stock · 30-day returns · 2-year warranty')}</p></aside></div></section>'''
    return simple_page('checkout.html', 'Checkout', 'Secure checkout.', body, noindex=True)

def page_thanks():
    body = f'''<section class="section ivory"><div class="wrap center" style="max-width:680px"><div class="eyebrow" id="ty-eyebrow">Order received</div><h1 class="h1" style="margin:12px 0 14px">Thank you.</h1><p class="lead" style="margin:0 auto 10px" id="ty-order">Your order<b id="order-id"></b> is being prepared in our Dutch warehouse. You will receive a confirmation email and a tracking link as soon as the parcel leaves our warehouse.</p><p class="lead" style="margin:0 auto 10px;display:none" id="ty-form">Your message has arrived. A specialist replies within one working day, usually much faster.</p>{talen.ferien()}<p class="muted">Questions? {esc(BRAND['email'])}</p><div class="hero-cta" style="justify-content:center"><a class="btn btn-dark" href="shop.html">Continue shopping</a></div></div></section>'''
    return simple_page('thank-you.html', 'Thank you', 'Order confirmation.', body, noindex=True)

def blog_image(a):
    vid = a.get('vehicle') if a.get('vehicle') in VEH else None
    return VEH[vid]['hero'] if vid else 'assets/media/Le-Mans-ventilator-2.webp'

def blog_card(a, depth):
    r = rel(depth)
    return f'<a class="card card--post" href="{r}blog/{a["slug"]}.html"><div class="thumb"><img src="{r}{scene(blog_image(a), 900)}" alt="{esc(a["title"])}" loading="lazy"></div><div class="card-body"><div class="cat">{esc(VEH[a["vehicle"]]["name"] if a.get("vehicle") in VEH else "Guide")} · {a.get("read_min", 5)} min read</div><h3>{esc(a["title"])}</h3><p class="muted">{esc(a["excerpt"])}</p></div></a>'

def page_blog():
    cards = ''.join(blog_card(a, 0) for a in BLOG)
    body = f'''<section class="page-hero" style="min-height:360px"><img class="bg" src="{scene('assets/media/Le-Mans-ventilator-2.webp',1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <span>Guides</span></div><div class="eyebrow">Guides &amp; advice</div><h1 class="h1">Vehicle ventilation, explained by people who install it.</h1><p class="lead">Buying guides, installation notes and answers to the questions bodybuilders, fleet managers and owners ask us every week.</p></div></section>
<section class="section ivory"><div class="wrap"><div class="grid grid-3">{cards}</div></div></section>'''
    return simple_page('blog.html', 'Guides & advice on vehicle ventilation', 'Buying guides, installation tips and practical answers on roof fans, roof hatches, interior valves and floor vents for vans, campers and horse trailers.', body, og='assets/media/Le-Mans-ventilator-2.webp')

AUTHOR = 'Nick van Straaten'
def shipping_table():
    """Delivery time and cost per zone, straight from catalog.json (used by the {{shipping_table}} placeholder in guides)."""
    rows = ''.join(f"<tr><th>{esc(z['label'])}</th><td>{DAYS_TXT.get(z['id'], '3 to 5 working days')}</td><td>{money(z['price'])} per order</td></tr>" if z.get('price') is not None
                   else f"<tr><th>{esc(z['label'])}</th><td>Stated in your quote, duties may apply</td><td>Quote before you order</td></tr>" for z in BRAND['shipping']['zones'])
    return f'<table class="spec-table" style="margin:14px 0 18px"><tr><th>Delivery to</th><th>Delivery time after dispatch</th><th>Shipping cost</th></tr>{rows}</table>'

def page_post(a):
    depth = 1; r = rel(depth)
    # links in de artikel-JSON zijn relatief aan de siteroot (products/..., vehicles/...); vanuit blog/ moet daar ../ voor
    fix_rel = lambda h: re.sub(r"""href=(['"])(?!https?:|/|#|\.\./|mailto:|tel:)""", lambda m: 'href=' + m.group(1) + r, h)
    secs = ''.join(f'<h2 class="h3" style="margin:34px 0 12px"{(" id=" + chr(34) + x["id"] + chr(34)) if x.get("id") else ""}>{esc(x["h2"])}</h2><div class="post-body">{fix_rel(x["html"]).replace("{{shipping_table}}", shipping_table())}</div>' for x in a.get('sections', []))
    faq = ''.join(f'<details><summary>{esc(q["q"])}</summary><p>{esc(q["a"])}</p></details>' for q in a.get('faq', []))
    faq_html = f'<h2 class="h3" style="margin:40px 0 14px">Frequently asked</h2><div class="faq">{faq}</div>' if faq else ''
    others = [x for x in BLOG if x['slug'] != a['slug']][:3]
    more = ''.join(blog_card(x, depth) for x in others)
    vid = a.get('vehicle') if a.get('vehicle') in VEH else None
    cta = f'<div class="upsell" style="margin-top:40px"><h6>Ready to specify?</h6><div class="up-row"><div><b>{esc(VEH[vid]["name"]) if vid else "Complete ventilation systems"}</b><span>Products, kits and advice for your vehicle, shipped from stock in the Netherlands.</span></div><a class="btn btn-dark btn-sm" href="{r}{"vehicles/" + vid + ".html" if vid else "shop.html"}">Shop now</a></div></div>'
    date_txt = fmt_date(a['date'])
    hatch = ('<div style="margin:34px 0 6px">' + hub.hatch_band('gids', r) + '</div>') if re.search(r'products/roof-hatch|roof-hatch|roof-vent-leaking|before-you-cut-the-roof', json.dumps(a['sections']) + Path(a['_file']).name) else ''
    # 2 dec 2026 blogmotor: kort antwoord bovenaan (AI-zoekmachines en featured snippets citeren dit blok)
    short = f'<div class="short-answer"><b>Short answer</b><p>{fix_rel(a["answer"])}</p></div>' if a.get('answer') else ''
    for _x in a.get('sections', []):
        if '<table' in _x.get('html', '') and 'class=' not in _x['html'].split('<table', 1)[1].split('>', 1)[0]:
            _x['html'] = _x['html'].replace('<table', '<table class="spec-table"')
    ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": a['title'], "description": a.get('meta') or a['excerpt'], "datePublished": a['date'], "dateModified": a.get('modified') or a['date'], "author": {"@type": "Person", "name": AUTHOR}, "publisher": {"@type": "Organization", "name": "Pegasus Depot", "logo": {"@type": "ImageObject", "url": SITE_URL + "/icon-512.png"}}, "image": f"{SITE_URL}/{scene(blog_image(a), 1800)}", "mainEntityOfPage": f"{SITE_URL}/blog/{a['slug']}.html", "keywords": ", ".join(a.get('keywords', [])), **({"abstract": re.sub(r'<[^>]+>', '', a['answer'])} if a.get('answer') else {})},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/" + PREFIX}, {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE_URL + "/blog.html"}, {"@type": "ListItem", "position": 3, "name": a['title'], "item": f"{SITE_URL}/blog/{a['slug']}.html"}]}]
    if a.get('faq'):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q['q'], "acceptedAnswer": {"@type": "Answer", "text": q['a']}} for q in a['faq']]})
    body = f'''<section class="page-hero" style="min-height:380px"><img class="bg" src="{r}{scene(blog_image(a),1800)}" alt=""><div class="wrap"><div class="crumbs"><a href="/{PREFIX}">Home</a> / <a href="{r}blog.html">Guides</a> / <span>{esc(a["title"] if LANG in talen.NEW else a["title"][:40])}</span></div><div class="eyebrow">{esc(VEH[vid]["name"]) if vid else "Guide"} · {date_txt} · {a.get("read_min", 5)} min read</div><h1 class="h1" style="max-width:22ch">{esc(a["title"])}</h1><p class="lead">{esc(a["excerpt"])}</p><p class="byline" style="margin-top:14px;font-size:14px;opacity:.85">{f"By {AUTHOR} · Updated {fmt_date(a['modified'])}" if a.get('modified') and a['modified'] != a['date'] else f"By {AUTHOR}"}</p></div></section>
<section class="section ivory"><div class="wrap"><div class="post-grid"><article class="post">{short}{secs}{hatch}{faq_html}{cta}</article><aside class="post-aside"><div class="info-card"><h6 class="eyebrow" style="margin-bottom:10px">Talk to a specialist</h6><p class="muted" style="font-size:14px">Cut-out sizes, voltages, how many fans for your body length: ask us before you drill.</p><a class="btn btn-gold btn-sm btn-block" style="margin-top:12px" href="{r}contact.html">Ask a question</a></div><div class="info-card" style="margin-top:14px"><h6 class="eyebrow" style="margin-bottom:10px">Popular</h6><a class="row" href="{r}products/le-mans.html">{esc(P['le-mans']['name'])}</a><a class="row" href="{r}products/le-mans-ll.html">{esc(P['le-mans-ll']['name'])}</a><a class="row" href="{r}products/roof-hatch-electric-large.html">{esc(P['roof-hatch-electric-large']['name'])}</a><a class="row" href="{r}products/floor-ventilator-129.html">{esc(P['floor-ventilator-129']['name'])}</a></div></aside></div></div></section>
<section class="section ivory-2"><div class="wrap"><div class="sec-head"><div><div class="eyebrow">Keep reading</div><h2 class="h2">More guides.</h2></div><a class="link" href="{r}blog.html">All guides {ICON['arrow']}</a></div><div class="grid grid-3">{more}</div></div></section>'''
    h = head(f'{a.get("meta_title") or a["title"]} · Pegasus Depot', a.get('meta') or a['excerpt'], depth, blog_image(a), f'blog/{a["slug"]}.html', og_type='article', extra_meta=f'<meta property="article:published_time" content="{a["date"]}"><meta property="article:modified_time" content="{a.get("modified") or a["date"]}"><meta name="author" content="{AUTHOR}">')
    return h + header(depth) + ''.join(jsonld(x) for x in ld) + body + footer(depth)

# While the German and French shops are off (data/markets.json) this is the only German page. When they are on, data/de makes the page at this address.
def de_money(n):
    return f'{n:,.2f}'.replace(',', '\x00').replace('.', ',').replace('\x00', '.') + ' €'
def page_de_lemans():
    """Duitse landingspagina voor de bestseller (directeur 29 nov 2026, #19a). Alleen feiten uit catalog.json; prijzen en verzendtarief worden uitgelezen, niet overgetypt."""
    t = P['le-mans']; r = '../'; slug = 'de/dachluefter-le-mans.html'
    zone = next(z for z in BRAND['shipping']['zones'] if 'Germany' in z['countries'])
    ship = de_money(zone['price'])
    LBL = {'02-2200': '12V · Weiß', '02-2200-ZW': '12V · Schwarz', '02-2300': '24V · Weiß', '02-2300-ZW': '24V · Schwarz', '02-2900': 'Ohne Motor · Weiß'}
    vs = [v for v in t['variants'] if v['sku'] in LBL and v.get('price') is not None and buyable(v)]
    motor = [v for v in vs if v['sku'] != '02-2900']; pmin = min(v['price'] for v in motor)
    rows = ''.join(f'<tr><th>{LBL[v["sku"]]}<br><small style="font-weight:400;color:var(--text-2)">Art.-Nr. {v["sku"]}</small></th><td><b>{de_money(v["price"])}</b> inkl. MwSt.<br><small style="color:var(--text-2)">{de_money(ex_price(v))} netto</small></td><td style="text-align:right">' + (f'<button class="btn {"btn-dark" if i == 0 else "btn-ghost"}" data-add-sku="{v["sku"]}" data-product="le-mans" data-umami-event="koopknop-klik" data-umami-event-plek="de-lemans" data-umami-event-sku="{v["sku"]}">In den Warenkorb</button>' if in_stock(v) else f'<a class="btn btn-ghost" href="{r}contact.html?levertijd={v["sku"]}">Zurzeit nicht verfügbar: Lieferzeit anfragen</a>') + f'</td></tr>' for i, v in enumerate(vs))
    specs = [('Luftleistung', '850 m³/h'), ('Funktion', 'Saugen und Blasen (umkehrbar)'), ('Spannung', '12V oder 24V DC'), ('Leistung', '80 W (ca. 6 A bei 12V)'), ('Nenndrehzahl', '2600 U/min'), ('Geräusch', '52 dB(A) bei voller Drehzahl'),
             ('Dachausschnitt', 'Ø 230 mm (Außenring Ø 245 mm)'), ('Außenmaße', '385 x 312 mm, 64 mm hoch'), ('Gewicht', '1,3 kg'), ('Material', 'Dachring aus ABS, Haube aus PA6'), ('Farben', 'Weiß RAL 9010 oder Schwarz RAL 9005'), ('Prüfung', 'EMV-geprüfter Motor')]
    faq = [("12V oder 24V: welche Spannung brauche ich?", "12V für Pkw, Kastenwagen und die meisten Wohnmobile, 24V für Lkw, Reisebusse und Linienbusse. Prüfen Sie vor der Bestellung die Bordspannung Ihres Fahrzeugs."),
           ("Passt der Le Mans neben Solarmodule?", "Der Lüfter ragt nur 64 mm über das Dach, bei einer Grundfläche von 385 x 312 mm. Der Dachausschnitt beträgt 230 mm, der Dachring deckt bis 245 mm ab."),
           ("Wie laut ist der Lüfter?", "Bei voller Drehzahl misst der Le Mans 52 dB(A). Mit dem optionalen Drehzahlregler läuft er mit einem Bruchteil der Drehzahl und entsprechend leiser."),
           ("Was kostet der Versand nach Deutschland?", f"{ship} pro Bestellung, auch nach Österreich. Die Lieferzeit beträgt 2 bis 3 Werktage. {'Während der Feiertage ruht der Versand, er startet wieder am 4. Januar. Sonst gilt: ' if HOLIDAY else ''}Bestellungen, die montags bis mittwochs vor 15:00 Uhr oder donnerstags vor 12:00 Uhr eingehen, verlassen unser Lager in den Niederlanden am selben Tag. Spätere Bestellungen ab Donnerstag 12:00 Uhr versenden wir am Montag.")]
    url = f'{SITE_URL}/{slug}'
    offers = [{"@type": "Offer", "sku": v['sku'], "name": LBL[v['sku']], "price": f"{v['price']:.2f}", "priceCurrency": "EUR", "availability": avail([v]), "itemCondition": "https://schema.org/NewCondition", "url": url, "shippingDetails": SHIPPING_LD, "hasMerchantReturnPolicy": RETURN_LD, **({"gtin13": v['gtin']} if v.get('gtin') else {})} for v in vs]
    prices = [float(o['price']) for o in offers]
    desc = f'Elektrischer Dachlüfter Le Mans: 850 m³/h saugen und blasen, 12V oder 24V, nur 64 mm hoch, EMV-geprüft. Versand nach Deutschland in 2 bis 3 Werktagen.'
    ld = [{"@context": "https://schema.org", "@type": "Product", "name": "Le Mans Dachlüfter 850 m³/h", "sku": t['variants'][0]['sku'], "description": desc, "brand": {"@type": "Brand", "name": "Pegasus Depot"}, "image": [f"{SITE_URL}/{sq(t['images'][0], 1400)}"], "url": url, "inLanguage": "de",
           "offers": {"@type": "AggregateOffer", "lowPrice": f"{min(prices):.2f}", "highPrice": f"{max(prices):.2f}", "priceCurrency": "EUR", "offerCount": len(offers), "offers": offers, "availability": avail(vs), "url": url}},
          {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "de", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    acc = [('switch-fan', '3-Wege-Schalter (Blasen / Aus / Saugen)'), ('speedcontrol', 'Drehzahlregler'), ('v12-valve', 'Innenventil'), ('snowfilter', 'Schneefilter')]
    acc_html = ''.join(f'<li><a href="{r}products/{i}.html" hreflang="en" style="color:var(--gold);text-decoration:underline">{n}</a></li>' for i, n in acc if i in P)
    body = f"""
<section class="section ivory"><div class="wrap">
  <div class="crumbs light-crumbs" style="padding:0 0 20px"><a href="/">Home</a> / <span>Le Mans Dachlüfter</span></div>
  <div class="split"><div class="media"><img src="{r}{sq(t['images'][0],1000)}" alt="Le Mans Dachlüfter in Weiß" fetchpriority="high"><span class="tag">Le Mans · 850 m³/h</span></div>
  <div><div class="eyebrow">Unser Bestseller · 12V und 24V</div><h1 class="h1" style="margin:12px 0 16px">Le Mans Dachlüfter für Wohnmobil, Pferdetransporter und Kastenwagen</h1>
  <p class="lead">Elektrischer Dachlüfter mit 850 m³/h, der in beide Richtungen arbeitet: warme und feuchte Luft absaugen oder frische Luft einblasen. Die flache Haube ragt nur 64 mm über das Dach.</p>
  <ul class="checks"><li>{ICON['check']}<div><b>Saugen und Blasen</b>Umkehrbar, 850 m³/h, 80 W, 2600 U/min.</div></li><li>{ICON['check']}<div><b>EMV-geprüfter Motor</b>Erhältlich als 12V und als 24V.</div></li><li>{ICON['check']}<div><b>Versand nach Deutschland</b>{ship} pro Bestellung, Lieferzeit 2 bis 3 Werktage{hol('', ' ab dem Versand am 4. Januar')}.</div></li></ul>
  <div class="price" style="margin:6px 0 6px"><span class="pr"><b>ab {de_money(pmin)}</b><small>inkl. MwSt.</small></span></div>
  <p class="note" style="margin:0 0 4px">Mit Motor ab {de_money(pmin)}, zuzüglich {ship} Versand pro Bestellung.</p></div></div>
</div></section>
<section class="section"><div class="wrap" style="max-width:860px"><h2 class="h2" style="margin-bottom:18px">Ausführung wählen</h2>
  <table class="spec-table">{rows}</table>
  <p class="note" style="margin-top:14px">Die Ausführung ohne Motor nutzt denselben Dachausschnitt von 230 mm. Warenkorb und Kasse sind auf Englisch, bezahlt wird in Euro.</p>
</div></section>
<section class="section ivory"><div class="wrap" style="max-width:860px"><h2 class="h2" style="margin-bottom:18px">Technische Daten</h2>
  <table class="spec-table">{''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in specs)}</table>
  <h3 class="h3" style="margin:30px 0 10px">Passendes Zubehör</h3><p class="lead" style="margin-bottom:10px">Alles passt in dieselbe Öffnung von 230 mm. Die Zubehörseiten sind auf Englisch.</p><ul style="line-height:2;padding-left:20px">{acc_html}</ul>
  <p style="margin-top:18px"><a class="link" href="{r}products/le-mans.html" hreflang="en" data-umami-event="de-naar-productpagina">Alle Details und Maßzeichnung auf der englischen Produktseite {ICON['arrow']}</a></p>
</div></section>
<section class="section"><div class="wrap" style="max-width:860px"><h2 class="h2" style="margin-bottom:18px">Versand nach Deutschland und Österreich</h2>
  <p class="lead" style="margin-bottom:14px">Wir versenden aus unserem Lager in den Niederlanden. {hol('', 'Während der Feiertage ruht der Versand, ab Montag, dem 4. Januar, geht es weiter.')} Bestellungen, die montags bis mittwochs vor 15:00 Uhr oder donnerstags vor 12:00 Uhr eingehen, gehen am selben Tag raus. Bestellungen ab Donnerstag 12:00 Uhr versenden wir am Montag. Nach Deutschland und Österreich beträgt die Lieferzeit 2 bis 3 Werktage, der Versand kostet {ship} pro Bestellung. Für die Schweiz erstellen wir vor der Bestellung ein persönliches Angebot.</p>
  <p class="lead" style="margin-bottom:26px">Unbenutzte Ware in der Originalverpackung können Sie innerhalb von 30 Tagen zurückgeben. Auf alle Produkte gilt eine Herstellergarantie von 2 Jahren. Alle Bedingungen stehen auf der Seite <a href="{r}shipping-returns.html" hreflang="en" style="color:var(--gold);text-decoration:underline">Shipping &amp; returns</a> (Englisch).</p>
  <h2 class="h2" style="margin-bottom:18px">Häufige Fragen</h2>{faq_block([{'q': q, 'a': a} for q, a in faq])}
  <p class="note" style="margin-top:22px">Fragen zum Produkt? Schreiben Sie an <a href="mailto:{esc(BRAND['email'])}" style="color:var(--gold)">{esc(BRAND['email'])}</a>.</p>
</div></section>"""
    h = head('Le Mans Dachlüfter 850 m³/h, 12V/24V · Pegasus Depot', desc, 1, t['images'][2], slug, og_type='product', extra_meta=''.join(jsonld(x) for x in ld))
    html = h + header(1) + body + footer(1)
    html = html.replace('<b>Holiday break:</b> you can still order. Delivery in the Netherlands and Belgium on 5 January, in other EU countries a few days later.', '<b>Feiertage:</b> Sie können weiterhin bestellen. Wir versenden wieder ab dem 4. Januar, die Lieferung nach Deutschland und Österreich dauert dann 2 bis 3 Werktage.')
    assert 'Holiday break' not in html, 'Duitse pagina: Engelse feestdagentekst'
    en_u, nl_u = f'{SITE_URL}/products/le-mans.html', f'{SITE_URL}/nl/products/le-mans.html'
    html = html.replace('<html lang="en"', '<html lang="de"', 1)
    return talen.links_two(html, 'en', {'de': url, 'en': en_u, 'nl': nl_u})

def page_404():
    if not talen.NEW:
        body = f'''<section class="section ivory"><div class="wrap center" style="max-width:680px"><div class="eyebrow">404</div><h1 class="h1" style="margin:12px 0 14px">That page drove off.</h1><p class="lead" style="margin:0 auto 24px">The page you are looking for does not exist or has moved. Try the shop or search for an article number.</p><div class="hero-cta" style="justify-content:center"><a class="btn btn-gold" href="shop.html">Go to the shop</a><a class="btn btn-ghost" href="/{PREFIX}">Home</a></div></div></section>'''
        return simple_page('404.html', 'Page not found', 'Page not found.', body, noindex=True)
    # GitHub Pages has one 404 page for the whole domain: show the text in the language of the address that was asked for
    TXT = {'nl': ('Deze pagina is weggereden.', 'De pagina die je zoekt bestaat niet of is verhuisd. Kijk in de shop of zoek op artikelnummer.', 'Naar de shop', 'shop.html', 'Home'),
           'de': ('Diese Seite ist weggefahren.', 'Die gesuchte Seite gibt es nicht oder sie ist umgezogen. Sehen Sie im Shop nach oder suchen Sie nach der Artikelnummer.', 'Zum Shop', 'shop.html', 'Startseite'),
           'fr': ('Cette page a pris la route.', 'La page demandée n’existe pas ou a été déplacée. Passez par la boutique ou cherchez une référence.', 'Voir la boutique', 'boutique.html', 'Accueil')}
    block = lambda c, h, p, shop, u1, home, hide: f'<div class="wrap center" style="max-width:680px" data-404="{c}"{" hidden" if hide else ""} lang="{c}"><div class="eyebrow">404</div><h1 class="h1" style="margin:12px 0 14px">{h}</h1><p class="lead" style="margin:0 auto 24px">{p}</p><div class="hero-cta" style="justify-content:center"><a class="btn btn-gold" href="{u1}">{shop}</a><a class="btn btn-ghost" href="/{"" if c == "en" else c + "/"}">{home}</a></div></div>'
    body = '<section class="section ivory">' + block('en', 'That page drove off.', 'The page you are looking for does not exist or has moved. Try the shop or search for an article number.', 'Go to the shop', 'shop.html', 'Home', False) + ''.join(block(c, h, p, s, f'/{c}/{u}', hm, True) for c, (h, p, s, u, hm) in TXT.items()) + '''</section><script>(function(){var c=(location.pathname.match(/^\\/(nl|de|fr)(?:\\/|$)/)||[])[1];if(!c)return;document.querySelectorAll('[data-404]').forEach(function(e){e.hidden=e.getAttribute('data-404')!==c})})()</script>'''
    return simple_page('404.html', 'Page not found', 'Page not found.', body, noindex=True)

# ---------------------------------------------------------------- catalog.js + csv + sitemap
def write_catalog_js():
    slim = {
        'brand': BRAND, 'iso': ISO, 'days': DAYS_TXT, 'holiday': HOLIDAY_END if HOLIDAY else None,
        'products': [{**{k: p[k] for k in ['id', 'name', 'short_name', 'category', 'tagline', 'summary']}, 'variants': [{k: x for k, x in v.items() if k in ('sku', 'label', 'price', 'price_ex', 'options', 'motorless')} | ({} if in_stock(v) else {'out': True}) for v in p['variants']], 'images': [sq(i, 400) for i in p['images']], 'image_by_option': p.get('image_by_option') or {}, 'quote_only': p.get('quote_only', False)} for p in PRODUCTS],
        'bundles': [{**{k: b[k] for k in ['id', 'name', 'tagline', 'summary', 'discount', 'items']}, 'images': [sq(b['images'][0], 400)]} for b in BUNDLES],
        'shopify': ({**SHOPIFY, 'variants': {**SHOPIFY['variants'], **{new: SHOPIFY['variants'][old] for new, old in SKU_ALIAS.items() if old in SHOPIFY['variants']}}, 'alias': SKU_ALIAS} if SHOPIFY else None),
    }
    if LANG not in talen.NEW and (talen.closed(LANG) or talen.closed_el(LANG)):  # English and Dutch follow the same rule per country
        slim.update(talen.request_extra(LANG))
    if LANG in talen.NEW:
        slim.update(talen.catalog_extra(LANG))
    if slim.get('closedEl'):
        for p in slim['products']:
            for v in p['variants']:
                if talen.electric(p['id'], v['sku']): v['el'] = True
    (ROOT / ('assets/js/catalog.js' if LANG == 'en' else f'assets/js/catalog-{LANG}.js')).write_text('window.CATALOG=' + json.dumps(slim, ensure_ascii=False) + ';')

# Shopify-productcategorie (standaardtaxonomie) per catalogus-categorie, 7 dec 2026: nodig voor de Shopify Catalogus
# waarmee Agentic Storefronts producten aan ChatGPT, Copilot en Meta AI geven. Per product te overschrijven in TAXONOMY_PRODUCT.
TAXONOMY = {
    'rooftop-ventilators': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Climate Control',
    'interior-valves': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Climate Control',
    'floor-ventilation': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Climate Control',
    'fans-blowers': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Climate Control > Blower Motors',
    'controls': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Power & Electrical Systems',
    'roof-hatches': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts',
    'lighting': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Lighting',
    'indoor-climate': 'Home & Garden > Household Appliances > Climate Control Appliances > Fans > Ceiling Fans',
}
TAXONOMY_PRODUCT = {
    'speedcontrol': 'Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Climate Control > Climate Control Modules',
    'seal-foam': 'Hardware > Building Materials > Weather Stripping & Weatherization Supplies > Weatherstrip Seal',
    'ceilingflow-frame': 'Home & Garden > Household Appliance Accessories > Fan Accessories > Fan Mounting Kits & Brackets',
    'air-purifier-small': 'Home & Garden > Household Appliances > Climate Control Appliances > Air Purifiers',
    'air-purifier-large': 'Home & Garden > Household Appliances > Climate Control Appliances > Air Purifiers',
}

def taxonomy(p):
    return TAXONOMY_PRODUCT.get(p['id']) or TAXONOMY.get(p['category'], '')

def write_shopify_csv():
    cols = ['Handle', 'Title', 'Body (HTML)', 'Vendor', 'Product Category', 'Type', 'Tags', 'Published', 'Option1 Name', 'Option1 Value', 'Option2 Name', 'Option2 Value', 'Option3 Name', 'Option3 Value', 'Variant SKU', 'Variant Grams', 'Variant Inventory Tracker', 'Variant Inventory Qty', 'Variant Inventory Policy', 'Variant Fulfillment Service', 'Variant Price', 'Variant Compare At Price', 'Variant Requires Shipping', 'Variant Taxable', 'Variant Barcode', 'Image Src', 'Image Position', 'Image Alt Text', 'Gift Card', 'SEO Title', 'SEO Description', 'Variant Weight Unit', 'Status']
    rows = []
    for p in PRODUCTS:
        if p.get('quote_only'):
            continue
        body = ''.join(f'<p>{H.escape(x)}</p>' for x in p['description']) + '<h3>Key features</h3><ul>' + ''.join(f'<li>{H.escape(f)}</li>' for f in p['features']) + '</ul><h3>Specifications</h3><table>' + ''.join(f'<tr><th>{H.escape(k)}</th><td>{H.escape(v)}</td></tr>' for k, v in (p.get('specs') or {}).items()) + '</table>'
        opt_names = list((p['variants'][0].get('options') or {}).keys())[:3]
        tags = ','.join([CAT[p['category']]['name']] + [VEH[a]['name'] for a in p.get('applications', []) if a in VEH] + p.get('badges', []))
        imgs = [sq(i, 1400) if not is_scene(i) else scene(i, 1400) for i in p['images']]
        for i, v in enumerate(p['variants']):
            row = {c: '' for c in cols}
            if i == 0:
                row.update({'Title': p['name'], 'Body (HTML)': body, 'Vendor': 'Pegasus Depot', 'Product Category': taxonomy(p), 'Type': CAT[p['category']]['name'], 'Tags': tags, 'Published': 'TRUE', 'SEO Title': f'{p["name"]} · {p["tagline"]}', 'SEO Description': p['summary'][:320], 'Status': 'active'})
            row['Handle'] = p['id']
            for n, on in enumerate(opt_names):
                row[f'Option{n+1} Name'] = on if i == 0 else ''
                row[f'Option{n+1} Value'] = v['options'].get(on, '')
            if not opt_names:
                row['Option1 Name'] = 'Title' if i == 0 else ''; row['Option1 Value'] = 'Default Title'
            row.update({'Variant SKU': v['sku'], 'Variant Inventory Tracker': 'shopify', 'Variant Inventory Qty': '25', 'Variant Inventory Policy': 'continue', 'Variant Fulfillment Service': 'manual', 'Variant Price': v['price'] if v.get('price') is not None else '', 'Variant Compare At Price': '', 'Variant Requires Shipping': 'TRUE', 'Variant Taxable': 'TRUE', 'Variant Weight Unit': 'kg'})
            if i < len(imgs):
                row['Image Src'] = f'{SITE_URL}/{imgs[i]}'; row['Image Position'] = i + 1; row['Image Alt Text'] = p['name']
            rows.append(row)
        for j in range(len(p['variants']), len(imgs)):
            row = {c: '' for c in cols}; row['Handle'] = p['id']; row['Image Src'] = f'{SITE_URL}/{imgs[j]}'; row['Image Position'] = j + 1; row['Image Alt Text'] = p['name']; rows.append(row)
    import itertools
    for b in BUNDLES:
        groups = [(it['variant_group'], it['choices']) for it in b['items'] if it.get('choices')][:3]
        combos = list(itertools.product(*[g[1] for g in groups])) if groups else [()]
        body = ''.join(f'<p>{H.escape(x)}</p>' for x in b['description']) + '<h3>Included</h3><ul>' + ''.join(f'<li>{it["qty"]}x {H.escape(P[it["product"]]["name"])}</li>' for it in b['items']) + '</ul>'
        for i, combo in enumerate(combos):
            choice = []; ci = 0
            for it in b['items']:
                if it.get('choices'):
                    choice.append(combo[ci]); ci += 1
                else:
                    choice.append(it['sku'])
            full, price = bundle_calc(b, choice)
            row = {c: '' for c in cols}
            if i == 0:
                row.update({'Title': b['name'], 'Body (HTML)': body, 'Vendor': 'Pegasus Depot', 'Type': 'Kit', 'Tags': ','.join(['Kit'] + [VEH[a]['name'] for a in b.get('for', []) if a in VEH]), 'Published': 'TRUE', 'SEO Title': f'{b["name"]} · save {int(b["discount"]*100)}%', 'SEO Description': b['summary'][:320], 'Status': 'active'})
            row['Handle'] = 'kit-' + b['id']
            for n, (gname, _) in enumerate(groups):
                row[f'Option{n+1} Name'] = gname if i == 0 else ''
                row[f'Option{n+1} Value'] = SKU[combo[n]][1]['label']
            if not groups:
                row['Option1 Name'] = 'Title' if i == 0 else ''; row['Option1 Value'] = 'Default Title'
            row.update({'Variant SKU': 'KIT-' + b['id'].upper() + ('-' + '-'.join(combo) if combo else ''), 'Variant Inventory Tracker': 'shopify', 'Variant Inventory Qty': '10', 'Variant Inventory Policy': 'continue', 'Variant Fulfillment Service': 'manual', 'Variant Price': price, 'Variant Compare At Price': full, 'Variant Requires Shipping': 'TRUE', 'Variant Taxable': 'TRUE', 'Variant Weight Unit': 'kg'})
            if i == 0:
                row['Image Src'] = f'{SITE_URL}/{scene(b["scene"], 1400)}'; row['Image Position'] = 1; row['Image Alt Text'] = b['name']
            rows.append(row)
    (ROOT / 'exports').mkdir(exist_ok=True)
    with open(ROOT / 'exports/shopify-products.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    with open(ROOT / 'exports/shopify-bundles.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['Bundle handle', 'Bundle title', 'Discount', 'Component product', 'Component SKU options', 'Qty', 'Bundle price (default options)', 'Compare at'])
        for b in BUNDLES:
            full, price = bundle_calc(b)
            for it in b['items']:
                w.writerow([b['id'], b['name'], f'{int(b["discount"]*100)}%', P[it['product']]['name'], it.get('sku') or ' | '.join(it['choices']), it['qty'], price, full])

GCAT = {'rooftop-ventilators': 2805, 'interior-valves': 2805, 'floor-ventilation': 2805, 'fans-blowers': 2805, 'controls': 8231, 'roof-hatches': 8227, 'lighting': 3318, 'indoor-climate': 1700}
GCAT_PRODUCT = {'speedcontrol': 2805, 'seal-foam': 505300, 'ceilingflow-frame': 5089, 'air-purifier-small': 606, 'air-purifier-large': 606}  # ids: google.com/basepages/producttype/taxonomy-with-ids.en-US.txt
FEED_OPT = {'en': {'No LED': 'without LED', 'Without': 'without speed control', 'Integrated': 'with speed control', 'No': 'without light', '12/24V light': 'with 12/24V light', 'LED 12V': 'with 12V LED', 'LED 24V': 'with 24V LED'},
            'nl': {'Zonder LED': 'zonder LED', 'Zonder': 'zonder toerenregeling', 'Ingebouwd': 'met toerenregeling', 'Nee': 'zonder verlichting', '12/24V verlichting': 'met 12/24V verlichting', 'LED 12V': 'met LED 12V', 'LED 24V': 'met LED 24V', 'Wit': 'wit', 'Zwart': 'zwart', 'Grijs': 'grijs', 'Lichtgrijs': 'lichtgrijs', 'Donkergrijs': 'donkergrijs', 'Handbediend': 'handbediend', 'Elektrisch 12/24V': 'elektrisch 12/24V'}}
NO_PHOTO = set()
_MOTOR_RX = re.compile(r'\bkg\b|m³/h|motor|rpm|tpm|dB|EMC|\bW\b|12V|24V|speed|toeren|switch|schakel|EMV|U/min|drehzahl|moteur|tr/min|\bCEM\b|vitesse|interrupteur', re.I)
def feed_title(p, v):
    """Product title for Google: product and size first, then only the option values that are not in it yet, at most 150 characters."""
    if v.get('feed_title'): return v['feed_title_nl'] if LANG == 'nl' else v['feed_title']
    s = p['feed_title']
    for val in (v.get('options') or {}).values():
        x = FEED_OPT[LANG].get(val, val).replace('Ø ', '')
        if x.lower() not in s.lower(): s += ', ' + x
    if len(s) > 150: SEO_WARN.append(f'feed title {len(s)} > 150: {v["sku"]}')
    return s
def feed_desc(p, v):
    if not v.get('motorless'): return ' '.join(p['description'])
    # a fan cover without motor must never carry the airflow figures of the electric version
    if LANG in talen.NEW: return p['feed_desc_motorless']
    en = {'le-mans': 'Le Mans roof vent cover without motor. There is no fan and no electrical connection in it: air moves passively through the 230 mm roof opening. The cover is the same low shape as the electric Le Mans, 385 x 312 mm and 64 mm above the roof, and can be upgraded to the electric version later. Choose the 12V or 24V version if you want powered extraction.',
          'rooftop-round': 'Round roof vent cover without motor. There is no fan and no electrical connection in it: air moves passively through the 230 mm roof opening. The round cover measures 320 mm across, is 62 mm high and can be motorised later. Choose the 12V or 24V version if you want powered extraction.',
          'winglet': 'Winglet mini roof vent without motor. There is no fan and no electrical connection in it: air moves passively through an 80 mm hole in the roof. The low cover measures 230 x 196 mm and is 52 mm high. Choose the 12V version if you want powered extraction.'}
    nl = {'le-mans': 'Le Mans dakkap zonder motor. Er zit geen ventilator en geen stroomaansluiting in: lucht beweegt passief door de dakopening van 230 mm. De kap heeft dezelfde lage vorm als de elektrische Le Mans, 385 x 312 mm en 64 mm boven het dak, en is later om te bouwen naar de elektrische versie. Kies de 12V- of 24V-versie als je elektrisch wilt afzuigen.',
          'rooftop-round': 'Ronde dakkap zonder motor. Er zit geen ventilator en geen stroomaansluiting in: lucht beweegt passief door de dakopening van 230 mm. De ronde kap is 320 mm in doorsnee en 62 mm hoog en kan later van een motor worden voorzien. Kies de 12V- of 24V-versie als je elektrisch wilt afzuigen.',
          'winglet': 'Winglet mini-dakventiel zonder motor. Er zit geen ventilator en geen stroomaansluiting in: lucht beweegt passief door een gat van 80 mm in het dak. De lage kap meet 230 x 196 mm en is 52 mm hoog. Kies de 12V-versie als je elektrisch wilt afzuigen.'}
    return (nl if LANG == 'nl' else en)[p['id']]

def write_merchant_feed():
    """Google Merchant Center product feed (RSS 2.0 with the g: namespace), one file per language."""
    import xml.sax.saxutils as X
    items = []
    photo = lambda f: SITE_URL + '/' + (scene(f, 1400) if is_scene(f) else sq(f, 1400))
    for p in PRODUCTS:
        if p.get('quote_only'): continue
        oversize = p['category'] in BRAND['shipping'].get('oversize_categories', [])
        ship = ''.join(f"<g:shipping><g:country>{ISO[c]}</g:country><g:price>{(BRAND['shipping']['oversize_price'] if oversize else z['price']):.2f} EUR</g:price></g:shipping>" for z in _zones for c in z['countries'] if c in ISO)
        mapped = set((p.get('image_by_option') or {}).values())
        fits = [P[f]['name'] for f in p.get('fits', []) if f in P]
        compat = ({'en': ' Compatible with: ', 'nl': ' Compatibel met: ', 'de': ' Passend für: ', 'fr': ' Compatible avec : '}[LANG] + ', '.join(fits) + '.') if fits else ''
        for v in p['variants']:
            if v.get('price') is None or not buyable(v): continue  # only what the online checkout can really sell
            vi = variant_image_index(p, v); mi = vi if vi is not None else 0
            if vi is None and len(colours(p)) > 1: NO_PHOTO.add(v['sku']); continue  # Google wants the photo of this colour, not of another one
            more = [photo(f) for i, f in enumerate(p['images']) if i != mi and i not in mapped] + ([SITE_URL + '/' + opt(p['drawing'], 1400)] if p.get('drawing') else [])
            opts = v.get('options') or {}; sp = p.get('specs') or {}
            col = colour_of(opts) or re.sub(r' RAL \d+', '', colour_of(sp) or '')
            hl = [f for f in p['features'] if len(f) <= 150 and not (v.get('motorless') and _MOTOR_RX.search(f))][:5]
            wt = None if v.get('motorless') else (v.get('weight_kg') or p.get('weight_kg'))
            cat = GCAT_PRODUCT.get(p['id'], GCAT[p['category']])
            items.append(f"<item><g:id>{X.escape(v['sku'])}</g:id><g:item_group_id>{p['id']}</g:item_group_id><g:title>{X.escape(feed_title(p, v))}</g:title><g:description>{X.escape((feed_desc(p, v) + compat)[:4900])}</g:description><g:link>{variant_url(p, v, SITE_URL + '/' + PREFIX)}</g:link><g:image_link>{photo(p['images'][mi])}</g:image_link>" + ''.join(f'<g:additional_image_link>{u}</g:additional_image_link>' for u in more[:10]) + f"<g:availability>{'in_stock' if in_stock(v) else 'out_of_stock'}</g:availability><g:price>{v['price']:.2f} EUR</g:price><g:brand>{X.escape(p.get('brand') or 'Pegasus Depot')}</g:brand><g:mpn>{X.escape(v['sku'])}</g:mpn>" + (f"<g:gtin>{v['gtin']}</g:gtin>" if v.get('gtin') else "<g:identifier_exists>no</g:identifier_exists>") + f"<g:condition>new</g:condition><g:google_product_category>{cat}</g:google_product_category><g:product_type>{X.escape(CAT[p['category']]['name'])}</g:product_type>" + (f'<g:color>{X.escape(col)}</g:color>' if col else '') + (f'<g:product_weight>{wt:g} kg</g:product_weight>' if wt else '') + ship + (''.join(f'<g:product_highlight>{X.escape(x)}</g:product_highlight>' for x in hl) if len(hl) > 1 else '') + ''.join(f"<g:product_detail><g:attribute_name>{X.escape(k)}</g:attribute_name><g:attribute_value>{X.escape(str(val))}</g:attribute_value></g:product_detail>" for k, val in opts.items()) + "</item>")
    (ROOT / 'feeds').mkdir(exist_ok=True)
    if not items:  # nothing can be ordered online in this language yet: no feed
        (ROOT / f'feeds/google-merchant-{LANG}.xml').unlink(missing_ok=True); return
    (ROOT / f'feeds/google-merchant-{LANG}.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel><title>Pegasus Depot</title><link>' + SITE_URL + '/' + PREFIX + '</link><description>' + X.escape(tr('Vehicle ventilation, roof hatches and LED lighting') if LANG in talen.NEW else 'Vehicle ventilation, roof hatches and LED lighting') + '</description>' + ''.join(items) + '</channel></rss>\n', encoding='utf-8')

_LASTMOD = {}
def lastmod(u):
    """Date of the last commit that changed this page; today for a page that changed in this build. Two git calls for the whole site."""
    import subprocess
    if not _LASTMOD:
        git = lambda *a: subprocess.run(['git', '-c', 'core.quotepath=off', *a], cwd=ROOT, capture_output=True, text=True).stdout
        try:
            day = ''
            for x in git('log', '--format=@%cs', '--name-only', '--', '*.html').splitlines():
                if x.startswith('@'): day = x[1:]
                elif x: _LASTMOD.setdefault(x, day)
            for x in git('status', '--porcelain', '--untracked-files=all', '--', '*.html').splitlines(): _LASTMOD[x[3:].strip('"')] = BUILD_DATE
        except Exception: pass
        _LASTMOD.setdefault('', BUILD_DATE)
    return _LASTMOD.get(u, BUILD_DATE)

def write_sitemap(urls):
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE_URL}/{u[:-len("index.html")] if u.endswith("index.html") else u}</loc><lastmod>{lastmod(u)}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /build.py\nDisallow: /src/\nDisallow: /data/\nDisallow: /checkout.html\nDisallow: /thank-you.html\nSitemap: {SITE_URL}/sitemap.xml\n')
    (ROOT / 'CNAME').write_text(BRAND['domain'] + '\n')

_lid = [0]
def write_llms():
    """German and French part of llms.txt, between two markers, so it follows the pages and the request mode."""
    f = ROOT / 'llms.txt'
    if not f.exists(): return
    if not talen.NEW:
        s = f.read_text(encoding='utf-8')
        if '<!-- de-fr: build.py -->' in s: f.write_text(re.sub(r'\n*<!-- de-fr: build\.py -->[\s\S]*?<!-- /de-fr -->\n*', '\n', s), encoding='utf-8')
        return
    kop = {'de': ('## Deutsch', 'Deutscher Shop: Dachlüfter, Dachluken aus Glas, Innenventile und Zubehör für Wohnmobil, Kastenwagen, Pferdeanhänger, Bus und Rettungswagen. Preise inkl. 21 % niederländischer MwSt.',
                  'Lieferung nach Deutschland und Österreich zurzeit auf Anfrage, Antwort innerhalb eines Werktags per E-Mail.', 'Versand nach Deutschland und Österreich {z} pro Bestellung, eine Dachluke {l}, 2 bis 3 Werktage nach Versand.'),
           'fr': ('## Français', 'Boutique en français : ventilateurs de toit, trappes de toit vitrées, bouches intérieures et accessoires pour camping-car, fourgon, van à chevaux, autocar et ambulance. Prix TTC avec 21 % de TVA néerlandaise.',
                  'Livraison en France pour l’instant sur demande, réponse sous un jour ouvré par e-mail.', 'Livraison en France {z} par commande, une trappe de toit {l}, 2 à 3 jours ouvrés après expédition.')}
    out = []
    for c in talen.NEW:
        x = talen.L[c]; b = talen._base(c); k = kop[c]
        out += [k[0], '', k[1] + ' ' + (k[2] if talen.home(c) in talen.closed(c) else k[3].format(z=b['zone_eu1'], l=b['luik'])), '']
        pages = ['index.html', 'shop.html'] + [f'products/{i}.html' for i in ('le-mans', 'le-mans-ll', 'winglet', 'turbo-ii', 'roof-hatch-manual-large', 'roof-hatch-electric-large')] + ['glass-roof-hatch-van-camper-970x530.html', 'bus-coach-roof-hatch-970x530.html', 'spare-parts.html'] + [f"vehicles/{v['id']}.html" for v in VEHICLES] + [f"blog/{Path(a['_file']).stem}.html" for a in talen.SNAP['BLOG']] + ['shipping-returns.html', 'contact.html']
        for q in pages:
            if q not in x['paden']: continue
            h = (ROOT / talen.path_of(c, q)); h = h / 'index.html' if h.is_dir() else h
            if not h.exists(): continue
            t = h.read_text(encoding='utf-8'); ti = H.unescape(re.search(r'<title>(.*?)</title>', t)[1]); d = H.unescape(re.search(r'<meta name="description" content="([^"]*)', t)[1])
            out.append(f"- [{ti}]({SITE_URL}/{talen.path_of(c, q)}): {d}")
        out.append('')
    s = f.read_text(encoding='utf-8'); part = '<!-- de-fr: build.py -->\n' + '\n'.join(out) + '<!-- /de-fr -->'
    if '<!-- de-fr: build.py -->' in s: s = re.sub(r'<!-- de-fr: build\.py -->[\s\S]*?<!-- /de-fr -->', lambda m: part, s)
    else: s = s.rstrip() + '\n\n' + part + '\n'
    f.write_text(s, encoding='utf-8')
def label_ids(html):
    def f(m):
        tag = m.group(3)
        ex = re.search(r'\bid="([^"]+)"', tag)
        if ex:
            return f'<label for="{ex.group(1)}">{m.group(1)}</label><{m.group(2)}{tag}'
        _lid[0] += 1
        i = f'f{_lid[0]}'
        return f'<label for="{i}">{m.group(1)}</label><{m.group(2)} id="{i}"{tag}'
    return re.sub(r'<label>([^<]+)</label><(input|select|textarea)\b([^>]*)', f, html)

# ---------------------------------------------------------------- main
SEO_WARN = []; SEO_TITLES = {}; SHOP_ALL = list(PRODUCTS)
def fixed_page(name, slug, **fill):
    """German and French: a page that is written in full in data/<lang>/paginas/ (title and description from meta.json)."""
    return simple_page(slug, 'x', 'x' * 120, talen.fixed(name, LANG, **fill))
def in_between(html, start, end):
    a = html.index(start); return '<!--/vast-->' + html[a:html.index(end, a)] + '<!--vast-->'
def main():
    talen.setup(globals())
    # site.css has a part for two languages /*{twee}*/ and a part for four /*{vier}*/: only the right one goes out
    _css = re.sub(r'/\*\{%s\}\*/[\s\S]*?/\*\{/%s\}\*/\n?' % (('twee', 'twee') if talen.NEW else ('vier', 'vier')), '', (ROOT / 'src/site.css').read_text(encoding='utf-8'))
    (ROOT / 'assets/css/site.css').write_text(re.sub(r'/\*\{/?(?:twee|vier)\}\*/\n?', '', _css), encoding='utf-8')
    if talen.NEW: shutil.copy(ROOT / 'src/letters.css', ROOT / 'assets/css/letters.css')
    else:
        for f in ('assets/css/letters.css', 'assets/js/catalog-de.js', 'assets/js/catalog-fr.js', 'feeds/google-merchant-de.xml', 'feeds/google-merchant-fr.xml'): (ROOT / f).unlink(missing_ok=True)
    shutil.copy(ROOT / 'src/site.js', ROOT / 'assets/js/site.js')
    og = scene(P['le-mans']['images'][2], 1200)
    shutil.copy(ROOT / og, IMG_OUT / 'og-default.webp')
    urls = []
    skip_map = set()  # pages of the new languages that do not belong in the sitemap
    def w(path, html, request=None):
        html = label_ids(html)
        if LANG in talen.NEW:
            canon = path[len(PREFIX):]; html = talen.page(html, LANG, canon, request); path = talen.path_of(LANG, canon)
            if path.endswith('/'): path += 'index.html'
            if canon in ('checkout.html', 'thank-you.html'): skip_map.add(path)
        else: canon = talen.canon_of(path, LANG)
        if LANG == 'nl':
            html = translate_html(html)
            # nl/ pages share the root assets; page links stay relative inside nl/
            html = re.sub(r'((?:src|href|poster)=")(?:\.\./)*assets/', r'\1/assets/', html)
            html = re.sub(r"(url\(')(?:\.\./)*assets/", r"\1/assets/", html)
            html = html.replace('/assets/js/catalog.js?', '/assets/js/catalog-nl.js?')
            html = re.sub(re.escape(SITE_URL) + r'/(?!nl/|assets/|icon-|favicon|apple-touch|site\.webmanifest|sitemap)', SITE_URL + '/nl/', html)
        html = re.sub(r'<!--/?raw-->', '', html)
        html = talen.links(html, canon, LANG)
        html = add_img_dims(html, path)
        if 'name="robots" content="noindex' not in html and path != '404.html':
            _t = H.unescape((re.search(r'<title>(.*?)</title>', html) or [None, ''])[1])
            _d = H.unescape((re.search(r'<meta name="description" content="([^"]*)"', html) or [None, ''])[1])
            SEO_TITLES.setdefault(_t, []).append(path)
            if len(_t) > 60: SEO_WARN.append(f'title {len(_t)} > 60: {path}')
            if not 110 <= len(_d) <= 160: SEO_WARN.append(f'description {len(_d)} outside 110-160: {path}')
            _vis = H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>', '', html)))
            if '\u2014' in _vis or '\u2014' in _t + _d: SEO_WARN.append(f'em-dash (house rule): {path}')
            if LANG in talen.NEW and '\u2013' in _vis and '\u2013' in H.unescape(re.sub(r'<[^>]+>|<script\b[\s\S]*?</script>', ' ', html.replace('>\u2013<', '><'))): SEO_WARN.append(f'en-dash: {path}')
            if LANG == 'nl' and ', en ' in _vis: SEO_WARN.append(f'", en" in Dutch text (house rule): {path}')
        if path == '404.html':
            html = re.sub(r'(href|src)="(?!https?:|mailto:|tel:|data:|#|/)', r'\1="/', html).replace('data-root=""', 'data-root="/"').replace('data-pages=""', 'data-pages="/"')
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / path).write_text(html, encoding='utf-8'); urls.append(path)
    build_pages(w)
    write_catalog_js(); write_shopify_csv(); write_merchant_feed()
    en_urls = list(urls)
    apply_nl(); urls.clear()
    build_pages(w); write_catalog_js(); write_merchant_feed()
    if UNTRANSLATED:
        (ROOT / 'exports').mkdir(exist_ok=True)
        json.dump(dict(sorted(UNTRANSLATED.items(), key=lambda x: -x[1])), open(ROOT / 'exports/untranslated-nl.json', 'w'), indent=1, ensure_ascii=False)
        print(f'NL: {len(UNTRANSLATED)} untranslated strings, see exports/untranslated-nl.json')
    nl_urls = list(urls); new_urls = []
    for code in talen.NEW:
        talen.apply(code); urls.clear()
        build_pages(w); write_catalog_js(); write_merchant_feed(); new_urls += urls
    write_llms()
    (ROOT / 'exports').mkdir(exist_ok=True)
    if talen.NEW: json.dump({'zonder vertaling': talen.MISS, 'links zonder pagina': talen.LOST}, open(ROOT / 'exports/untranslated-de-fr.json', 'w'), indent=1, ensure_ascii=False)
    for code in talen.NEW:
        if talen.MISS[code]: print(f'{code.upper()}: {len(talen.MISS[code])} texts without a translation, see exports/untranslated-de-fr.json')
    # stale pages (renamed blog slugs) must not linger in the published tree
    all_urls = en_urls + nl_urls + new_urls
    for d in ('blog', 'nl/blog', 'de', 'de/ratgeber', 'fr', 'fr/guides'):
        for f in (ROOT / d).glob('*.html'):
            if str(f.relative_to(ROOT)) not in all_urls: f.unlink()
    write_sitemap([u for u in all_urls if not u.endswith(('checkout.html', 'thank-you.html', '404.html')) and u not in skip_map])
    SEO_WARN.extend(f'duplicate title "{t}": {", ".join(v)}' for t, v in SEO_TITLES.items() if len(v) > 1)
    for x in SEO_WARN: print('SEO', x)
    if UNBUYABLE: print('SHOPIFY: no variant id in data/shopify-map.json, left out of the Product offers (cart goes to contact):', ', '.join(sorted(UNBUYABLE)))
    print(f'German and French shop: {"ON, " + talen.VERKOOP if talen.NEW else "off (talen_aan in data/markets.json)"}')
    print(f'Built {len(en_urls)} + {len(nl_urls)} + {len(new_urls)} pages (English, Dutch, German and French), {len(SHOP_ALL)} products, {len(VEHICLES)} vehicle pages.')

def build_pages(w):
    urls = []
    w(PREFIX + 'index.html', page_index())
    w(PREFIX + 'shop.html', page_shop())
    for p in PRODUCTS: w(f'{PREFIX}products/{p["id"]}.html', page_product(p), talen.request_mode(LANG, p) if LANG in talen.NEW else None)
    for v in VEHICLES: w(f'{PREFIX}vehicles/{v["id"]}.html', page_vehicle(v))
    w(PREFIX + hub.url(hub.VAN), hub.page_van()); w(PREFIX + hub.url(hub.BUS), hub.page_bus()); w(PREFIX + hub.url(hub.PARTS), hub.page_parts())
    w(PREFIX + 'about.html', page_about()); w(PREFIX + 'trade.html', page_trade()); w(PREFIX + 'contact.html', page_contact())
    if BLOG:
        w(PREFIX + 'blog.html', page_blog())
        for a in BLOG: w(f'{PREFIX}blog/{a["slug"]}.html', page_post(a))
    if LANG in talen.NEW:  # terms, privacy, withdrawal and shipping follow the rules of the country, so they are not translations
        w(PREFIX + 'shipping-returns.html', fixed_page('versand', 'shipping-returns.html', landen=in_between(page_shipping(), '<div class="table-wrap">', '<ul class="post-list"')))
        w(PREFIX + 'terms.html', fixed_page('agb', 'terms.html')); w(PREFIX + 'privacy.html', fixed_page('datenschutz', 'privacy.html')); w(PREFIX + 'legal-notice.html', fixed_page('impressum', 'legal-notice.html'))
        w(PREFIX + 'withdraw.html', fixed_page('widerruf', 'withdraw.html', formulier=in_between(page_withdraw(), '<div class="info-card" id="wd">', '<h2 class="h3" style="margin:36px 0 10px">What happens next')))
    else:
        w(PREFIX + 'shipping-returns.html', page_shipping()); w(PREFIX + 'terms.html', page_terms()); w(PREFIX + 'privacy.html', page_privacy())
        w(PREFIX + withdraw_page(), page_withdraw())
    w(PREFIX + 'checkout.html', page_checkout()); w(PREFIX + 'thank-you.html', page_thanks())
    if LANG != 'en': return
    w('404.html', page_404())
    if not talen.NEW: w('de/dachluefter-le-mans.html', page_de_lemans())
    # retired product URLs keep a noindex stub that forwards to the nearest live page
    (ROOT / 'bundles').mkdir(exist_ok=True)
    for old, target in list(RETIRED.items()) + [('bundles/' + k, t) for k, t in KIT_REDIRECTS.items()]:
        pre = '' if old == '__bundles__' else '../'
        (ROOT / ('bundles.html' if old == '__bundles__' else (old + '.html' if old.startswith('bundles/') else f'products/{old}.html'))).write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Pegasus Depot</title><meta name="robots" content="noindex,nofollow"><meta http-equiv="refresh" content="0; url={pre}{target}"><link rel="canonical" href="{SITE_URL}/{target}"></head><body><p>This product is no longer listed. <a href="{pre}{target}">Continue to the shop</a>.</p></body></html>')

if __name__ == '__main__':
    main()
