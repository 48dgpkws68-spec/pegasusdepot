"""Roof hatch landing pages (van/camper and bus/coach) and the spare parts page, English and Dutch.
Called from build.py. All sizes come from data/catalog.json and the hatch data sheets; prices are read, never typed.
Text here is written per language, so it is wrapped in <!--raw--> markers and skipped by translate_html()."""
import json, re

class _G:
    def __init__(s, ns): object.__setattr__(s, 'ns', ns)
    def __getattr__(s, k): return s.ns[k]
b = None
def setup(ns):
    global b; b = _G(ns)

VAN, BUS, PARTS = 'glass-roof-hatch-van-camper-970x530.html', 'bus-coach-roof-hatch-970x530.html', 'spare-parts.html'
PAGES_NL = {VAN: 'glazen-dakluik-camper-bestelbus-970x530.html', BUS: 'dakluik-bus-touringcar-970x530.html', PARTS: 'onderdelen.html'}
def url(page): return PAGES_NL[page] if b.LANG == 'nl' else page
def T(en, nl): return nl if b.LANG == 'nl' else en
def raw(h): return '<!--raw-->' + h + '<!--/raw-->'
def eur(n): return b.money(n)
def price(pid): return b.price_from(b.P[pid])
def over(): return b.BRAND['shipping']['oversize_price']

HATCHES = ['roof-hatch-manual-large', 'roof-hatch-manual-small', 'roof-hatch-electric-large', 'roof-hatch-electric-small']
# opening in the roof with the tolerance from the data sheets (length, extra, width, extra, outer frame)
SIZE = {'large': (970, 10, 530, 5, 1080, 640), 'small': (530, 5, 530, 5, 640, 640)}

def tpl(size):
    L, _, B = SIZE[size][:3]
    if b.LANG in b.talen.NEW: return 'assets/templates/' + b.talen.L[b.LANG]['winkel']['mal'].format(L=L, B=B)
    return 'assets/templates/' + T(f'roof-hatch-cut-out-template-{L}x{B}.pdf', f'zaagmal-dakluik-{L}x{B}.pdf')

def buy(pid, place, label=None, cls='btn-gold', r=''):
    v = b.P[pid]['variants'][0]
    if not b.in_stock(v):
        return f'<a class="btn {cls}" href="{r}contact.html?levertijd={v["sku"]}">{T("Ask for the delivery time", "Vraag de levertijd")}</a>'
    return f'<button class="btn {cls}" data-add-sku="{v["sku"]}" data-product="{pid}" data-umami-event="koopknop-klik" data-umami-event-plek="{place}" data-umami-event-sku="{v["sku"]}">{label or T("Add to cart", "In winkelwagen")} {b.ICON["bag"]}</button>'

def delivery():
    return b.hol(T('In the Netherlands and Belgium the next working day, in Germany, France, Austria, Luxembourg and Denmark in 2 to 3 working days, in the rest of the EU in 3 to 5 working days.',
                   'In Nederland en België de volgende werkdag, in Duitsland, Frankrijk, Oostenrijk, Luxemburg en Denemarken in 2 tot 3 werkdagen, in de rest van de EU in 3 tot 5 werkdagen.'),
                 T('We ship again from Monday 4 January: the Netherlands and Belgium on 5 January, other EU countries 2 to 5 working days after dispatch.',
                   'We verzenden weer vanaf maandag 4 januari: Nederland en België op 5 januari, andere EU-landen 2 tot 5 werkdagen na verzending.'))

# ---------------------------------------------------------------- drawings (own work, sizes from the data sheets)
_n = [0]
def _svg(vb, label, body):
    _n[0] += 1; i = _n[0]  # own marker and pattern id per drawing
    s = f'<svg class="draw" viewBox="0 0 {vb}" role="img" aria-label="{b.esc(label)}" xmlns="http://www.w3.org/2000/svg"><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0 1.5 9 5 0 8.5z" fill="#111214"/></marker><pattern id="ht" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="#EEEAE2"/><path d="M0 0v12" stroke="#9C7B3E" stroke-width="2.4"/></pattern></defs>{body}</svg>'
    return s.replace('id="ah"', f'id="ah{i}"').replace('#ah)', f'#ah{i})').replace('id="ht"', f'id="ht{i}"').replace('#ht)', f'#ht{i})')
def _dim(x1, y1, x2, y2, txt, tx, ty, anchor='middle', rot=''):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#111214" stroke-width="1.6" marker-start="url(#ah)" marker-end="url(#ah)"/><text x="{tx}" y="{ty}" text-anchor="{anchor}"{rot}>{txt}</text>'
def draw_plan():
    # 1 mm = 0.56 px
    k = .56; fx, fy, fw, fh = 70, 70, 1080 * k, 640 * k; cx, cy, cw, ch = fx + 55 * k, fy + 55 * k, 970 * k, 530 * k
    body = (f'<rect x="{fx}" y="{fy}" width="{fw:.0f}" height="{fh:.0f}" rx="{135*k:.0f}" fill="#fff" stroke="#111214" stroke-width="2"/>'
            f'<rect x="{cx:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{ch:.0f}" rx="{80*k:.0f}" fill="#F6EFDF" stroke="#9C7B3E" stroke-width="4"/>'
            + _dim(fx, 40, fx + fw, 40, T('outer frame 1080 mm', 'buitenframe 1080 mm'), fx + fw / 2, 28)
            + _dim(cx, cy + 118, cx + cw, cy + 118, T('opening 970 mm', 'opening 970 mm'), cx + cw / 2, cy + 106)
            + _dim(cx + 150, cy, cx + 150, cy + ch, '530 mm', cx + 164, cy + ch - 60, 'start')
            + _dim(fx + fw + 32, fy, fx + fw + 32, fy + fh, '640 mm', fx + fw + 58, fy + fh / 2, 'middle', f' transform="rotate(90 {fx + fw + 58:.0f} {fy + fh / 2:.0f})"')
            + f'<text x="{cx + cw - 36:.0f}" y="{cy + ch - 34:.0f}" text-anchor="end" fill="#7d6130">R80</text>'
            + f'<text x="{fx + fw / 2:.0f}" y="{fy + fh + 40:.0f}" text-anchor="middle" class="s">{T("55 mm of frame on the roof on every side", "aan elke kant ligt 55 mm frame op het dak")}</text>')
    return _svg('760 480', T('Top view: opening 970 x 530 mm with 80 mm corner radius inside an outer frame of 1080 x 640 mm', 'Bovenaanzicht: opening 970 x 530 mm met hoekstraal 80 mm in een buitenframe van 1080 x 640 mm'), body)
def draw_section():
    body = ('<rect x="20" y="230" width="150" height="80" fill="url(#ht)" stroke="#111214" stroke-width="2"/><rect x="590" y="230" width="150" height="80" fill="url(#ht)" stroke="#111214" stroke-width="2"/>'
            '<path d="M116 230v-10h38v-44h452v44h38v10z" fill="#D9DBDE" stroke="#111214" stroke-width="2"/><rect x="190" y="230" width="380" height="1" fill="none"/>'
            '<rect x="146" y="164" width="468" height="12" rx="4" fill="#2A2F36"/>'
            '<path d="M126 310h508v16q0 8-8 8H134q-8 0-8-8z" fill="#ECEDEF" stroke="#111214" stroke-width="2"/>'
            + _dim(170, 268, 590, 268, T('opening 970 mm', 'opening 970 mm'), 380, 256)
            + _dim(60, 176, 60, 230, '40 mm', 72, 160, 'middle')
            + _dim(700, 230, 700, 310, '30 – 70 mm'.replace(' – ', T(' to ', ' tot ')), 740, 366, 'end')
            + f'<text x="380" y="70" text-anchor="middle">{T("tinted safety glass", "getint veiligheidsglas")}</text><path d="M380 82V160" stroke="#9C7B3E" stroke-width="2"/>'
            + f'<text x="200" y="130" text-anchor="middle">{T("outer frame", "buitenframe")}</text><path d="M200 140V196" stroke="#9C7B3E" stroke-width="2"/>'
            + f'<text x="20" y="350" text-anchor="start">{T("roof", "dak")}</text>'
            + f'<text x="380" y="378" text-anchor="middle">{T("inner frame, from below", "binnenframe, van onderaf")}</text><path d="M380 354V326" stroke="#9C7B3E" stroke-width="2"/>'
            + f'<text x="380" y="428" text-anchor="middle" class="s">{T("Diagram, not to scale. Glass raised at both ends: 84 mm.", "Schema, niet op schaal. Glas aan beide kanten omhoog: 84 mm.")}</text>')
    return _svg('760 440', T('Cross-section of the hatch in a roof of 30 to 70 mm thick, closed height 40 mm above the roof', 'Doorsnede van het luik in een dak van 30 tot 70 mm dik, gesloten 40 mm hoog boven het dak'), body)
def draw_compare():
    k = .42; y = 40
    body = (f'<rect x="16" y="{y}" width="{530*k:.0f}" height="{530*k:.0f}" rx="{80*k:.0f}" fill="#fff" stroke="#111214" stroke-width="3"/><rect x="310" y="{y}" width="{970*k:.0f}" height="{530*k:.0f}" rx="{80*k:.0f}" fill="#F6EFDF" stroke="#9C7B3E" stroke-width="4"/>'
            f'<text x="{16+265*k:.0f}" y="{y+118}" text-anchor="middle">530 x 530</text><text x="{16+265*k:.0f}" y="{y+146}" text-anchor="middle" class="s">0,28 m²</text><text x="{310+485*k:.0f}" y="{y+118}" text-anchor="middle">970 x 530</text><text x="{310+485*k:.0f}" y="{y+146}" text-anchor="middle" class="s">0,51 m²</text>'
            f'<text x="380" y="{y+530*k+44:.0f}" text-anchor="middle" class="s">{T("Openings drawn to the same scale", "Openingen op dezelfde schaal getekend")}</text>')
    if b.LANG == 'en': body = body.replace('0,28', '0.28').replace('0,51', '0.51')
    return _svg('760 320', T('The 530 x 530 mm opening next to the 970 x 530 mm opening, same scale', 'De opening van 530 x 530 mm naast die van 970 x 530 mm, zelfde schaal'), body)

