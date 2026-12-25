#!/usr/bin/env python3
"""Full-size cut-out templates (A4, tiled) for the 970 x 530 and 530 x 530 roof hatches, English and Dutch.
Sizes come from the hatch data sheets: opening 970 (+10/-0) x 530 (+5/-0) and 530 (+5/-0) x 530 (+5/-0) mm, corner radius 80 mm.
Run once after a size or text change:  python3 src/zaagmal.py   ->  assets/templates/*.pdf"""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
OUT = Path(__file__).resolve().parent.parent / 'assets/templates'; OUT.mkdir(parents=True, exist_ok=True)
PW, PH = 297, 210; TW, TH = 270, 180; MX, MY = 13.5, 12
INK = (.07, .07, .08); GOLD = (.61, .48, .24); GREY = (.55, .55, .55)
TXT = {
 'en': dict(title='Cut-out template roof hatch', size='Opening in the roof: {L} x {B} mm, corner radius 80 mm', tol='Allowed: length {L} to {L2} mm, width {B} to {B2} mm. Never smaller.',
   steps=['Print every sheet on A4 paper at 100% ("actual size"). Switch "fit to page" off.',
          'Measure the check line on every sheet. It must be exactly 100 mm. If not, do not use the print.',
          'Cut each sheet along the thin frame and tape the sheets together: rows A, B, C from top to bottom, numbers from left to right.',
          'Check the taped template with a tape measure: {L} mm long and {B} mm wide between the thick lines.',
          'Always lay the supplied outer frame ({FL} x {FB} mm) on the roof first. Check that it lies flat all round and that no rib, rail, beam or cable is in the way.',
          'Only then mark the thick line and cut. Always go by the frame you received, not by the paper.'],
   check='Check line: exactly 100 mm', sheet='Sheet', cut='CUT AWAY', keep='ROOF', corner='Corner template R80. Cut out along the thick line and use it for all four corners.', centre='centre line', map='How the sheets fit together', short='No room for {n} sheets? Use the corner template on sheet 2 with a tape measure and a square.', foot='pegasusdepot.com', file='roof-hatch-cut-out-template-{L}x{B}.pdf'),
 'nl': dict(title='Zaagmal dakluik', size='Opening in het dak: {L} x {B} mm, hoekstraal 80 mm', tol='Toegestaan: lengte {L} tot {L2} mm, breedte {B} tot {B2} mm. Nooit kleiner.',
   steps=['Print alle vellen op A4 op 100% ("werkelijke grootte"). Zet "aanpassen aan pagina" uit.',
          'Meet de controlelijn op elk vel na. Die moet precies 100 mm zijn. Klopt dat niet, gebruik de print dan niet.',
          'Knip elk vel af langs het dunne kader en plak de vellen aan elkaar: rij A, B en C van boven naar beneden, nummers van links naar rechts.',
          'Meet de geplakte mal na met een rolmaat: {L} mm lang en {B} mm breed tussen de dikke lijnen.',
          'Leg altijd eerst het meegeleverde buitenframe ({FL} x {FB} mm) op het dak. Kijk of het rondom vlak ligt en of er geen ribbel, rail, balk of kabel in de weg zit.',
          'Teken pas daarna de dikke lijn af en zaag. Ga altijd uit van het frame dat je hebt ontvangen, niet van het papier.'],
   check='Controlelijn: precies 100 mm', sheet='Vel', cut='WEGZAGEN', keep='DAK', corner='Hoekmal R80. Knip uit langs de dikke lijn en gebruik hem voor alle vier de hoeken.', centre='hartlijn', map='Zo passen de vellen aan elkaar', short='Geen plek voor {n} vellen? Gebruik de hoekmal op vel 2 met een rolmaat en een winkelhaak.', foot='pegasusdepot.com/nl', file='zaagmal-dakluik-{L}x{B}.pdf'),
}
def make(lang, L, B, tl, tb, FL, FB):
    t = TXT[lang]; f = dict(L=L, B=B, L2=L + tl, B2=B + tb, FL=FL, FB=FB)
    cols = -(-L // TW); rows = -(-B // TH); ox = (cols * TW - L) / 2; oy = (rows * TH - B) / 2; f['n'] = cols * rows
    path = OUT / t['file'].format(**f); c = canvas.Canvas(str(path), pagesize=(PW * mm, PH * mm), invariant=1)
    c.setTitle(f"{t['title']} {L} x {B} mm"); c.setAuthor('Pegasus Depot'); total = cols * rows + 2
    def txt(x, y, s, size=11, bold=False, col=INK, align='l'):
        c.setFillColorRGB(*col); c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[align](x * mm, y * mm, s)
    def line(x1, y1, x2, y2, w=.3, col=INK, dash=None):
        c.setStrokeColorRGB(*col); c.setLineWidth(w * mm); c.setDash(*([dash] if dash else [])); c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm); c.setDash()
    def check(x, y):
        line(x, y, x + 100, y, .3); line(x, y - 2.5, x, y + 2.5, .3); line(x + 100, y - 2.5, x + 100, y + 2.5, .3); txt(x + 50, y + 1.4, t['check'], 8, align='c')
    def foot(n, name): txt(MX, 5, t['foot'], 8, col=GREY); txt(PW - MX, 5, f"{t['title']} {L} x {B} · {t['sheet']} {n}/{total}{name}", 8, col=GREY, align='r')
    # sheet 1: instructions
    txt(MX, 190, t['title'] + f' {L} x {B} mm', 22, True); txt(MX, 181, t['size'].format(**f), 12.5); txt(MX, 174.5, t['tol'].format(**f), 12.5, True, GOLD)
    from reportlab.lib.utils import simpleSplit
    y = 163
    for i, s in enumerate(t['steps']):
        ls = simpleSplit(s.format(**f), 'Helvetica', 11.5, 150 * mm); txt(MX, y, str(i + 1), 13, True, GOLD)
        for l in ls: txt(MX + 9, y, l, 11.5); y -= 5.6
        y -= 3.4
    for l in simpleSplit(t['short'].format(**f), 'Helvetica', 10.5, 160 * mm): txt(MX, y, l, 10.5, col=(.35, .35, .35)); y -= 5
    k = 92 / (cols * TW); bx, by = 190, 92
    txt(bx, by + rows * TH * k + 6, t['map'], 10.5, True)
    for r in range(rows):
        for q in range(cols):
            c.setStrokeColorRGB(*GREY); c.setLineWidth(.2 * mm); c.rect((bx + q * TW * k) * mm, (by + (rows - 1 - r) * TH * k) * mm, TW * k * mm, TH * k * mm)
            txt(bx + (q + .5) * TW * k, by + (rows - 1 - r + .5) * TH * k - 1.5, 'ABC'[r] + str(q + 1), 10, col=GREY, align='c')
    c.setStrokeColorRGB(*INK); c.setLineWidth(.8 * mm); c.roundRect((bx + ox * k) * mm, (by + oy * k) * mm, L * k * mm, B * k * mm, 80 * k * mm)
    check(MX, 18); foot(1, ''); c.showPage()
    # sheet 2: corner template
    x0, y0 = 40, 40; R = 80
    c.setStrokeColorRGB(*INK); c.setLineWidth(.8 * mm); p = c.beginPath(); p.moveTo(x0 * mm, (y0) * mm); p.lineTo(x0 * mm, (y0 + 40) * mm); p.arcTo(x0 * mm, (y0 + 40 - R) * mm, (x0 + 2 * R) * mm, (y0 + 40 + R) * mm, 180, -90); p.lineTo((x0 + R + 120) * mm, (y0 + 40 + R) * mm); c.drawPath(p)
    line(x0, y0 + 40 + R, x0 + R, y0 + 40 + R, .15, GREY, [2, 2]); line(x0, y0 + 40, x0, y0 + 40 + R, .15, GREY, [2, 2])
    line(x0 + R, y0 + 40, x0 + R * .2929, y0 + 40 + R * .7071, .2, GOLD); txt(x0 + R * .72, y0 + 40 + R * .42, 'R80', 13, True, GOLD)
    txt(x0 + 95, y0 + 60, t['cut'], 16, True, GREY); txt(x0 + 6, y0 + 40 + R + 8, t['keep'], 13, True, GREY); txt(x0, 186, t['corner'], 12, True)
    check(150, 22); foot(2, ''); c.showPage()
    n = 2
    for r in range(rows):
        for q in range(cols):
            n += 1; X, Y = q * TW, (rows - 1 - r) * TH; name = 'ABC'[r] + str(q + 1)
            c.saveState(); cp = c.beginPath(); cp.rect(MX * mm, MY * mm, TW * mm, TH * mm); c.clipPath(cp, stroke=0)
            c.translate((MX - X) * mm, (MY - Y) * mm)
            c.setLineWidth(.8 * mm); c.setStrokeColorRGB(*INK); c.roundRect(ox * mm, oy * mm, L * mm, B * mm, 80 * mm)
            line(0, rows * TH / 2, cols * TW, rows * TH / 2, .15, GOLD, [6, 3]); line(cols * TW / 2, 0, cols * TW / 2, rows * TH, .15, GOLD, [6, 3])
            c.restoreState()
            c.setStrokeColorRGB(*GREY); c.setLineWidth(.12 * mm); c.rect(MX * mm, MY * mm, TW * mm, TH * mm)
            cx, cy = MX + TW / 2, MY + TH / 2
            txt(cx, cy + 14, name, 40, True, (.82, .82, .82), 'c'); txt(cx, cy + 6, t['cut'], 11, True, (.6, .6, .6), 'c')
            check(cx - 50, cy - 22); txt(MX, MY + TH + 2, f'{name} · {L} x {B} mm · R80', 8.5, col=GREY); foot(n, ' · ' + name); c.showPage()
    c.save(); return path
if __name__ == '__main__':
    for lang in TXT:
        print(make(lang, 970, 530, 10, 5, 1080, 640)); print(make(lang, 530, 530, 5, 5, 640, 640))