# ---------------------------------------------------------------- size check
CORNER_EN = '<p>Look at the corners too: the hatch is made for round corners with a radius of 80 mm. If yours are square, send us a photo first.</p>'
CORNER_NL = '<p>Kijk ook naar de hoeken: het luik is gemaakt voor ronde hoeken met een straal van 80 mm. Zijn ze recht, stuur dan eerst een foto.</p>'
def fit_tool(place, r=''):
    def o(key, html): return f'<div class="fit-out" data-fit="{key}" hidden>{html}</div>'
    c = f'{r}contact.html'
    big, small = eur(price('roof-hatch-manual-large')), eur(price('roof-hatch-manual-small'))
    btn_l = buy('roof-hatch-manual-large', place + '-meethulp', T(f'970 x 530 hatch, {big}', f'Luik 970 x 530, {big}'), r=r)
    btn_s = buy('roof-hatch-manual-small', place + '-meethulp', T(f'530 x 530 hatch, {small}', f'Luik 530 x 530, {small}'), r=r)
    ask = f'<a class="btn btn-dark" data-fit-link href="{c}">{T("Send us these sizes", "Stuur ons deze maten")}</a>'
    outs = ''.join([
        o('empty', f'<p>{T("Fill in a length and a width in millimetres.", "Vul een lengte en een breedte in millimeters in.")}</p>'),
        o('hole-large', T('<b>Your hole is the right size for the 970 x 530 hatch.</b><p>The opening may be 970 to 980 mm long and 530 to 535 mm wide. The outer frame needs a flat strip of at least 55 mm all round, so 1080 x 640 mm in total.</p>' + CORNER_EN,
                          '<b>Je gat heeft de juiste maat voor het luik van 970 x 530.</b><p>De opening mag 970 tot 980 mm lang en 530 tot 535 mm breed zijn. Het buitenframe heeft rondom een vlakke strook van minstens 55 mm nodig, samen dus 1080 x 640 mm.</p>' + CORNER_NL) + f'<div class="fit-btns">{btn_l}</div>'),
        o('hole-small', T('<b>Your hole is the right size for the 530 x 530 hatch.</b><p>The opening may be 530 to 535 mm in both directions. The outer frame needs a flat area of 640 x 640 mm.</p>' + CORNER_EN,
                          '<b>Je gat heeft de juiste maat voor het luik van 530 x 530.</b><p>De opening mag in beide richtingen 530 tot 535 mm zijn. Het buitenframe heeft een vlak stuk van 640 x 640 mm nodig.</p>' + CORNER_NL) + f'<div class="fit-btns">{btn_s}</div>'),
        o('enlarge', T('<b>Your hole is too small, but you can make it bigger.</b><ul><li data-fit-small>For the 530 x 530 hatch: <span data-n="sl"></span> mm longer and <span data-n="sb"></span> mm wider.</li><li>For the 970 x 530 hatch: <span data-n="ll"></span> mm longer and <span data-n="lb"></span> mm wider.</li></ul><p>Check first that no roof beam, rib or cable runs through the part you cut away and that the outer frame lies flat all round.</p>',
                       '<b>Je gat is te klein, maar je kunt het groter maken.</b><ul><li data-fit-small>Voor het luik van 530 x 530: <span data-n="sl"></span> mm langer en <span data-n="sb"></span> mm breder.</li><li>Voor het luik van 970 x 530: <span data-n="ll"></span> mm langer en <span data-n="lb"></span> mm breder.</li></ul><p>Kijk eerst of er geen dakbalk, ribbel of kabel door het stuk loopt dat je wegzaagt en of het buitenframe rondom vlak ligt.</p>') + f'<div class="fit-btns"><span data-fit-small>{btn_s}</span>{btn_l}</div>'),
        o('hole-big', T('<b>Your hole is too big to fit a hatch directly.</b><p>The largest opening for our hatches is 980 x 535 mm. Send us the sizes and a photo and we will tell you honestly whether it can be solved.</p>',
                        '<b>Je gat is te groot om er direct een luik in te zetten.</b><p>De grootste opening voor onze luiken is 980 x 535 mm. Stuur ons de maten en een foto, dan zeggen we eerlijk of het op te lossen is.</p>') + f'<div class="fit-btns">{ask}</div>'),
        o('roof-large', T('<b>The 970 x 530 hatch fits on this flat area.</b><p>Its outer frame is 1080 x 640 mm. The 530 x 530 hatch (640 x 640 mm) fits too, if you want a smaller one.</p>',
                          '<b>Het luik van 970 x 530 past op dit vlakke stuk.</b><p>Het buitenframe is 1080 x 640 mm. Wil je een kleiner luik, dan past dat van 530 x 530 (640 x 640 mm) ook.</p>') + f'<div class="fit-btns">{btn_l}{btn_s}</div>'),
        o('roof-small', T('<b>The 530 x 530 hatch fits on this flat area.</b><p>Its outer frame is 640 x 640 mm. For the 970 x 530 hatch you need 1080 x 640 mm.</p>',
                          '<b>Het luik van 530 x 530 past op dit vlakke stuk.</b><p>Het buitenframe is 640 x 640 mm. Voor het luik van 970 x 530 heb je 1080 x 640 mm nodig.</p>') + f'<div class="fit-btns">{btn_s}</div>'),
        o('roof-none', T(f'<b>This flat area is too small for a hatch.</b><p>The smallest outer frame is 640 x 640 mm. A <a href="{r}shop.html?cat=rooftop-ventilators">roof fan</a> needs a round hole of only 80 to 230 mm.</p>',
                         f'<b>Dit vlakke stuk is te klein voor een luik.</b><p>Het kleinste buitenframe is 640 x 640 mm. Een <a href="{r}shop.html?cat=rooftop-ventilators">dakventilator</a> heeft een rond gat van maar 80 tot 230 mm nodig.</p>')),
        o('t-thin', T('<p class="fit-t"><b>Roof thinner than 30 mm:</b> build a rim of wood or aluminium around the opening, so that roof sheet, rim and ceiling panel together are 30 to 70 mm thick.</p>',
                      '<p class="fit-t"><b>Dak dunner dan 30 mm:</b> maak een rand van hout of aluminium rond de opening, zodat dakplaat, rand en plafondplaat samen 30 tot 70 mm dik zijn.</p>')),
        o('t-ok', T('<p class="fit-t"><b>Roof thickness:</b> fine, the hatch clamps in 30 to 70 mm.</p>', '<p class="fit-t"><b>Dakdikte:</b> goed, het luik klemt in 30 tot 70 mm.</p>')),
        o('t-thick', T('<p class="fit-t"><b>Roof thicker than 70 mm:</b> the inner frame no longer reaches. Trim the inside around the opening to 70 mm or less, or send us your sizes.</p>',
                       '<p class="fit-t"><b>Dak dikker dan 70 mm:</b> het binnenframe komt dan niet ver genoeg. Maak de binnenkant rond de opening 70 mm of dunner, of stuur ons je maten.</p>')),
        o('t-none', T('<p class="fit-t"><b>Roof thickness:</b> measure this too before you order. It must be 30 to 70 mm.</p>', '<p class="fit-t"><b>Dakdikte:</b> meet die ook voordat je bestelt. Het dak moet 30 tot 70 mm dik zijn.</p>')),
        o('cm', T('<p class="fit-t">You entered centimetres, we calculated with <span data-n="L"></span> x <span data-n="B"></span> mm<span data-fit-thcm> and a roof thickness of <span data-n="T"></span> mm</span>.</p>', '<p class="fit-t">Je vulde centimeters in, we rekenden met <span data-n="L"></span> x <span data-n="B"></span> mm<span data-fit-thcm> en een dakdikte van <span data-n="T"></span> mm</span>.</p>')),
        o('t-cm', T('<p class="fit-t"><b>Roof thickness:</b> you entered <span data-n="R"></span>. Is that in centimetres? Then your roof is <span data-n="T"></span> mm thick. Enter that number and check again.</p>', '<p class="fit-t"><b>Dakdikte:</b> je vulde <span data-n="R"></span> in. Bedoel je centimeters? Dan is je dak <span data-n="T"></span> mm dik. Vul dat getal in en controleer opnieuw.</p>')),
    ])
    return f'''<form class="fit" id="fit" data-place="{place}" novalidate>
<fieldset class="fit-mode"><legend>{T("What do you have?", "Wat heb je?")}</legend><label class="fit-r"><input type="radio" name="mode" value="hole" checked><span>{T("A hole in the roof", "Een gat in het dak")}</span></label><label class="fit-r"><input type="radio" name="mode" value="roof"><span>{T("A closed roof", "Een dicht dak")}</span></label></fieldset>
<div class="fit-row"><div class="field"><label for="fit-l"><span data-m="hole">{T("Length of the hole", "Lengte van het gat")}</span><span data-m="roof" hidden>{T("Length of the flat area", "Lengte van het vlakke stuk")}</span></label><input id="fit-l" name="l" inputmode="decimal" placeholder="970" autocomplete="off"></div><div class="field"><label for="fit-b"><span data-m="hole">{T("Width of the hole", "Breedte van het gat")}</span><span data-m="roof" hidden>{T("Width of the flat area", "Breedte van het vlakke stuk")}</span></label><input id="fit-b" name="b" inputmode="decimal" placeholder="530" autocomplete="off"></div><div class="field"><label for="fit-t">{T("Roof thickness", "Dakdikte")}</label><input id="fit-t" name="t" inputmode="decimal" placeholder="40" autocomplete="off"></div></div>
<button class="btn btn-dark btn-block">{T("Check my sizes", "Controleer mijn maten")}</button><p class="muted fit-note">{T("In millimetres. Measure the bare edge of the hole, not the old cover.", "In millimeters. Meet de kale rand van het gat, niet de oude kap.")}</p>
<div class="fit-res" id="fit-res" aria-live="polite">{outs}</div></form>'''

def holes_table():
    fit_l, fit_s = T('970 x 530 hatch', 'luik 970 x 530'), T('530 x 530 hatch', 'luik 530 x 530')
    rows = [('970 x 530', T('Fits directly', 'Past direct'), fit_l), ('530 x 530', T('Fits directly', 'Past direct'), fit_s),
            ('500 x 500', T('Cut 30 mm longer and 30 mm wider', 'Zaag 30 mm langer en 30 mm breder'), fit_s),
            ('400 x 400', T('Cut 130 mm longer and 130 mm wider', 'Zaag 130 mm langer en 130 mm breder'), fit_s),
            ('700 x 500', T('Cut 270 mm longer and 30 mm wider', 'Zaag 270 mm langer en 30 mm breder'), fit_l),
            ('900 x 600', T('Does not fit: wider than 535 mm', 'Past niet: breder dan 535 mm'), T('ask us first', 'vraag het ons eerst'))]
    return f'<table class="spec-table holes"><thead><tr><th>{T("Hole in the roof", "Gat in het dak")}</th><th>{T("What you do", "Wat je doet")}</th><th>{T("Hatch", "Luik")}</th></tr></thead><tbody>' + ''.join(f'<tr><td><b>{a}</b></td><td>{x}</td><td>{h}</td></tr>' for a, x, h in rows) + '</tbody></table>'

def card_btn(pid, place, r=''):
    # an electric hatch does not work without control unit 30-6000: choose with or without on the product page
    if 'electric' in pid:
        return f'<a class="btn btn-dark btn-block" href="{r}products/{pid}.html" data-umami-event="luikhub-klik" data-umami-event-plek="{place}-elektrisch">{T("View electric", "Bekijk elektrisch")}</a><p class="hc-unit">{eur(round(price(pid) + price("control-unit"), 2))} {T("with control unit", "met bedieningsunit")}</p>'
    return buy(pid, place + "-tabel", cls="btn-dark btn-block", r=r)
def hatch_cards(place, r=''):
    out = ''
    lines = {'roof-hatch-manual-large': [T('Opening 970 x 530 mm', 'Opening 970 x 530 mm'), T('Outer frame 1080 x 640 mm', 'Buitenframe 1080 x 640 mm'), T('Hand-operated, no wiring', 'Handbediend, geen bedrading'), T('Break-glass hammer included', 'Noodhamer erbij'), T('About 14 kg', 'Ongeveer 14 kg')],
             'roof-hatch-manual-small': [T('Opening 530 x 530 mm', 'Opening 530 x 530 mm'), T('Outer frame 640 x 640 mm', 'Buitenframe 640 x 640 mm'), T('Hand-operated, no wiring', 'Handbediend, geen bedrading'), T('For light and air', 'Voor licht en lucht'), T('About 8.5 kg', 'Ongeveer 8,5 kg')],
             'roof-hatch-electric-large': [T('Opening 970 x 530 mm', 'Opening 970 x 530 mm'), T('Outer frame 1080 x 640 mm', 'Buitenframe 1080 x 640 mm'), T('Electric, 24V', 'Elektrisch, 24V'), T('Break-glass hammer included', 'Noodhamer erbij'), T('Needs control unit 30-6000', 'Bedieningsunit 30-6000 nodig')],
             'roof-hatch-electric-small': [T('Opening 530 x 530 mm', 'Opening 530 x 530 mm'), T('Outer frame 640 x 640 mm', 'Buitenframe 640 x 640 mm'), T('Electric, 24V', 'Elektrisch, 24V'), T('For light and air', 'Voor licht en lucht'), T('Needs control unit 30-6000', 'Bedieningsunit 30-6000 nodig')]}
    nm = {'roof-hatch-manual-large': T('970 x 530, manual', '970 x 530, handbediend'), 'roof-hatch-manual-small': T('530 x 530, manual', '530 x 530, handbediend'), 'roof-hatch-electric-large': T('970 x 530, electric', '970 x 530, elektrisch'), 'roof-hatch-electric-small': T('530 x 530, electric', '530 x 530, elektrisch')}
    for pid in HATCHES:
        p = b.P[pid]
        out += f'<article class="hcard"><a href="{r}products/{pid}.html"><img src="{r}{b.sq(p["images"][0], 700)}" alt="{b.esc(p["name"])}" loading="lazy"></a><h3><a href="{r}products/{pid}.html">{nm[pid]}</a></h3><p class="hc-sku">{T("Article no.", "Artikelnr.")} {p["variants"][0]["sku"]}</p><ul>{"".join(f"<li>{x}</li>" for x in lines[pid])}</ul><div class="hc-price"><b>{eur(price(pid))}</b> <small>{T("incl. VAT", "incl. btw")}</small><em>{eur(b.ex_from(p))} {T("ex VAT", "excl. btw")}</em></div>{card_btn(pid, place, r)}<a class="hc-more" href="{r}products/{pid}.html">{T("Drawing and details", "Tekening en details")}</a></article>'
    return f'<div class="hcards">{out}</div>'

def templates_block(r=''):
    return (f'<div class="tpl"><div>{b.ICON["ruler"]}</div><div><b>{T("Cut-out template at full size (PDF, A4)", "Zaagmal op ware grootte (PDF, A4)")}</b><p>{T("Print at 100% and check the 100 mm line on every sheet. Lay the supplied outer frame on the roof before you cut: always go by the frame you received, not by the paper.", "Print op 100% en meet de lijn van 100 mm op elk vel na. Leg het meegeleverde buitenframe op het dak voordat je zaagt: ga uit van het frame dat je hebt ontvangen, niet van het papier.")}</p>'
            f'<p class="tpl-l"><a href="{r}{tpl("large")}" target="_blank" rel="noopener" data-umami-event="zaagmal-download" data-umami-event-maat="970">{T("Template 970 x 530 mm, 14 sheets", "Zaagmal 970 x 530 mm, 14 vellen")}</a><a href="{r}{tpl("small")}" target="_blank" rel="noopener" data-umami-event="zaagmal-download" data-umami-event-maat="530">{T("Template 530 x 530 mm, 8 sheets", "Zaagmal 530 x 530 mm, 8 vellen")}</a></p></div></div>')

def drawings_block(r=''):
    return f'<div class="draws"><figure>{draw_plan()}<figcaption>{T("Top view of the 970 x 530 hatch. The opening may be up to 10 mm longer and 5 mm wider, never smaller.", "Bovenaanzicht van het luik van 970 x 530. De opening mag tot 10 mm langer en 5 mm breder zijn, nooit kleiner.")}</figcaption></figure><figure>{draw_section()}<figcaption>{T("Cross-section. The outer frame lies on the roof, the inner frame closes the edge from below.", "Doorsnede. Het buitenframe ligt op het dak, het binnenframe dekt de rand van onderaf af.")}</figcaption></figure></div>'

def OPENS():
    return {'q': T('How far does the hatch open?', 'Hoe ver gaat het luik open?'),
            'a': T('The glass comes up about 44 mm, at the front, at the rear or at both ends. It does not swing open like a door. It is made for light and ventilation, not for looking out over the roof.',
                   'Het glas komt ongeveer 44 mm omhoog, aan de voorkant, aan de achterkant of aan allebei. Het klapt niet helemaal open. Het is gemaakt voor licht en ventilatie, niet om met je hoofd door het dak te kijken.')}
def steps_html(items): return '<ol class="steps">' + ''.join(f'<li><b>{t}</b><span>{x}</span></li>' for t, x in items) + '</ol>'

def sec(cls, eyebrow, h2, body, sid=''): return f'<section class="section--tight {cls}"{f" id={chr(34)}{sid}{chr(34)}" if sid else ""}><div class="wrap"><div class="sec-head"><div><div class="eyebrow">{eyebrow}</div><h2 class="h2">{h2}</h2></div></div>{body}</div></section>'

def _ld(page, title, desc, faq, pid='roof-hatch-manual-large'):
    u = f'{b.SITE_URL}/{b.PREFIX}{url(page)}'
    first = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', b.product_ld(b.P[pid]), re.S)[1].replace('<\\/', '</'))
    out = [first] if first.get('@type') == 'Product' else []
    out.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": b.SITE_URL + '/' + b.PREFIX}, {"@type": "ListItem", "position": 2, "name": b.CAT['roof-hatches']['name'], "item": f"{b.SITE_URL}/shop.html?cat=roof-hatches"}, {"@type": "ListItem", "position": 3, "name": title, "item": u}]})
    if faq: out.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q['q'], "acceptedAnswer": {"@type": "Answer", "text": q['a']}} for q in faq]})
    return ''.join(b.jsonld(x) for x in out)

def guide(slug, label, r=''):
    s = b.SLUG_NL.get(slug, slug) if b.LANG == 'nl' else slug
    return f'<a class="glink" href="{r}blog/{s}.html"><span>{label}</span>{b.ICON["arrow"]}</a>'

def zone(i): return next(z['price'] for z in b._zones if z['id'] == i)
def ship_q():
    q = T('What does shipping cost and how long does it take?', 'Wat kost de verzending en hoe lang duurt het?')
    a = T(f'One roof hatch ships for {eur(over())} to every EU country, so the 970 x 530 manual hatch comes to {eur(price("roof-hatch-manual-large") + over())} including VAT, delivered. Outside the holiday break it arrives the next working day in the Netherlands and Belgium, in 2 to 3 working days in Germany, France, Austria, Luxembourg and Denmark and in 3 to 5 working days in the rest of the EU. Order control unit 30-6000 with it and the normal rate is added once: {eur(zone("nl"))} in the Netherlands, up to {eur(zone("eu"))} in the rest of the EU. For two hatches you see the exact amount at checkout. Outside the EU we send a quote first.',
          f'Eén dakluik kost {eur(over())} verzending naar elk EU-land. Het handbediende luik van 970 x 530 kost dus {eur(price("roof-hatch-manual-large") + over())} inclusief btw, thuisbezorgd. Buiten de feestdagen is het de volgende werkdag in Nederland en België, in 2 tot 3 werkdagen in Duitsland, Frankrijk, Oostenrijk, Luxemburg en Denemarken en in 3 tot 5 werkdagen in de rest van de EU. Bestel je bedieningsunit 30-6000 erbij, dan komt daar één keer het gewone tarief bij: {eur(zone("nl"))} in Nederland tot {eur(zone("eu"))} in de rest van de EU. Bij twee luiken zie je het exacte bedrag bij het afrekenen. Buiten de EU sturen we eerst een offerte.')
    return {'q': q, 'a': a}

# ---------------------------------------------------------------- van and camper
def page_van():
    pid = 'roof-hatch-manual-large'; p = b.P[pid]; place = 'luik-camper'; pr = price(pid)
    title = T('Glass Roof Hatch 970 x 530 mm for Van and Camper', 'Glazen dakluik 970 x 530 mm voor camper en bestelbus')
    desc = T(f'Glass roof hatch for a 97 x 53 cm opening in a van, camper or horse truck: {eur(pr)}, shipping {eur(over())} across the EU. Check your sizes and print the template.',
             f'Glazen dakluik voor een gat van 97 x 53 cm in camper, bestelbus of paardenwagen: {eur(pr)}, verzending {eur(over())} in de EU. Controleer je maten.')
    faq = [
        {'q': T('Is 970 x 530 mm the size of the hole or of the hatch?', 'Is 970 x 530 mm de maat van het gat of van het luik?'),
         'a': T('Of the hole. You cut 970 x 530 mm with a corner radius of 80 mm. The data sheet allows 970 to 980 mm in length and 530 to 535 mm in width. The outer frame on the roof is 1080 x 640 mm. The clear passage is much smaller than the hole, because the operating parts sit at both short ends. On our drawing it is about 760 x 500 mm for the large hatch and 325 x 500 mm for the small one. Ask us for the exact size if you need to climb through it.',
                'Van het gat. Je zaagt 970 x 530 mm met een hoekstraal van 80 mm. Volgens het productblad mag de opening 970 tot 980 mm lang en 530 tot 535 mm breed zijn. Het buitenframe op het dak is 1080 x 640 mm. De vrije doorgang is duidelijk kleiner dan het gat, omdat aan beide korte kanten de bediening zit. Op onze tekening is dat ongeveer 760 x 500 mm bij het grote luik en 325 x 500 mm bij het kleine. Vraag ons de exacte maat als je erdoorheen moet kunnen.')},
        OPENS(),
        {'q': T('Does it fit a panel van with ribs in the roof?', 'Past het op een bestelbus met ribbels in het dak?'),
         'a': T('Yes, if you first make a flat base. The outer frame needs an area of 1080 x 640 mm that is flat all round. Where ribs cross that area, a flat subframe or filled ribs are needed, so that the frame does not bend and rain cannot get under it.',
                'Ja, als je eerst een vlakke ondergrond maakt. Het buitenframe heeft een stuk van 1080 x 640 mm nodig dat rondom vlak is. Lopen er ribbels door dat stuk, dan is een vlak onderframe nodig of moeten de ribbels worden opgevuld. Zo buigt het frame niet en komt er geen regen onder.')},
        {'q': T('My roof is only a steel sheet. Is that a problem?', 'Mijn dak is alleen een stalen plaat. Is dat een probleem?'),
         'a': T('Not if you build it up. The hatch is made for roofs of 30 to 70 mm. In a van you glue a rim of wood or aluminium to the inside of the roof around the opening, so that roof sheet, rim and ceiling panel together reach that thickness.',
                'Niet als je het dak opdikt. Het luik is gemaakt voor daken van 30 tot 70 mm. In een bestelbus lijm je binnen een rand van hout of aluminium rond de opening, zodat dakplaat, rand en plafondplaat samen die dikte halen.')},
        {'q': T('Is there a blind or a fly screen in it?', 'Zit er een verduistering of hor in?'),
         'a': T('No. The hatch comes without a blind and without a fly screen and we do not sell them for this model. The glass is tinted dark: it lets through 17% of the light, 16% of the heat and 6% of the UV.',
                'Nee. Het luik komt zonder verduistering en zonder hor en die verkopen we voor dit model ook niet. Het glas is wel donker getint: het laat 17% van het licht, 16% van de warmte en 6% van de uv door.')},
        {'q': T('Does the hatch need power?', 'Heeft het luik stroom nodig?'),
         'a': T('The manual hatch does not. You open it from inside with the handles at the two short ends. The electric versions run on 24V and always need control unit 30-6000. For a 12V camper that means a converter, which we supply on request.',
                'Het handbediende luik niet. Je opent het van binnenuit met de handgrepen aan de twee korte kanten. De elektrische versies werken op 24V en hebben altijd bedieningsunit 30-6000 nodig. Voor een camper op 12V komt daar een omvormer bij, die leveren we op aanvraag.')},
        {'q': T('How high does it stand on the roof?', 'Hoe hoog steekt het boven het dak uit?'),
         'a': T('Closed 40 mm above the roof. With the glass raised at both ends it is 84 mm.', 'Gesloten 40 mm boven het dak. Met het glas aan beide kanten omhoog is het 84 mm.')},
        {'q': T('Do I need an inspection after fitting it?', 'Moet mijn voertuig na het inbouwen gekeurd worden?'),
         'a': T('That depends on your country and on what your vehicle is registered as. Ask your inspection body before you cut. The glass is approved as vehicle safety glass under ECE 43R.',
                'Dat hangt af van je land en van hoe je voertuig geregistreerd staat. Vraag het na bij de keuringsinstantie voordat je zaagt. Het glas is goedgekeurd als veiligheidsglas voor voertuigen volgens ECE 43R.')},
        ship_q()]
    top = f'''<section class="section--tight ivory"><div class="wrap"><div class="crumbs light-crumbs" style="padding:0 0 18px"><a href="/{b.PREFIX}">Home</a> / <a href="shop.html?cat=roof-hatches">{T("Roof hatches", "Dakluiken")}</a> / <span>970 x 530 {T("van and camper", "camper en bestelbus")}</span></div>
<div class="split hub-top"><div class="hub-pics"><img class="hub-main" src="{b.sq(p["images"][0], 1100)}" alt="{T("Glass roof hatch 970 x 530 mm, seen from inside", "Glazen dakluik 970 x 530 mm, van binnenuit gezien")}" fetchpriority="high"><img src="assets/img/roof-hatch-living-area-640.webp" alt="{T("Roof hatches fitted in the ceiling of a vehicle with living area", "Dakluiken ingebouwd in het plafond van een voertuig met woongedeelte")}" loading="lazy"><img src="{b.sq("assets/media/90-6000-DG-LUS-foto2.jpg", 700)}" alt="{T("Corner of the inner frame, seen up close", "Hoek van het binnenframe van dichtbij")}" loading="lazy"></div>
<div><div class="eyebrow">{T("For a 97 x 53 cm opening", "Voor een gat van 97 x 53 cm")}</div><h1 class="h1" style="margin:12px 0 14px">{T("Glass roof hatch 970 x 530 mm for your van or camper", "Glazen dakluik 970 x 530 mm voor je camper of bestelbus")}</h1>
<div class="hub-price"><b>{eur(pr)}</b><span>{T("incl. VAT", "incl. btw")} · {eur(b.ex_from(p))} {T("ex VAT", "excl. btw")}</span></div>
<p class="hub-ship">{T(f"Plus {eur(over())} shipping to every EU country: <b>{eur(pr + over())} delivered</b>.", f"Plus {eur(over())} verzending naar elk EU-land: <b>{eur(pr + over())} thuisbezorgd</b>.")} {delivery()}</p>
<div class="fit-btns">{buy(pid, place + "-boven", cls="btn-gold btn-lg")}<a class="btn btn-ghost btn-lg" href="#fit-check">{T("Does it fit my roof?", "Past het in mijn dak?")}</a></div>
<p class="lead hub-lead">{T("Real tinted safety glass in a pre-drilled frame, opened by hand from inside. The glass comes up about 44 mm for ventilation, it does not swing open. Made for bus roofs, just as useful in a camper, a panel van, a horse truck or a trailer.", "Echt getint veiligheidsglas in een voorgeboord frame, met de hand te openen van binnenuit. Het glas komt ongeveer 44 mm omhoog om te ventileren, het klapt niet open. Gemaakt voor busdaken, net zo handig in een camper, bestelbus, paardenwagen of trailer.")}</p>
<ul class="checks"><li>{b.ICON['check']}<div><b>{T("Opening 970 x 530 mm, corners R80", "Opening 970 x 530 mm, hoeken R80")}</b>{T("For roofs of 30 to 70 mm thick.", "Voor daken van 30 tot 70 mm dik.")}</div></li><li>{b.ICON['check']}<div><b>{T("Dark glass, approved under ECE 43R", "Donker glas, goedgekeurd volgens ECE 43R")}</b>{T("Lets through 17% light, 16% heat and 6% UV.", "Laat 17% licht, 16% warmte en 6% uv door.")}</div></li><li>{b.ICON['check']}<div><b>{T("Complete with frames, gaskets and emergency hammer", "Compleet met frames, afdichtingen en noodhamer")}</b>{T("Article number 90-6000-DG-LUS, about 14 kg.", "Artikelnummer 90-6000-DG-LUS, ongeveer 14 kg.")}</div></li><li>{b.ICON['check']}<div><b>{T("30 days to return it unused", "30 dagen om ongebruikt terug te sturen")}</b>{T("With 2 years of warranty.", "Met 2 jaar garantie.")}</div></li></ul></div></div></div></section>'''
    fit = sec('', T('Size check', 'Meethulp'), T('Does it fit your roof?', 'Past het in je dak?'), f'<div class="fit-grid"><div>{fit_tool(place)}</div><div><h3 class="h4" style="margin-bottom:10px">{T("Common holes at a glance", "Veelvoorkomende gaten op een rij")}</h3>{holes_table()}<p class="muted" style="font-size:14px;margin-top:12px;line-height:1.6">{T("The hatch covers the edge of the hole with 55 mm of frame on every side. If your hole has square corners or an odd shape, send us a photo first.", "Het luik dekt de rand van het gat aan elke kant af met 55 mm frame. Heeft je gat rechte hoeken of een vreemde vorm, stuur dan eerst een foto.")} <a href="contact.html" style="text-decoration:underline">{T("Ask us", "Stel je vraag")}</a>.</p></div></div>', 'fit-check')
    draw = sec('ivory', T('Drawings', 'Tekeningen'), T('The sizes you cut by.', 'De maten waar je op zaagt.'), drawings_block() + templates_block())
    cards = sec('', T('Four hatches', 'Vier luiken'), T('Large or small, by hand or electric.', 'Groot of klein, met de hand of elektrisch.'), hatch_cards(place) + f'<div class="cmp">{draw_compare()}<p>{T("The large hatch gives almost twice the opening of the small one and costs only", "Het grote luik geeft bijna twee keer zoveel opening als het kleine en kost maar")} {eur(round(pr - price("roof-hatch-manual-small"), 2))} {T("more. The small one is the better choice when there is no flat area of 1080 mm, for example between solar panels or roof rails.", "meer. Het kleine luik is beter als je geen vlak stuk van 1080 mm hebt, bijvoorbeeld tussen zonnepanelen of dakrails.")}</p></div>')
    box = f'''<div class="inout"><div class="info-card"><h3 class="h4">{T("In the box", "Zit erbij")}</h3><ul class="checks" style="margin-top:14px"><li>{b.ICON['check']}<div>{T("Glass panel with handles at both short ends", "Glasplaat met handgrepen aan beide korte kanten")}</div></li><li>{b.ICON['check']}<div>{T("Outer frame with pre-drilled mounting holes", "Buitenframe met voorgeboorde montagegaten")}</div></li><li>{b.ICON['check']}<div>{T("Inner frame that finishes the ceiling edge", "Binnenframe dat de rand van het plafond afwerkt")}</div></li><li>{b.ICON['check']}<div>{T("Gaskets", "Afdichtingen")}</div></li><li>{b.ICON['check']}<div>{T("Emergency hammer", "Noodhamer")}</div></li></ul></div>
<div class="info-card"><h3 class="h4">{T("Not in the box", "Zit er niet bij")}</h3><ul class="nolist"><li>{T("Blind and fly screen: not available for this hatch", "Verduistering en hor: niet verkrijgbaar voor dit luik")}</li><li>{T("Sealant, suited to the material of your roof", "Kit, passend bij het materiaal van je dak")}</li><li>{T("A rim or flat subframe for a thin or ribbed roof", "Een rand of vlak onderframe voor een dun of geribbeld dak")}</li><li>{T("A 12V motor: electric hatches run on 24V", "Een 12V-motor: elektrische luiken werken op 24V")}</li></ul></div></div>'''
    st = steps_html([
        (T('Choose the place', 'Kies de plek'), T('Find a flat area of 1080 x 640 mm without beams, cables or furniture below it. Lay the outer frame on the roof and look at it from inside too.', 'Zoek een vlak stuk van 1080 x 640 mm zonder balken, kabels of kasten eronder. Leg het buitenframe op het dak en kijk ook van binnenuit.')),
        (T('Check the thickness', 'Controleer de dikte'), T('Roof sheet, insulation and ceiling panel together must be 30 to 70 mm around the opening. Build a rim if it is less.', 'Dakplaat, isolatie en plafondplaat moeten samen rond de opening 30 tot 70 mm zijn. Is het minder, maak dan een rand.')),
        (T('Mark and cut', 'Teken af en zaag'), T('Mark 970 x 530 mm with corners of 80 mm radius. Cut on the line or up to 5 mm outside it, never inside.', 'Teken 970 x 530 mm af met hoeken van 80 mm straal. Zaag op de lijn of iets erbuiten, nooit erbinnen.')),
        (T('Protect the edge', 'Bescherm de rand'), T('Remove burrs and swarf, treat bare steel against rust and seal cut wood.', 'Verwijder bramen en zaagsel, behandel kaal staal tegen roest en maak gezaagd hout dicht.')),
        (T('Fix the outer frame', 'Zet het buitenframe vast'), T('Clean and degrease, apply an unbroken bead of sealant and screw or bond the frame down evenly.', 'Maak schoon en vetvrij, breng een ononderbroken rups kit aan en schroef of lijm het frame gelijkmatig vast.')),
        (T('Finish inside and test', 'Werk binnen af en test'), T('Fit the inner frame from below, let the sealant cure and test with a garden hose before you drive.', 'Monteer het binnenframe van onderaf, laat de kit uitharden en test met een tuinslang voordat je gaat rijden.'))])
    st = st.replace(T('Cut on the line or up to 5 mm outside it, never inside.', 'Zaag op de lijn of iets erbuiten, nooit erbinnen.'), T('The finished opening may be up to 980 x 535 mm, never smaller than 970 x 530.', 'De opening mag uiteindelijk hooguit 980 x 535 mm zijn en nooit kleiner dan 970 x 530.'))
    build = sec('ivory', T('Fitting', 'Inbouwen'), T('From closed roof to daylight in six steps.', 'Van dicht dak naar daglicht in zes stappen.'), st + box + f'<p class="muted" style="margin-top:18px;font-size:14.5px;line-height:1.65">{T("Replacing an old skylight? On many skylights the inner frame also holds the outside in place. Only take it off when it is dry, measure the bare edge of the hole and fit it again straight away. Do not drive with a loose inner frame. Never cut a hole in a roof before? Then have a camper or body workshop do it.", "Een oud dakraam vervangen? Bij veel dakramen houdt het binnenframe ook de buitenkant vast. Haal het alleen los als het droog is, meet de kale rand van het gat en zet het direct weer vast. Rijd niet met een los binnenframe. Nog nooit een gat in een dak gezaagd? Laat het dan door een camper- of carrosseriebedrijf doen.")}</p>')
    fq = sec('', T('Questions', 'Vragen'), T('What van and camper owners ask.', 'Wat eigenaren van campers en bestelbussen vragen.'), b.faq_block(faq))
    more = sec('ivory', T('Read on', 'Verder lezen'), T('Before you get the saw out.', 'Voordat je de zaag pakt.'), '<div class="glinks">' + guide('replace-a-camper-roof-vent-measure-the-cut-out-and-choose-the-size', T('Replace a camper roof vent: measure the hole', 'Dakluik van je camper vervangen: zo meet je het gat')) + guide('van-conversion-ventilation-checklist-before-you-cut-the-roof', T('Checklist before you cut the roof of your van', 'Checklist voordat je in het dak van je bus zaagt')) + guide('roof-vent-leaking-causes-and-how-to-seal-it', T('Roof hatch leaking? Find the cause', 'Dakluik lekt? Zo vind je de oorzaak')) + f'<a class="glink" href="{url(PARTS)}"><span>{T("Glass, gaskets and handles by article number", "Glas, rubbers en handgrepen op artikelnummer")}</span>{b.ICON["arrow"]}</a><a class="glink" href="{url(BUS)}"><span>{T("Roof hatch for a bus or coach", "Dakluik voor bus of touringcar")}</span>{b.ICON["arrow"]}</a><a class="glink" href="vehicles/campers.html"><span>{T("Everything for ventilation in your camper", "Alles voor ventilatie in je camper")}</span>{b.ICON["arrow"]}</a></div>')
    h = b.head(title + ' · Pegasus Depot', desc, 0, p['images'][0], url(VAN), preload=b.sq(p['images'][0], 1100))
    return h + _ld(VAN, title, desc, faq) + b.header(0) + raw(top + fit + draw + cards + build + fq + more) + b.footer(0)

# ---------------------------------------------------------------- bus and coach
def page_bus():
    m, e, cu = 'roof-hatch-manual-large', 'roof-hatch-electric-large', 'control-unit'; place = 'luik-bus'; pm, pe, pc = price(m), price(e), price(cu)
    title = T('Bus Roof Hatch 970 x 530 mm, Manual or Electric', 'Dakluik bus 970 x 530 mm, handbediend of 24V')
    desc = T(f'Glass roof hatch 970 x 530 mm for bus and coach, hammer included. Manual {eur(pm)}, electric 24V {eur(pe)}. From stock in the Netherlands, {eur(over())} EU shipping.',
             f'Glazen dakluik 970 x 530 mm voor bus en touringcar, noodhamer erbij. Handbediend {eur(pm)}, elektrisch 24V {eur(pe)}. Verzending {eur(over())} in de EU.')
    faq = [
        {'q': T('Is this hatch an emergency exit?', 'Is dit luik een nooduitgang?'),
         'a': T('The data sheet calls the 970 x 530 hatch an emergency exit according to directive 2001/85/EC and a break-glass hammer is included. That directive was repealed in 2014. New buses now follow UN Regulation 107 and we have no certificate for that regulation. The clear passage is about 760 x 500 mm, measured on our drawing. Ask your inspection body whether the hatch counts as an emergency exit in your bus before you order.',
                'Het productblad noemt het luik van 970 x 530 een nooduitgang volgens richtlijn 2001/85/EG en er zit een noodhamer bij. Die richtlijn is in 2014 ingetrokken. Voor nieuwe bussen geldt nu VN-reglement 107 en een certificaat volgens dat reglement hebben we niet. De vrije doorgang is ongeveer 760 x 500 mm, gemeten op onze tekening. Vraag je keuringsinstantie voor je bestelt of het luik in jouw bus als nooduitgang telt.')},
        OPENS(),
        {'q': T('Can the 530 x 530 hatch be an emergency exit?', 'Kan het luik van 530 x 530 een nooduitgang zijn?'),
         'a': T('No. The small hatch is for light and air only.', 'Nee. Het kleine luik is alleen voor licht en lucht.')},
        {'q': T('Will it fit the hole of our old hatch?', 'Past het in het gat van ons oude luik?'),
         'a': T('If the bare hole is 970 to 980 mm long and 530 to 535 mm wide, yes. Remove the old inner frame and measure the edge itself, not the old frame. The roof must be 30 to 70 mm thick and flat over 1080 x 640 mm.',
                'Is het kale gat 970 tot 980 mm lang en 530 tot 535 mm breed, dan wel. Haal het oude binnenframe weg en meet de rand zelf, niet het oude frame. Het dak moet 30 tot 70 mm dik zijn en vlak over 1080 x 640 mm.')},
        {'q': T('What do I need for the electric version?', 'Wat heb ik nodig voor de elektrische versie?'),
         'a': T(f'The hatch and control unit 30-6000. One unit works for one or two hatches, so for two electric hatches you order one unit. The hatch is {eur(pe)} and the unit {eur(pc)}, including VAT.',
                f'Het luik en bedieningsunit 30-6000. Eén unit werkt voor één of twee luiken, dus bij twee elektrische luiken bestel je één unit. Het luik kost {eur(pe)} en de unit {eur(pc)}, inclusief btw.')},
        {'q': T('Our minibus is 12V. Can we use the electric hatch?', 'Onze minibus is 12V. Kan het elektrische luik dan?'),
         'a': T('Yes, with a 12V to 24V converter, which we supply on request. The manual hatch needs no power at all.', 'Ja, met een omvormer van 12V naar 24V, die leveren we op aanvraag. Het handbediende luik heeft helemaal geen stroom nodig.')},
        {'q': T('Can I order only the glass, a gasket or a handle?', 'Kan ik alleen het glas, een rubber of een handgreep bestellen?'),
         'a': T('Yes. The parts of our hatches have their own article numbers. You find them on the spare parts page and we answer with price and delivery time.', 'Ja. De onderdelen van onze luiken hebben een eigen artikelnummer. Je vindt ze op de onderdelenpagina en we antwoorden met prijs en levertijd.')},
        {'q': T('We need several hatches. Can we get an invoice first?', 'We hebben meerdere luiken nodig. Kan er eerst een factuur komen?'),
         'a': T('Yes. Send the number, your company name and VAT number and you receive a proforma invoice with the pallet price for shipping.', 'Ja. Stuur het aantal, je bedrijfsnaam en je btw-nummer, dan krijg je een proformafactuur met de palletprijs voor de verzending.')},
        ship_q()]
    top = f'''<section class="section--tight ivory"><div class="wrap"><div class="crumbs light-crumbs" style="padding:0 0 18px"><a href="/{b.PREFIX}">Home</a> / <a href="shop.html?cat=roof-hatches">{T("Roof hatches", "Dakluiken")}</a> / <span>970 x 530 {T("bus and coach", "bus en touringcar")}</span></div>
<div class="split hub-top"><div class="hub-pics"><img class="hub-main" src="{b.sq(b.P[e]["images"][0], 1100)}" alt="{T("Roof hatch 970 x 530 mm with dark glass, seen from above", "Dakluik 970 x 530 mm met donker glas, van bovenaf gezien")}" fetchpriority="high"><img src="{b.scene("assets/media/Jozef-1-scaled.webp", 900)}" alt="{T("Three roof hatches in the ceiling of a large vehicle", "Drie dakluiken in het plafond van een groot voertuig")}" loading="lazy"><img src="{b.sq("assets/media/noodhamer.jpg", 700)}" class="hub-con" alt="{T("Red break-glass hammer with holder", "Rode noodhamer met houder")}" loading="lazy"></div>
<div><div class="eyebrow">{T("For buses, coaches and minibuses", "Voor bussen, touringcars en minibussen")}</div><h1 class="h1" style="margin:12px 0 14px">{T("Bus roof hatch 970 x 530 mm, manual or electric", "Dakluik voor de bus: 970 x 530 mm, handbediend of elektrisch")}</h1>
<div class="hub-two"><div class="hub-opt"><b>{T("Manual", "Handbediend")}</b><span class="hc-sku">90-6000-DG-LUS</span><div class="hc-price"><b>{eur(pm)}</b> <small>{T("incl. VAT", "incl. btw")}</small><em>{eur(b.ex_from(b.P[m]))} {T("ex VAT", "excl. btw")}</em></div>{buy(m, place + "-boven", cls="btn-gold btn-block")}</div><div class="hub-opt"><b>{T("Electric 24V", "Elektrisch 24V")}</b><span class="hc-sku">90-6000-E</span><div class="hc-price"><b>{eur(pe)}</b> <small>{T("incl. VAT", "incl. btw")}</small><em>{T("plus control unit", "plus bedieningsunit")} {eur(pc)}</em></div><a class="btn btn-dark btn-block" href="products/{e}.html">{T("View electric", "Bekijk elektrisch")}</a></div></div>
<p class="hub-ship">{T(f"One hatch ships for {eur(over())} to every EU country.", f"Eén luik kost {eur(over())} verzending naar elk EU-land.")} {T(f"With the control unit the normal rate is added once: {eur(zone(chr(110)+chr(108)))} in the Netherlands, up to {eur(zone(chr(101)+chr(117)))} in the rest of the EU.", f"Met de bedieningsunit erbij komt één keer het gewone tarief: {eur(zone(chr(110)+chr(108)))} in Nederland tot {eur(zone(chr(101)+chr(117)))} in de rest van de EU.")} {delivery()} {T("Three or more hatches go on a pallet:", "Drie of meer luiken gaan op een pallet:")} <a href="trade.html#trade-form" style="text-decoration:underline">{T("ask for a proforma", "vraag een proforma aan")}</a>.</p>
<p class="lead hub-lead">{T("Daylight and fresh air for your passengers. By hand, or electric from the driver&rsquo;s seat with one control unit for two hatches.", "Daglicht en frisse lucht voor je passagiers. Met de hand, of elektrisch vanaf de bestuurdersstoel met één bedieningsunit voor twee luiken.")}</p></div></div></div></section>'''
    facts = sec('', T('Facts', 'Feiten'), T('What the data sheet says.', 'Wat er op het productblad staat.'), f'''<div class="facts"><table class="spec-table"><tbody>
<tr><th>{T("Opening in the roof", "Opening in het dak")}</th><td>970 x 530 mm, R80. {T("Length up to 10 mm more, width up to 5 mm more, never less.", "Lengte tot 10 mm meer, breedte tot 5 mm meer, nooit minder.")}</td></tr>
<tr><th>{T("Outer frame", "Buitenframe")}</th><td>1080 x 640 mm, {T("40 mm high, pre-drilled", "40 mm hoog, voorgeboord")}</td></tr>
<tr><th>{T("Roof thickness", "Dakdikte")}</th><td>{T("30 to 70 mm", "30 tot 70 mm")}</td></tr>
<tr><th>{T("Glass", "Glas")}</th><td>{T("Dark tinted, approved under ECE 43R. Light 17%, heat 16%, UV 6%.", "Donker getint, goedgekeurd volgens ECE 43R. Licht 17%, warmte 16%, uv 6%.")}</td></tr>
<tr><th>{T("Opens", "Gaat open")}</th><td>{T("About 44 mm up at the front, the rear or both. It does not swing open.", "Ongeveer 44 mm omhoog aan de voorkant, achterkant of allebei. Het klapt niet open.")}</td></tr>
<tr><th>{T("Clear passage", "Vrije doorgang")}</th><td>{T("About 760 x 500 mm, measured on our drawing", "Ongeveer 760 x 500 mm, gemeten op onze tekening")}</td></tr>
<tr><th>{T("Hammer", "Noodhamer")}</th><td>{T("Break-glass hammer included", "Meegeleverd, om het glas te breken")}</td></tr>
<tr><th>{T("Colour of the frame", "Kleur van het frame")}</th><td>{T("Grey", "Grijs")}</td></tr>
<tr><th>{T("Weight", "Gewicht")}</th><td>{T("About 14 kg (manual)", "Ongeveer 14 kg (handbediend)")}</td></tr></tbody></table>
<div class="info-card warn"><h3 class="h4">{T("Check the rules for your vehicle first", "Controleer eerst de regels voor jouw voertuig")}</h3><p>{T("The data sheet calls this hatch an emergency exit according to directive 2001/85/EC. That directive was repealed in 2014, new buses now follow UN Regulation 107. We have no certificate for that regulation. How many emergency exits you need, and where they must be, depends on the vehicle type, the number of passengers and the country. Ask your inspection body or body builder before you cut.", "Het productblad noemt dit luik een nooduitgang volgens richtlijn 2001/85/EG. Die richtlijn is in 2014 ingetrokken, voor nieuwe bussen geldt nu VN-reglement 107. Een certificaat volgens dat reglement hebben we niet. Hoeveel nooduitgangen nodig zijn en waar die moeten zitten, hangt af van het voertuigtype, het aantal passagiers en het land. Vraag het na bij je keuringsinstantie of carrosseriebouwer voordat je zaagt.")}</p></div></div>''')
    cmp_rows = [(T('Operation', 'Bediening'), T('Handles at both short ends, from inside', 'Handgrepen aan beide korte kanten, van binnenuit'), T('Buttons on the control unit, front and rear separately', 'Knoppen op de bedieningsunit, voor en achter apart')),
                (T('Wiring', 'Bedrading'), T('None', 'Geen'), T('24V, control unit 30-6000 (96 x 49 x 28 mm)', '24V, bedieningsunit 30-6000 (96 x 49 x 28 mm)')),
                (T('Closes by itself', 'Sluit vanzelf'), T('No', 'Nee'), T('Yes, when the ignition is switched off', 'Ja, als het contact uitgaat')),
                (T('Position visible to the driver', 'Stand zichtbaar voor de bestuurder'), T('No', 'Nee'), T('Yes, green LEDs on the control unit', 'Ja, groene leds op de bedieningsunit')),
                (T('One hatch, complete', 'Eén luik, compleet'), eur(pm), f'{eur(round(pe + pc, 2))} {T("with control unit", "met bedieningsunit")}'),
                (T('Two hatches, complete', 'Twee luiken, compleet'), eur(round(2 * pm, 2)), f'{eur(round(2 * pe + pc, 2))} {T("with one control unit", "met één bedieningsunit")}')]
    choose = sec('ivory', T('Manual or electric', 'Handbediend of elektrisch'), T('Can the driver reach it?', 'Kan de bestuurder erbij?'), f'<div class="table-wrap"><table class="spec-table two"><thead><tr><th></th><th>{T("Manual", "Handbediend")}</th><th>{T("Electric", "Elektrisch")}</th></tr></thead><tbody>' + ''.join(f'<tr><th>{a}</th><td>{x}</td><td>{y}</td></tr>' for a, x, y in cmp_rows) + f'</tbody></table></div><p class="muted" style="margin-top:14px;font-size:14.5px;line-height:1.65">{T("Prices include 21% VAT and exclude shipping. In a minibus the driver can walk to the hatch, so manual is usually enough. In a coach with a hatch front and rear, electric saves a walk down the aisle at every shower.", "Prijzen zijn inclusief 21% btw en exclusief verzending. In een minibus loopt de bestuurder zo naar het luik, dan is handbediend meestal genoeg. In een touringcar met een luik voorin en achterin scheelt elektrisch bij elke bui een wandeling door het gangpad.")}</p>')
    fit = sec('', T('Replace or new', 'Vervangen of nieuw'), T('Check your sizes before you order.', 'Controleer je maten voordat je bestelt.'), f'<div class="fit-grid"><div>{fit_tool(place)}</div><div><h3 class="h4" style="margin-bottom:14px">{T("Replacing an old hatch", "Een oud luik vervangen")}</h3>' + steps_html([
        (T('Measure the bare hole', 'Meet het kale gat'), T('Take off the old inner frame, in dry weather and with the vehicle parked, because it often holds the outside in place. Measure length, width and both diagonals from edge to edge and fit it again.', 'Haal het oude binnenframe weg, bij droog weer en stilstaand, want vaak houdt het ook de buitenkant vast. Meet lengte, breedte en beide diagonalen van rand tot rand en zet het weer vast.')),
        (T('Measure the roof', 'Meet het dak'), T('Read the thickness on all four sides, including the headlining.', 'Lees de dikte af aan alle vier de kanten, inclusief de hemelbekleding.')),
        (T('Look for damage', 'Kijk of er schade is'), T('Rust, soft wood or old filler around the hole must be repaired first.', 'Roest, zacht hout of oude plamuur rond het gat moet je eerst herstellen.')),
        (T('Dry-fit the new frame', 'Pas het nieuwe frame droog'), T('Only then degrease, seal and fix the outer frame. Finish from inside and test with water.', 'Daarna pas ontvetten, kitten en het buitenframe vastzetten. Werk binnen af en test met water.'))]) + '</div></div>', 'fit-check')
    draw = sec('ivory', T('Drawings', 'Tekeningen'), T('Sizes for the workshop.', 'Maten voor de werkplaats.'), drawings_block() + templates_block())
    cards = sec('', T('The range', 'Het aanbod'), T('Four hatches, one control unit.', 'Vier luiken, één bedieningsunit.'), hatch_cards(place) + f'<div class="cu"><img src="{b.sq(b.P[cu]["images"][0], 400)}" alt="{b.esc(b.P[cu]["name"])}" loading="lazy"><div><b><a href="products/{cu}.html">{T("Control unit 30-6000", "Bedieningsunit 30-6000")}</a></b><p>{T("For one or two electric hatches, 24V. The hatch can still be opened for ventilation when the ignition is off.", "Voor één of twee elektrische luiken, 24V. Ook met het contact uit kun je het luik nog openen om te ventileren.")}</p></div><div class="hc-price"><b>{eur(pc)}</b> <small>{T("incl. VAT", "incl. btw")}</small></div>{buy(cu, place + "-unit", cls="btn-dark")}</div>')
    biz = sec('ivory', T('Workshop and fleet', 'Werkplaats en wagenpark'), T('Several buses? Ask for a proforma invoice.', 'Meerdere bussen? Vraag een proformafactuur aan.'), f'<div class="fit-grid"><div><p class="lead">{T("Send us the number of hatches, your company name and VAT number. Within one working day you receive a proforma invoice with prices ex VAT and the shipping cost per pallet.", "Stuur ons het aantal luiken, je bedrijfsnaam en je btw-nummer. Binnen één werkdag krijg je een proformafactuur met prijzen exclusief btw en de verzendkosten per pallet.")} {b.hol("", T("During the holiday break it can take longer.", "Rond de feestdagen kan het langer duren."))}</p><p style="margin-top:18px"><a class="btn btn-gold" href="trade.html#trade-form" data-umami-event="zakelijk-luikpagina">{T("Request a proforma", "Vraag een proforma aan")} {b.ICON["arrow"]}</a></p></div><div class="glinks one">' + f'<a class="glink" href="{url(PARTS)}#hatch"><span>{T("Glass, gaskets, handles and hammer by article number", "Glas, rubbers, handgrepen en noodhamer op artikelnummer")}</span>{b.ICON["arrow"]}</a>' + guide('roof-hatch-530-vs-970-which-size-for-your-bus-or-coach', T('530 or 970: which size for your bus?', '530 of 970: welke maat voor je bus?')) + guide('roof-hatch-buying-guide-manual-vs-electric-emergency-exit', T('Manual or electric: the buying guide', 'Handbediend of elektrisch: de koopgids')) + f'<a class="glink" href="{url(VAN)}"><span>{T("Roof hatch for a van or camper", "Dakluik voor camper of bestelbus")}</span>{b.ICON["arrow"]}</a></div></div>')
    fq = sec('', T('Questions', 'Vragen'), T('What workshops and operators ask.', 'Wat werkplaatsen en vervoerders vragen.'), b.faq_block(faq))
    h = b.head(title + ' · Pegasus Depot', desc, 0, b.P[e]['images'][0], url(BUS), preload=b.sq(b.P[e]['images'][0], 1100))
    return h + _ld(BUS, title, desc, faq, e) + b.header(0) + raw(top + facts + choose + fit + draw + cards + biz + fq) + b.footer(0)

# ---------------------------------------------------------------- spare parts by article number
SHOP_LM = ['v12-valve', 'flower-power', 'rotating-valve-300', 'grill-large', 'switch-round', 'switch-square', 'switch-fan', 'speedcontrol', 'snowfilter', 'seal-foam']
# (article number, English, Dutch, fits English, fits Dutch). Numbers and fit come from the parts lists behind the products; no prices here.
ASK_FAN = [
    ('80-0045', 'Motor 12V with thermal fuse', 'Motor 12V met thermische zekering', 'Le Mans 02-2200 and Round 02-0200, white or black', 'Le Mans 02-2200 en Round 02-0200, wit of zwart'),
    ('80-0055', 'Motor 24V with thermal fuse', 'Motor 24V met thermische zekering', 'Le Mans 02-2300 and Round 02-0300, white or black', 'Le Mans 02-2300 en Round 02-0300, wit of zwart'),
    ('V-1170', 'Fan blade Ø 218 mm, for an 8 mm shaft', 'Fanblad Ø 218 mm, voor een as van 8 mm', 'Le Mans and Round, 12V and 24V', 'Le Mans en Round, 12V en 24V'),
    ('V-1040-9010', 'Cover, white', 'Kap, wit', 'Le Mans', 'Le Mans'), ('V-1040-ZW', 'Cover, black', 'Kap, zwart', 'Le Mans', 'Le Mans'),
    ('V-1020-9010', 'Round cover, white', 'Ronde kap, wit', 'Round', 'Round'), ('V-1020-ZW', 'Round cover, black', 'Ronde kap, zwart', 'Round', 'Round'),
    ('V-2300', 'Roof ring, white', 'Dakring, wit', 'Le Mans and Round', 'Le Mans en Round'), ('V-2301', 'Roof ring, black', 'Dakring, zwart', 'Le Mans and Round', 'Le Mans en Round')]
ASK_MINI = [
    ('V-3000-7-W', 'Open/close valve, white', 'Klep open/dicht, wit', 'Winglet and Turbo III', 'Winglet en Turbo III'), ('V-3000-7-Z', 'Open/close valve, black', 'Klep open/dicht, zwart', 'Winglet and Turbo III', 'Winglet en Turbo III'),
    ('V-3000-6-W', 'Clamping ring, white', 'Klemring, wit', 'Winglet and Turbo III', 'Winglet en Turbo III'), ('V-3000-6-Z', 'Clamping ring, black', 'Klemring, zwart', 'Winglet and Turbo III', 'Winglet en Turbo III'),
    ('O50-2000', 'Mounting set', 'Montageset', 'Winglet and Turbo III', 'Winglet en Turbo III')]
_L, _S = ('Hatch 970 x 530', 'Luik 970 x 530'), ('Hatch 530 x 530', 'Luik 530 x 530')
ASK_HATCH = [
    ('90-8060', 'Glass panel, dark', 'Glasplaat, donker', '90-6000-DG-LUS, 970 x 530', '90-6000-DG-LUS, 970 x 530'), ('90-7050', 'Glass panel, dark', 'Glasplaat, donker', '90-5000-DG-LUS, 530 x 530', '90-5000-DG-LUS, 530 x 530'),
    ('90-7600', 'Mounting set for the glass: gaskets, bolts and covers', 'Montageset voor het glas: rubbers, bouten en afdekdoppen', 'Glass panels above', 'Glasplaten hierboven'),
    ('90-8200', 'Gasket, outside', 'Afdichtrubber, buitenkant') + _L, ('90-8250', 'Gasket, inside', 'Afdichtrubber, binnenkant') + _L, ('90-7200', 'Gasket, outside', 'Afdichtrubber, buitenkant') + _S, ('90-7250', 'Gasket, inside', 'Afdichtrubber, binnenkant') + _S,
    ('90-8100', 'Inner frame', 'Binnenframe') + _L, ('90-7100', 'Inner frame', 'Binnenframe') + _S, ('90-8300', 'Outer frame', 'Buitenframe') + _L, ('90-7300', 'Outer frame', 'Buitenframe') + _S,
    ('90-7400', 'Handle, complete', 'Handgreep, compleet', 'Manual hatches', 'Handbediende luiken'), ('90-7510', 'Electric drive with handle, complete set', 'Elektrische aandrijving met handgreep, complete set', '90-6000-E and 90-5000-E', '90-6000-E en 90-5000-E'),
    ('', 'Break-glass hammer', 'Noodhamer') + _L]

# extra words for the search box, on top of number and name
SEARCH = {'lemans': 'roof fan rooftop ventilator dakventilator ventilator', 'mini': 'mini roof fan dakventilator ventilator', 'hatch': 'roof hatch skylight dakluik dakraam luik'}
SEAL = ' seal gasket rubber afdichting afdichtrubber foam schuim'
# extra search words for the parts page, per new language
MORE = {'de': {'lemans': ' dachlüfter dachluefter lüfter luefter', 'mini': ' mini dachlüfter dachluefter lüfter', 'hatch': ' dachluke dachfenster dachhaube luke', 'seal': ' dichtung dichtband dichtungsband schaum gummi', 'switch': ' schalter umschalter lüfterschalter'},
        'fr': {'lemans': ' ventilateur de toit aérateur aerateur', 'mini': ' mini ventilateur de toit aérateur aerateur', 'hatch': ' trappe de toit lanterneau vitre', 'seal': ' joint étanchéité etancheite mousse caoutchouc', 'switch': ' interrupteur bouton commutateur'}}
def more(k): return MORE.get(b.LANG, {}).get(k, '')
def words(pid):
    if pid == 'control-unit': return SEARCH['hatch'] + more('hatch') + ' 90-6000-e 90-5000-e'
    p = b.P[pid]; w = SEARCH['mini'] + more('mini') if pid in ('switch-rocker', 'grill-small') else SEARCH['lemans'] + more('lemans')
    fits = [x['name'] + ' ' + x['short_name'] for x in b.PRODUCTS if pid in x.get('accessories', []) or pid in x.get('addons', []) or x['id'] in p.get('fits', [])]
    if pid in SHOP_LM: fits += ['Le Mans Round 02-2200 02-2300 02-0200 02-0300']
    return w + ' ' + ' '.join(fits) + (SEAL + more('seal') if pid == 'seal-foam' else '') + (' switch schakelaar' + more('switch') if pid.startswith('switch') else '')
def parts_rows_shop(ids):
    out = ''
    for pid in ids:
        p = b.P[pid]
        for v in p['variants']:
            if v.get('price') is None: continue
            i = b.variant_image_index(p, v); foto = f'<img src="{b.sq(p["images"][i or 0], 200)}" alt="" loading="lazy">'; anders = (b.talen.tr('photo shows another colour') if b.LANG in b.talen.NEW else T('photo shows another colour', 'foto toont een andere kleur')) if i is None and len(b.colours(p)) > 1 else ''; nm = p['short_name'] + (f' · {v["label"]}' if v['label'] != p['short_name'] and len(p['variants']) > 1 else '')
            act = (f'<button class="btn btn-dark btn-sm" data-add-sku="{v["sku"]}" data-product="{pid}" data-umami-event="koopknop-klik" data-umami-event-plek="onderdelen" data-umami-event-sku="{v["sku"]}">{T("Add to cart", "In winkelwagen")}</button>' if b.in_stock(v) else f'<a class="btn btn-ghost btn-sm" href="contact.html?levertijd={v["sku"]}">{T("Ask delivery time", "Vraag levertijd")}</a>')
            out += f'<div class="prow" data-part="{b.esc((v["sku"] + " " + nm + " " + p["name"] + " " + words(pid)).lower())}">{foto}<div class="pr-n"><b><a href="products/{pid}.html{"" if v is p["variants"][0] else "?sku=" + v["sku"]}">{b.esc(nm)}</a></b><span class="pr-s">{v["sku"]}{anders and f"<!--vast--> · {anders}<!--/vast-->" if b.LANG in b.talen.NEW else anders and " · " + anders}</span></div><div class="pr-p"><b>{eur(v["price"])}</b> <small>{T("incl. VAT", "incl. btw")}</small></div>{act}</div>'
    return out
def parts_rows_ask(items, extra=''):
    out = ''
    for sku, en, nl, fen, fnl in items:
        nm, fits = T(en, nl), T(fen, fnl); key = sku or T('break-glass hammer', 'noodhamer'); own = ''
        if b.LANG in b.talen.NEW: own = ' ' + b.talen.tr(nm, True) + ' ' + b.talen.tr(fits, True); key = sku or b.talen.tr('break-glass hammer')  # search words in the language of the page
        out += f'<div class="prow ask" data-part="{b.esc((sku + " " + nm + " " + fits + " " + extra + (SEAL + more("seal") if "Gasket" in en or "gasket" in en else "") + own).lower())}"><div class="pr-n"><b>{b.esc(nm)}</b><span class="pr-s">{sku}{" · " if sku else ""}{T("fits", "past op")}: {b.esc(fits)}</span></div><a class="btn btn-ghost btn-sm" href="contact.html?onderdeel={b.esc(key.replace(" ", "%20"))}" data-umami-event="onderdeel-aanvraag" data-umami-event-onderdeel="{b.esc(key)}">{T("Ask price and delivery time", "Vraag prijs en levertijd")}</a></div>'
    return out
def page_parts():
    title = T('Spare Parts for Roof Fans and Roof Hatches', 'Onderdelen voor dakventilator en dakluik')
    desc = T('Spare parts by article number: fan motor, blade, cover, interior valve and switch for the Le Mans, plus glass, gaskets and handles for our roof hatches.',
             'Onderdelen op artikelnummer: motor, fanblad, kap, binnenrozet en schakelaar voor de Le Mans en glas, rubbers, handgreep en frame voor onze dakluiken.')
    faq = [
        {'q': T('How do I find my article number?', 'Hoe vind ik mijn artikelnummer?'), 'a': T('It is on your invoice and order confirmation. A Le Mans is 02-2200 (12V) or 02-2300 (24V), a round roof fan 02-0200 or 02-0300 and a roof hatch starts with 90-5000 or 90-6000. No number? Send a photo of the part and of the whole fan or hatch.', 'Het staat op je factuur en orderbevestiging. Een Le Mans is 02-2200 (12V) of 02-2300 (24V), een ronde dakventilator 02-0200 of 02-0300 en een dakluik begint met 90-5000 of 90-6000. Geen nummer? Stuur een foto van het onderdeel en van de hele ventilator of het hele luik.')},
        {'q': T('Why do some parts have no price?', 'Waarom staat er bij sommige onderdelen geen prijs?'), 'a': T('We do not keep a fixed web price for every loose part. Ask for it with one click: we check whether the part is available and send you price and delivery time by email. Asking costs nothing and you are not tied to anything.', 'We hebben niet voor elk los onderdeel een vaste webprijs. Vraag die met één klik aan: we kijken of het onderdeel er is en mailen je prijs en levertijd. Vragen kost niets en je zit nergens aan vast.')},
        {'q': T('Do these parts fit other brands?', 'Passen deze onderdelen ook op andere merken?'), 'a': T('They are made for the fans and hatches in this shop. We cannot promise that they fit another brand. Interior valves of 280 to 300 mm cover any round opening of 230 mm, but check the drawing first.', 'Ze zijn gemaakt voor de ventilatoren en luiken in deze winkel. Dat ze op een ander merk passen, kunnen we niet beloven. Een binnenrozet van 280 tot 300 mm dekt een rond gat van 230 mm af, maar bekijk eerst de tekening.')},
        {'q': T('Repair or replace: what is wiser?', 'Repareren of vervangen: wat is slimmer?'), 'a': T(f'Compare with a new one. A complete Le Mans with motor costs {eur(price("le-mans"))} including VAT. If only the switch or the interior valve is broken, the part is the obvious choice. If both motor and cover are gone, a new fan is often the better buy.', f'Vergelijk met nieuw. Een complete Le Mans met motor kost {eur(price("le-mans"))} inclusief btw. Is alleen de schakelaar of de binnenrozet stuk, dan is het onderdeel de logische keuze. Zijn motor en kap allebei kapot, dan is een nieuwe ventilator vaak voordeliger.')}]
    def grp(sid, h, intro, shop, ask, ref):
        return (f'<section class="pgroup" id="{sid}"><h2 class="h3">{h}</h2><p class="muted">{intro} {ref}</p>'
                + (f'<h3 class="ph">{T("Order now", "Direct te bestellen")}</h3><div class="plist">{parts_rows_shop(shop)}</div>' if shop else '')
                + (f'<h3 class="ph">{T("On request", "Op aanvraag")}</h3><div class="plist">{parts_rows_ask(ask, SEARCH[sid] + more(sid))}</div>' if ask else '') + '</section>')
    lk = lambda i, t: f'<a href="products/{i}.html">{t}</a>'
    body = f'''<section class="section--tight dark"><div class="wrap"><div class="crumbs" style="padding:0 0 14px"><a href="/{b.PREFIX}">Home</a> / <span>{T("Spare parts", "Onderdelen")}</span></div><h1 class="h1">{T("Spare parts by article number", "Onderdelen op artikelnummer")}</h1><p class="lead" style="max-width:62ch;margin:14px 0 22px">{T("One part broken? Then you do not need a whole new fan or hatch. Search by number or name.", "Eén onderdeel stuk? Dan hoef je niet de hele ventilator of het hele luik te vervangen. Zoek op nummer of naam.")}</p>
<div class="psearch"><input id="part-q" type="search" aria-label="{T("Search parts", "Zoek onderdelen")}" placeholder="{T("For example 35-2400 or motor", "Bijvoorbeeld 35-2400 of motor")}" autocomplete="off"></div><div class="pjump"><a href="#lemans">Le Mans {T("and", "en")} Round</a><a href="#mini">Winglet, Turbo III, {T("exhaust", "afzuigventilator")}</a><a href="#hatch">{T("Roof hatches", "Dakluiken")}</a></div></div></section>
<section class="section--tight ivory"><div class="wrap parts">
<div class="info-card" id="part-none" hidden><b>{T("No part found with this number or name.", "Geen onderdeel gevonden met dit nummer of deze naam.")}</b><p>{T("We may still have it. Send us the number and a photo.", "Misschien hebben we het toch. Stuur ons het nummer en een foto.")}</p><a class="btn btn-dark" id="part-none-link" href="contact.html" data-umami-event="onderdeel-aanvraag" data-umami-event-onderdeel="niet-gevonden">{T("Ask for this part", "Vraag naar dit onderdeel")}</a></div>
{grp("lemans", T("Le Mans and Round roof fans", "Dakventilatoren Le Mans en Round"), T("Both fans share the same motor, blade and roof ring.", "Beide ventilatoren hebben dezelfde motor, hetzelfde fanblad en dezelfde dakring."), SHOP_LM, ASK_FAN, T(f'See {lk("le-mans", "Le Mans")} and {lk("rooftop-round", "Round")}.', f'Bekijk {lk("le-mans", "Le Mans")} en {lk("rooftop-round", "Round")}.'))}
{grp("mini", T("Winglet, Turbo III and exhaust ventilator", "Winglet, Turbo III en afzuigventilator"), T("Small parts for the fans with an 80 mm hole and the grille for the exhaust ventilator.", "Kleine onderdelen voor de ventilatoren met een gat van 80 mm en het rooster voor de afzuigventilator."), ['switch-rocker', 'grill-small'], ASK_MINI, T(f'See {lk("winglet", "Winglet")}, {lk("turbo-iii", "Turbo III")} and {lk("exhaust-ventilator", "exhaust ventilator")}.', f'Bekijk {lk("winglet", "Winglet")}, {lk("turbo-iii", "Turbo III")} en {lk("exhaust-ventilator", "afzuigventilator")}.'))}
{grp("hatch", T("Roof hatches 530 x 530 and 970 x 530", "Dakluiken 530 x 530 en 970 x 530"), T("Give the article number of your hatch when you ask, then we send the right part.", "Geef bij je vraag het artikelnummer van je luik door, dan krijg je het juiste onderdeel."), ['control-unit'], ASK_HATCH, T(f'See {lk("roof-hatch-manual-large", "manual 970 x 530")} and {lk("roof-hatch-electric-large", "electric 970 x 530")}.', f'Bekijk {lk("roof-hatch-manual-large", "handbediend 970 x 530")} en {lk("roof-hatch-electric-large", "elektrisch 970 x 530")}.'))}
</div></section>'''
    fq = sec('', T('Questions', 'Vragen'), T('About spare parts.', 'Over onderdelen.'), b.faq_block(faq) + '<div class="glinks" style="margin-top:26px">' + guide('12v-roof-fan-not-working-repair-or-replace', T('12V roof fan not working? Find the fault', '12V-dakventilator werkt niet? Zo vind je de fout')) + guide('roof-fan-spare-parts-which-switch-valve-seal-and-controller-fit', T('Which switch, valve and seal fit your fan?', 'Welke schakelaar, rozet en afdichting passen?')) + guide('roof-vent-leaking-causes-and-how-to-seal-it', T('Roof hatch leaking? Find the cause', 'Dakluik lekt? Zo vind je de oorzaak')) + '</div>')
    u = f'{b.SITE_URL}/{b.PREFIX}{url(PARTS)}'
    ld = b.jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": b.SITE_URL + '/' + b.PREFIX}, {"@type": "ListItem", "position": 2, "name": title, "item": u}]}) + b.jsonld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q['q'], "acceptedAnswer": {"@type": "Answer", "text": q['a']}} for q in faq]})
    return b.head(title + ' · Pegasus Depot', desc, 0, b.P['v12-valve']['images'][0], url(PARTS)) + ld + b.header(0) + raw(body + fq) + b.footer(0)

# ---------------------------------------------------------------- blocks for other pages
def product_line(p, r):
    """Under the buy button of a roof hatch: size check, template and parts."""
    if p['category'] != 'roof-hatches': return ''
    s = 'large' if 'large' in p['id'] else 'small'; a = 'style="color:var(--gold-deep);text-decoration:underline"'
    return raw(f'<p class="hatch-line" style="font-size:13px;color:var(--text-2);margin:8px 2px 0;line-height:1.7"><b>{T("Does it fit your roof?", "Past het in je dak?")}</b> <a href="{r}{url(VAN)}#fit-check" {a}>{T("Check your sizes", "Controleer je maten")}</a> · <a href="{r}{tpl(s)}" target="_blank" rel="noopener" data-umami-event="zaagmal-download" data-umami-event-maat="{SIZE[s][0]}" {a}>{T("Cut-out template (PDF)", "Zaagmal (PDF)")}</a> · <a href="{r}{url(BUS)}" {a}>{T("For bus and coach", "Voor bus en touringcar")}</a> · <a href="{r}{url(PARTS)}#hatch" {a}>{T("Spare parts", "Onderdelen")}</a></p>')

def unit_choice(p, r):
    """Electric hatch: the buyer chooses with or without the control unit. Nothing is preselected (Directive 2011/83/EU, article 22)."""
    cu = b.P['control-unit']; v = cu['variants'][0]; h = price(p['id'])
    if not b.in_stock(v): return ''
    return raw(f'<div class="addons unit" id="unit-choice"><h6 class="eyebrow" style="margin-bottom:4px">{T("Needed for this hatch: control unit 30-6000", "Nodig voor dit luik: bedieningsunit 30-6000")}</h6>'
               f'<label class="addon-u"><input type="radio" name="unit" value="1"><img src="{r}{b.sq(cu["images"][0], 200)}" alt="" loading="lazy"><span><b>{T("With control unit", "Met bedieningsunit")}</b><small>{T("One unit works for one or two hatches", "Eén unit werkt voor één of twee luiken")}</small></span><em>{eur(round(h + v["price"], 2))}</em></label>'
               f'<label class="addon-u"><input type="radio" name="unit" value="0"><span><b>{T("Hatch only", "Alleen het luik")}</b><small>{T("I already have a unit 30-6000", "Ik heb al een unit 30-6000")}</small></span><em>{eur(h)}</em></label>'
               f'<p class="unit-msg" id="unit-msg" role="alert" hidden>{T("Choose with or without control unit first.", "Kies eerst met of zonder bedieningsunit.")}</p>'
               f'<div class="addon" hidden><input type="checkbox" id="ad-control-unit" data-sku="{v["sku"]}" data-price="{v["price"]}" data-product="control-unit"></div>'
               f'<div class="unit-tot"><span>{T("Total incl. VAT", "Totaal incl. btw")}</span><b id="addon-total"></b></div></div>')

def ship_faq(p):
    """One generated question for every product that is not a roof hatch: shipping, read from the zones."""
    if p.get('quote_only') or p['category'] in ('roof-hatches', 'indoor-climate') or b.price_from(p) is None: return None
    z = {x['id']: eur(x['price']) for x in b._zones}
    return {'q': T('What does shipping cost?', 'Wat kost de verzending?'),
            'a': T(f'{z["nl"]} to the Netherlands, {z["be"]} to Belgium, {z["eu1"]} to Germany, France, Austria, Luxembourg and Denmark and {z["eu"]} to the rest of the EU. That is per order, not per product.',
                   f'{z["nl"]} naar Nederland, {z["be"]} naar België, {z["eu1"]} naar Duitsland, Frankrijk, Oostenrijk, Luxemburg en Denemarken en {z["eu"]} naar de rest van de EU. Dat is per bestelling, niet per product.')}

def hatch_band(place, r=''):
    """Compact strip that points to both landing pages; used on the home, shop, vehicle pages and guides about hatches."""
    p = b.P['roof-hatch-manual-large']
    return raw(f'<div class="hband"><img src="{r}{b.sq(p["images"][0], 400)}" alt="{T("Glass roof hatch 970 x 530 mm", "Glazen dakluik 970 x 530 mm")}" loading="lazy"><div class="hb-t"><b>{T("A hole of 97 x 53 cm in your roof?", "Een gat van 97 x 53 cm in je dak?")}</b><p>{T("Glass roof hatch 970 x 530 mm,", "Glazen dakluik 970 x 530 mm,")} {eur(price("roof-hatch-manual-large"))} {T("incl. VAT. Check your sizes and print the template.", "incl. btw. Controleer je maten en print de zaagmal.")}</p></div><div class="hb-b"><a class="btn btn-gold btn-sm" href="{r}{url(VAN)}" data-umami-event="luikhub-klik" data-umami-event-plek="{place}">{T("Van and camper", "Camper en bestelbus")}</a><a class="btn btn-dark btn-sm" href="{r}{url(BUS)}" data-umami-event="luikhub-klik" data-umami-event-plek="{place}">{T("Bus and coach", "Bus en touringcar")}</a></div></div>')

def shop_line():
    a = 'style="color:var(--gold-deep);text-decoration:underline"'
    return raw(f'<p class="hatch-line" style="font-size:14px;color:var(--text-2);margin:0 2px 16px;line-height:1.6"><b>{T("Roof hatch or spare part?", "Dakluik of onderdeel?")}</b> <a href="{url(VAN)}" data-umami-event="luikhub-klik" data-umami-event-plek="shop" {a}>{T("Hatch for van and camper", "Luik voor camper en bestelbus")}</a> · <a href="{url(BUS)}" data-umami-event="luikhub-klik" data-umami-event-plek="shop" {a}>{T("Hatch for bus and coach", "Luik voor bus en touringcar")}</a> · <a href="{url(PARTS)}" {a}>{T("Parts by article number", "Onderdelen op artikelnummer")}</a></p>')
