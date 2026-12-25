/* Pegasus Depot · storefront logic (static prototype, Shopify-ready data model) */
(function () {
  if (location.search.includes('capture')) document.documentElement.classList.add('capture');
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  /* reveal on scroll (works without catalog) */
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .08 }) : null;
  $$('.reveal').forEach(el => io ? io.observe(el) : el.classList.add('in'));
  /* header: mega menu (hover + keyboard), mobile nav */
  $$('.nav > li').forEach(li => {
    let t; li.addEventListener('mouseenter', () => { clearTimeout(t); $$('.nav > li').forEach(x => x.classList.remove('open')); li.classList.add('open'); });
    li.addEventListener('mouseleave', () => { t = setTimeout(() => li.classList.remove('open'), 120); });
    li.addEventListener('focusin', () => { $$('.nav > li').forEach(x => x.classList.remove('open')); li.classList.add('open'); });
    li.addEventListener('focusout', (e) => { if (!li.contains(e.relatedTarget)) li.classList.remove('open'); });
  });
  $('#burger')?.addEventListener('click', () => $('#mnav').classList.add('open'));
  $('#mnav-close')?.addEventListener('click', () => $('#mnav').classList.remove('open'));
  /* language: remember an explicit choice; suggest another language once when the browser prefers it and this page exists in it */
  (function () {
    const cur = document.documentElement.lang || 'en';
    const keep = (l) => { try { localStorage.setItem('pegasus_lang', l); } catch (e) {} };
    let choice = null; try { choice = localStorage.getItem('pegasus_lang'); } catch (e) {}
    $$('a[data-lang]').forEach(a => a.addEventListener('click', () => keep(a.dataset.lang)));
    $$('a.lang-hint, a.lang-row').forEach(a => a.addEventListener('click', () => keep(a.getAttribute('lang'))));
    document.addEventListener('click', (e) => $$('details.langs[open]').forEach(d => { if (!d.contains(e.target)) d.open = false; }));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') $$('details.langs[open]').forEach(d => { d.open = false; d.querySelector('summary').focus(); }); });
    const bar = $('#lang-bar'); if (!bar || choice) return;
    const pref = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase().slice(0, 2);
    let alts = {}; try { alts = bar.dataset.alts ? JSON.parse(bar.dataset.alts) : { [cur === 'nl' ? 'en' : 'nl']: bar.dataset.alt }; } catch (e) {}
    const want = pref !== 'en' && alts[pref] ? pref : 'en';
    if (want === cur || !alts[want]) return;
    const TXT = {
      nl: ['Deze site is ook in het Nederlands beschikbaar.', 'Naar Nederlands', { en: 'Nee, blijf in het Engels', de: 'Nee, blijf in het Duits', fr: 'Nee, blijf in het Frans' }],
      en: ['This site is also available in English.', 'Switch to English', { nl: 'Nee, blijf in het Nederlands', de: 'Nein, auf Deutsch bleiben', fr: 'Non, rester en français' }],
      de: ['Diese Seite gibt es auch auf Deutsch.', 'Zur deutschen Seite', { en: 'Nein, auf Englisch bleiben', nl: 'Nein, auf Niederländisch bleiben', fr: 'Nein, auf Französisch bleiben' }],
      fr: ['Cette page existe aussi en français.', 'Passer en français', { en: 'Non, rester en anglais', nl: 'Non, rester en néerlandais', de: 'Non, rester en allemand' }]
    }[want];
    bar.innerHTML = '<span lang="' + want + '">' + TXT[0] + '</span><a class="btn btn-dark btn-sm" href="' + alts[want] + '" hreflang="' + want + '" lang="' + want + '" data-umami-event="taal-keuze" data-umami-event-naar="' + want + '" data-umami-event-plek="voorstel">' + TXT[1] + '</a><button class="x" type="button" lang="' + (want === 'en' ? cur : want) + '">' + TXT[2][cur] + '</button>';
    bar.hidden = false;
    bar.querySelector('a').addEventListener('click', () => keep(want));
    bar.querySelector('.x').addEventListener('click', () => { keep(cur); bar.hidden = true; });
  })();
  /* holiday break: build.py renders both texts, the regular one comes back at HOLIDAY_END (same moment as the bar on top) */
  const HOLIDAY_END = new Date('2027-01-04T15:00:00+01:00');
  if (new Date() >= HOLIDAY_END) { $$('[data-hol]').forEach(e => { e.hidden = true; }); $$('[data-hol-off]').forEach(e => { e.hidden = false; }); }
  /* send a form to our own receiver without leaving the page; resolves only when the receiver confirmed it */
  const postForm = (endpoint, data) => fetch(endpoint, { method: 'POST', headers: { 'Accept': 'application/json' }, body: new URLSearchParams(data) }).then(r => r.ok ? r.json() : Promise.reject(new Error('http ' + r.status))).then(j => { if (String(j.success) !== 'true') throw new Error('not accepted'); return j; });
  /* undo my purchase (right of withdrawal): fill in, check, confirm, dated confirmation */
  (function () {
    const f = $('#wd-form'); if (!f) return;
    const lang = document.documentElement.lang || 'en';
    const val = (n) => f.elements[n].value.trim();
    const step = (n) => { $('#wd-step1').hidden = n !== 1; $('#wd-step2').hidden = n !== 2; };
    f.addEventListener('submit', (e) => {
      e.preventDefault();
      if (!$('#wd-step2').hidden) return;
      const ok = val('name') && val('order') && f.elements.email.checkValidity() && val('email');
      $('#wd-err1').hidden = !!ok; if (!ok) { const bad = ['name', 'email', 'order'].map(n => f.elements[n]).find(i => !i.value.trim() || !i.checkValidity()); if (bad) bad.focus(); return; }
      ['order', 'name', 'email'].forEach(n => { $('#wd-s-' + n).textContent = val(n); });
      $('#wd-err2').hidden = true; step(2); $('#wd-h2').focus();
    });
    $('#wd-back').addEventListener('click', () => { step(1); f.elements.name.focus(); });
    $('#wd-confirm').addEventListener('click', () => {
      const b = $('#wd-confirm'); b.disabled = true; $('#wd-err2').hidden = true;
      const when = new Date().toLocaleString({ nl: 'nl-NL', de: 'de-DE', fr: 'fr-FR' }[lang] || 'en-GB', { dateStyle: 'long', timeStyle: 'medium', timeZone: 'Europe/Amsterdam' }) + ({ nl: ' (Nederlandse tijd)', de: ' (niederländische Zeit)', fr: ' (heure des Pays-Bas)' }[lang] || ' (Dutch time)');
      postForm(atob(f.dataset.endpoint), { formulier: 'HERROEPING / undo my purchase', name: val('name'), email: val('email'), order: val('order'), verklaring: $('#wd-text').textContent, tijd: when, taal: lang, _honey: f.elements._honey.value }).then(() => {
        $('#wd-d-time').textContent = when; ['order', 'name', 'email'].forEach(n => { $('#wd-d-' + n).textContent = val(n); });
        f.hidden = true; $('#wd-done').hidden = false; $('#wd-h3').focus();
        try { window.umami && umami.track('herroeping'); } catch (x) {}
      }).catch(() => { $('#wd-err2').hidden = false; }).then(() => { b.disabled = false; });
    });
    $('#wd-save').addEventListener('click', () => {
      const rows = $$('#wd-done tr').map(r => r.children[0].textContent + (lang === 'fr' ? '\u00a0: ' : ': ') + r.children[1].textContent);
      const txt = ['Pegasus Depot', $('#wd-h3').textContent, '', $('#wd-text').textContent, ''].concat(rows, ['', 'pegasusdepot.com · martin@pegasusdepot.com', '']).join('\r\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + txt], { type: 'text/plain;charset=utf-8' })); a.download = 'pegasus-depot-' + ({ nl: 'herroeping-', de: 'widerruf-', fr: 'retractation-' }[lang] || 'withdrawal-') + val('order').replace(/[^\w-]+/g, '') + '.txt';
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    });
  })();
  const C = window.CATALOG;
  if (!C) return;
  const ROOT = document.documentElement.getAttribute('data-root') || '';
  const PAGES = document.documentElement.getAttribute('data-pages') ?? ROOT;
  const LNG = document.documentElement.lang || 'en', NL = LNG === 'nl', COL = LNG === 'fr' ? '\u00a0: ' : ': ';
  // search without accents and with number and unit as one word: helice finds hélice, dachluefter finds Dachlüfter, 12v finds 12 V and 12 volt
  const plain = (s) => { s = s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/(\d+)\s*\/\s*(\d+)\s*(?:volt|v)\b/g, '$1v $2v').replace(/(\d)\s*(?:volt|v)\b/g, '$1v').replace(/(\d)\s+(mm|w)\b/g, '$1$2'); return LNG === 'de' ? s.replace(/([aou])e/g, '$1').replace(/ß/g, 'ss') : s; };
  // address of a page in this language; German and French pages have their own names (catalog-de.js, catalog-fr.js)
  const url = (p) => PAGES + (C.paths ? (C.paths[p] ?? p) : p);
  const T = NL ? {
    'Added to your cart': 'Toegevoegd aan je winkelwagen', 'Restore previous cart': 'Vorige winkelwagen herstellen', 'Your cart is empty': 'Je winkelwagen is leeg',
    'Add a rooftop ventilator, an interior valve or an accessory to get started.': 'Voeg een dakventilator, een binnenrozet of een accessoire toe om te beginnen.', 'Browse the shop': 'Naar de shop',
    'Decrease': 'Minder', 'Increase': 'Meer', 'Remove': 'Verwijderen', 'Shipping': 'Verzending', 'Quoted': 'Op offerte', 'Free': 'Gratis',
        'You have unlocked free EU shipping.': 'Je hebt gratis verzending in de EU behaald.', 'Add': 'Nog', 'for free EU shipping': 'voor gratis verzending in de EU',
    'Shipping calculated for': 'Verzending berekend voor', '; change your country at checkout.': '; kies je land bij het afrekenen.', 'Your cart is empty.': 'Je winkelwagen is leeg.',
    'In your quote': 'In je offerte', 'Exact amount in the next step': 'Exact bedrag in de volgende stap', 'shipping': 'verzending', 'Your shipping price comes by email before you order.': 'Je verzendprijs krijg je per mail voordat je bestelt.', 'Two hatches: you see the exact shipping cost at checkout, before you pay.': 'Twee dakluiken: je ziet de exacte verzendkosten bij het afrekenen, voordat je betaalt.', 'per order': 'per bestelling', 'Holiday break: delivery on 5 January.': 'Feestdagen: levering op 5 januari.', 'Holiday break: we ship again from 4 January.': 'Feestdagen: we verzenden weer vanaf 4 januari.', 'Outside the EU you receive a price with shipping by email first. Choose your country at checkout.': 'Buiten de EU krijg je eerst per mail een prijs met verzending. Kies je land bij het afrekenen.', 'One product in your cart is temporarily unavailable. We tell you the delivery time by email before you order.': 'Eén product in je winkelwagen is tijdelijk niet leverbaar. We mailen je de levertijd voordat je bestelt.', 'Postcode': 'Postcode', 'Postcode (if you have one)': 'Postcode (als je die hebt)', 'Please tell me when this product is available again:': 'Laat mij weten wanneer dit product weer leverbaar is:', 'after dispatch': 'na verzending', 'Next working day': 'Volgende werkdag', '2 to 3 working days': '2 tot 3 werkdagen', '3 to 5 working days': '3 tot 5 werkdagen', 'Delivery time': 'Levertijd', 'We state the delivery time in your quote.': 'De levertijd staat in je offerte.', 'Orders outside the EU go by quote, because the carrier price depends on your address.': 'Bestellingen buiten de EU gaan per offerte, omdat de prijs van de vervoerder van je adres afhangt.', 'Three or more roof hatches ship on a pallet, so we work out the shipping cost for your address.': 'Drie of meer dakluiken gaan op een pallet, daarom rekenen we de verzendkosten voor jouw adres uit.', 'One product in your cart is not in our online checkout. You order it by email at the price shown here.': 'Eén product in je winkelwagen staat niet in onze online kassa. Je bestelt het per mail voor de prijs die je hier ziet.', 'Continue to secure checkout': 'Doorgaan naar veilig afrekenen', 'Order kit via proforma': 'Kit bestellen via proforma', 'Kits are not in our online checkout yet. Send your order and we reply within one working day with a proforma: kit price as shown, shipping included. You pay and we ship from stock.': 'Kits zitten nog niet in onze online kassa. Stuur je bestelling en je krijgt binnen één werkdag een proforma: kitprijs zoals getoond, verzending inbegrepen. Je betaalt en wij verzenden uit voorraad.', 'Kits are ordered via proforma. Taking you to the order form.': 'Kits bestel je via proforma. We sturen je door naar het bestelformulier.', 'Please send me a proforma for this order:': 'Stuur mij een proforma voor deze bestelling:', 'Delivery country:': 'Bezorgland:',
    'Cart restored': 'Winkelwagen hersteld', 'See all': 'Bekijk alle', 'results': 'resultaten', 'No results. Try "Le Mans", "12V", "hatch" or an article number.': 'Geen resultaten. Probeer "Le Mans", "12V", "dakluik" of een artikelnummer.',
    'Article no.': 'Artikelnr.', 'Quote': 'Offerte', 'ex VAT': 'excl. btw', 'incl. VAT': 'incl. btw', 'for': 'voor', 'sets': 'sets',
    'Not available with the current selection; selecting it switches the other option': 'Niet beschikbaar bij de huidige keuze; als je dit kiest wisselt de andere optie mee',
    'product': 'product', 'products': 'producten', 'Show': 'Toon', 'No products match these filters': 'Geen producten voldoen aan deze filters', 'Try fewer filters or search by article number.': 'Probeer minder filters of zoek op artikelnummer.',
    'Message received': 'Bericht ontvangen', 'Sending…': 'Versturen…',
    'Please send me the technical datasheet and drawing for article': 'Stuur mij de technische datasheet en tekening van artikel', 'Please send me a quote for:': 'Stuur mij een offerte voor:', 'Please send me the price and delivery time of this part:': 'Stuur mij de prijs en levertijd van dit onderdeel:', 'My fan, hatch or vehicle:': 'Mijn ventilator, luik of voertuig:', 'Flat area on my roof (length x width x roof thickness, mm):': 'Vlak stuk op mijn dak (lengte x breedte x dakdikte, mm):', 'Hole in my roof (length x width x roof thickness, mm):': 'Gat in mijn dak (lengte x breedte x dakdikte, mm):', 'Vehicle:': 'Voertuig:', 'Vehicle / application:': 'Voertuig / toepassing:',
    'my country': 'mijn land', 'Please quote shipping to': 'Graag een verzendofferte naar', 'for this order:': 'voor deze bestelling:', 'Order value:': 'Orderwaarde:', 'incl. VAT.': 'incl. btw.', 'Delivery address:': 'Bezorgadres:',
    'Thank you, we will be in touch within 24 hours.': 'Bedankt, we nemen binnen 24 uur contact op.',
    'Netherlands': 'Nederland', 'Belgium': 'België', 'Germany': 'Duitsland', 'France': 'Frankrijk', 'Austria': 'Oostenrijk', 'Denmark': 'Denemarken', 'Luxembourg': 'Luxemburg', 'Italy': 'Italië', 'Spain': 'Spanje', 'Sweden': 'Zweden', 'Ireland': 'Ierland', 'Poland': 'Polen', 'Czechia': 'Tsjechië', 'Hungary': 'Hongarije', 'Romania': 'Roemenië', 'Greece': 'Griekenland', 'Other EU': 'Ander EU-land', 'United Kingdom': 'Verenigd Koninkrijk', 'Switzerland': 'Zwitserland', 'Norway': 'Noorwegen', 'Finland': 'Finland', 'Portugal': 'Portugal', 'Slovakia': 'Slowakije', 'Slovenia': 'Slovenië', 'Croatia': 'Kroatië', 'Bulgaria': 'Bulgarije', 'Estonia': 'Estland', 'Latvia': 'Letland', 'Lithuania': 'Litouwen', 'Malta': 'Malta', 'Cyprus': 'Cyprus', 'Iceland': 'IJsland', 'United States': 'Verenigde Staten', 'Canada': 'Canada', 'Australia': 'Australië', 'New Zealand': 'Nieuw-Zeeland', 'Another country': 'Ander land'
  } : (C.ui || {});  // German and French texts come from data/<lang>/js.json
  // `asking`: the chosen country orders by request (data/markets.json), then the words of uiAsk replace the normal ones
  let asking = false;
  const t = (s) => (asking && (C.uiAsk || {})[s]) || T[s] || (C.uiOpen || {})[s] || s;
  const money = (n) => C.ui ? (Math.round(n * 100) / 100).toLocaleString(LNG === 'fr' ? 'fr-FR' : 'de-DE', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }) + '\u00a0€' : '€' + (Math.round(n * 100) / 100).toLocaleString(NL ? 'nl-NL' : 'en-IE', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const exn = (n) => Math.round(n / 1.21 * 100) / 100;
  const exv = (v) => v.price_ex != null ? v.price_ex : exn(v.price);
  const byId = {}; C.products.forEach(p => byId[p.id] = p);
  const bySku = {}; C.products.forEach(p => p.variants.forEach(v => bySku[v.sku] = { p, v }));
  // photo of a specific variant (null when we have no photo of exactly that version); keys are one option value or all values joined with '|'
  const imgIndex = (p, v) => { const m = p.image_by_option || {}; const vals = Object.values(v.options || {}); const all = m[vals.join('|')]; if (all != null) return all; const hit = vals.find(x => m[x] != null); return hit != null ? m[hit] : null; };
  const imgFor = (p, v) => p.images[imgIndex(p, v)] || p.images[0] || '';
  const bundleById = {}; (C.bundles || []).forEach(b => bundleById[b.id] = b);
  // kits without their own Shopify variant cannot go through the online checkout yet: route them to a proforma instead of a dead end
  const kitVariantSku = (l) => { const b = bundleById[l.id] || { items: [] }; const S0 = C.shopify; const real0 = (sku) => (S0 && S0.alias && S0.alias[sku]) || sku; const g = b.items.map((it, i) => it.choices ? (l.skus || [])[i] : null).filter(Boolean).slice(0, 3); return 'KIT-' + l.id.toUpperCase() + (g.length ? '-' + g.map(real0).join('-') : ''); };
  const manualKits = () => cart.some(l => l.type === 'bundle' && !(C.shopify && C.shopify.variants && C.shopify.variants[kitVariantSku(l)]));

  /* ---------- cart ---------- */
  const KEY = 'pegasus_cart_v1';
  let cart = [];
  try { const c = JSON.parse(localStorage.getItem(KEY) || '[]'); cart = Array.isArray(c) ? c.filter(l => l && Number.isFinite(+l.price) && Number.isInteger(+l.qty) && +l.qty > 0) : []; } catch (e) { cart = []; }
  // show the cart in the language of the page, also when it was filled in another language
  cart.forEach(l => { const h = l.type === 'product' && bySku[(l.skus || [])[0]]; if (h) { l.title = h.p.name; l.sub = h.v.label + ' · ' + h.v.sku; } });
  const save = () => { localStorage.setItem(KEY, JSON.stringify(cart)); renderCart(); };
  const lineKey = (l) => l.type + ':' + l.id + ':' + (l.skus || []).join('+');
  function addLine(line) {
    const k = lineKey(line);
    const ex = cart.find(l => lineKey(l) === k);
    if (ex) ex.qty += line.qty; else cart.push(line);
    save(); openCart(); toast(t('Added to your cart'));
  }
  function setQty(i, q) { if (q <= 0) cart.splice(i, 1); else cart[i].qty = q; save(); }
  const subtotal = () => cart.reduce((s, l) => s + l.price * l.qty, 0);
  const SHIP = C.brand.shipping || { zones: [], oversize_categories: [], oversize_price: 0 };
  const zoneOf = (country) => SHIP.zones.find(z => z.countries.includes(country)) || SHIP.zones.find(z => z.id === 'eu') || { price: 0 };
  // country: the customer's own choice, else a guess from the browser time zone, else the Netherlands. The German and French shop start in their own country.
  const TZ = { Amsterdam: 'Netherlands', Brussels: 'Belgium', Berlin: 'Germany', Busingen: 'Germany', Paris: 'France', Luxembourg: 'Luxembourg', Vienna: 'Austria', Copenhagen: 'Denmark', Rome: 'Italy', Madrid: 'Spain', Lisbon: 'Portugal', Stockholm: 'Sweden', Helsinki: 'Finland', Dublin: 'Ireland', Warsaw: 'Poland', Prague: 'Czechia', Bratislava: 'Slovakia', Budapest: 'Hungary', Ljubljana: 'Slovenia', Zagreb: 'Croatia', Bucharest: 'Romania', Sofia: 'Bulgaria', Athens: 'Greece', Tallinn: 'Estonia', Riga: 'Latvia', Vilnius: 'Lithuania', Malta: 'Malta', Nicosia: 'Cyprus', London: 'United Kingdom', Belfast: 'United Kingdom', Longyearbyen: 'Norway', Famagusta: 'Cyprus', Zurich: 'Switzerland', Oslo: 'Norway', Reykjavik: 'Iceland' };
  const CA_TZ = /^(Toronto|Montreal|Vancouver|Edmonton|Calgary|Winnipeg|Halifax|Regina|Moncton|St_Johns|Glace_Bay|Goose_Bay|Whitehorse|Dawson|Dawson_Creek|Fort_Nelson|Yellowknife|Inuvik|Iqaluit|Rankin_Inlet|Resolute|Cambridge_Bay|Swift_Current|Thunder_Bay|Nipigon|Rainy_River|Atikokan|Creston)$/;
  const US_TZ = /^America\/(New_York|Detroit|Chicago|Denver|Phoenix|Los_Angeles|Anchorage|Boise|Juneau|Sitka|Nome|Adak|Metlakatla|Yakutat|Menominee|Indianapolis|Louisville|Indiana\/.+|Kentucky\/.+|North_Dakota\/.+)$/;
  const KNOWN = SHIP.zones.flatMap(z => z.countries).filter(c => c !== 'Other EU');
  function getCountry() {
    let c = null; try { c = localStorage.getItem('pegasus_country'); } catch (e) {}
    if (KNOWN.includes(c)) return c;
    try {
      const z = Intl.DateTimeFormat().resolvedOptions().timeZone || '', area = z.split('/')[0], city = z.split('/').pop();
      const g = TZ[city] || (area === 'Australia' ? 'Australia' : /^(Auckland|Chatham)$/.test(city) ? 'New Zealand' : /^(Canary|Ceuta)$/.test(city) ? 'Spain' : /^(Madeira|Azores)$/.test(city) ? 'Portugal' : area === 'Canada' || (area === 'America' && CA_TZ.test(city)) ? 'Canada' : area === 'US' || (area === 'America' && US_TZ.test(z)) || city === 'Honolulu' ? 'United States' : /^(America|Asia|Africa|Pacific|Indian|Atlantic|Antarctica|Europe)$/.test(area) ? 'Another country' : null);
      if (KNOWN.includes(g) && (!C.near || C.near.includes(g))) return g;
    } catch (e) {}
    return C.home || 'Netherlands';
  }
  // Same rule as the Shopify checkout: the normal rate once per order, a roof hatch EUR 29. Two hatches: only Shopify knows the exact amount. Three or more: pallet quote.
  function shipping(st, country) {
    const zone = zoneOf(country); const short = C.iso[country] || (country === 'Another country' ? '' : t(country));
    const isHatch = (l) => SHIP.oversize_categories.includes((byId[l.id] || {}).category);
    const hatches = cart.reduce((n, l) => n + (isHatch(l) ? l.qty : 0), 0);
    if (zone.price == null) return { price: 0, quote: true, reason: 'country', short, hatches };
    if (hatches >= 3) return { price: 0, quote: true, reason: 'pallet', short, hatches };
    if (hatches === 2) return { price: 0, unknown: true, short, hatches };
    return { price: (cart.some(l => !isHatch(l)) ? zone.price : 0) + (hatches ? SHIP.oversize_price : 0), short, hatches };
  }
  // products without a Shopify variant cannot go through the online checkout
  const variantId = (l) => { const S = C.shopify; const sku = (l.skus || [])[0]; return S && S.variants && S.variants[(S.alias && S.alias[sku]) || sku]; };
  const isOut = (l) => ((bySku[(l.skus || [])[0]] || {}).v || {}).out;
  // countries that order by request (data/markets.json): the customer sends a list and receives an offer
  const closedFor = (c) => (C.closed || []).includes(c) || ((C.closedEl || []).includes(c) && cart.some(l => ((bySku[(l.skus || [])[0]] || {}).v || {}).el));
  const quoteReason = (sh) => (cart.some(isOut) ? 'stock' : null) || sh.reason || (closedFor(getCountry()) ? 'market' : null) || (cart.some(l => l.type === 'product' && !variantId(l)) ? 'item' : null);
  // buttons, cart title and checkout heading follow the country of the customer, also when the page was built for another country
  const WORDS = [['.drawer-head b', 'Your cart'], ['#checkout-btn', 'Secure checkout'], ['#add-btn, #sticky-add, .plist [data-add-sku]', 'Add to cart'], ['.checkout .eyebrow', 'Checkout'], ['.checkout h1', 'Review your order.']];
  const pdpEl = $('[data-pdp]');
  let shown = !!C.ask;
  function setMode() {
    const c = getCountry(), pp = pdpEl && byId[pdpEl.dataset.pdp];
    asking = closedFor(c) || ((C.closedEl || []).includes(c) && !!pp && pp.variants.every(v => v.el));
    if (asking !== shown) {
      WORDS.forEach(([sel, k]) => $$(sel).forEach(el => { const n = [...el.childNodes].find(x => x.nodeType === 3 && x.data.trim()); if (n) n.data = t(k) + ' '; }));
      const pay = $('.drawer-foot > p:last-child');
      if (pay) {
        if (!pay.dataset.static) pay.dataset.static = pay.textContent;
        pay.textContent = asking === !!C.ask ? pay.dataset.static : t('PAY');
      }
      shown = asking;
    }
    // line under the buy button: this country orders by request, or orders directly while the page says that the home country does not
    const row = pdpEl && $('.buy-row'), fixed = $('.market-note:not(#land-note)');
    let note = $('#land-note');
    if (fixed) fixed.hidden = !asking;
    const key = asking ? 'LAND' : 'DIRECT', txt = !row || asking === !!C.ask || t(key) === key ? '' : t(key).replace('{land}', t(c));
    if (txt && !note) { note = document.createElement('p'); note.id = 'land-note'; note.className = 'market-note'; row.after(note); }
    if (note) { note.textContent = txt; note.hidden = !txt; }
  }
  const count = () => cart.reduce((s, l) => s + l.qty, 0);

  function renderCart() {
    if ((C.closed || []).length || (C.closedEl || []).length) setMode();
    $$('.cart-count').forEach(el => el.textContent = count() || '');
    const body = $('#cart-body'); if (!body) return;
    if (!cart.length) {
      let restore = '';
      try { const h = JSON.parse(localStorage.getItem('pegasus_handoff') || 'null'); if (h && h.lines && h.lines.length && Date.now() - h.t < 2 * 3600 * 1000) restore = '<br><br><button class="btn btn-sm" data-restore>' + t('Restore previous cart') + '</button>'; } catch (e) {}
      body.innerHTML = '<div class="empty"><b>' + t('Your cart is empty') + '</b>' + t('Add a rooftop ventilator, an interior valve or an accessory to get started.') + '<br><br><a class="btn btn-dark btn-sm" href="' + url('shop.html') + '">' + t('Browse the shop') + '</a>' + restore + '</div>';
    } else {
      body.innerHTML = cart.map((l, i) => `
        <div class="ci">
          <img src="${ROOT + l.image}" alt="">
          <div><b>${l.title}</b><span>${l.sub || ''}</span>
            <div class="ci-qty"><button data-q="${i}:-1" aria-label="${t('Decrease')}">−</button><i>${l.qty}</i><button data-q="${i}:1" aria-label="${t('Increase')}">+</button></div>
          </div>
          <div class="ci-price">${money(l.price * l.qty)}<br><a class="rm" data-rm="${i}" href="#">${t('Remove')}</a></div>
        </div>`).join('');
    }
    const st = subtotal();
    const country = getCountry();
    const sh = shipping(st, country);
    const ship = sh.price || 0;
    $('#cart-sub').textContent = money(st);
    const lbl = $('#cart-ship-lbl'); if (lbl) lbl.textContent = t('Shipping') + (sh.short ? ' (' + sh.short + ')' : '');
    const ask = closedFor(country);
    const shipTxt = st === 0 ? '–' : sh.quote || (sh.unknown && ask) ? t('In your quote') : sh.unknown ? t('Exact amount in the next step') : money(ship);
    const totalTxt = money(st + ship) + (st && (sh.quote || sh.unknown) ? ' + ' + t('shipping') : '');
    $('#cart-ship').textContent = shipTxt; $('#cart-total').textContent = totalTxt;
    const txt = $('#ship-txt'); if (txt) { txt.textContent = !st ? '' : sh.quote || (sh.unknown && ask) ? t('Your shipping price comes by email before you order.') : sh.unknown ? t('Two hatches: you see the exact shipping cost at checkout, before you pay.') : ''; txt.parentElement.style.display = txt.textContent ? '' : 'none'; }
    const dn = $('#drawer-note'); if (dn) dn.textContent = zoneOf(country).price == null ? t('Outside the EU you receive a price with shipping by email first. Choose your country at checkout.') : t('Shipping calculated for') + ' ' + t(country) + t('; change your country at checkout.');
    const co = $('#checkout-btn'); if (co) co.classList.toggle('disabled', !cart.length);
    body.onclick = (e) => {
      const q = e.target.closest('[data-q]'); if (q) { const [i, d] = q.dataset.q.split(':').map(Number); setQty(i, cart[i].qty + d); }
      const r = e.target.closest('[data-rm]'); if (r) { e.preventDefault(); setQty(+r.dataset.rm, 0); }
      if (e.target.closest('[data-restore]')) { try { const h = JSON.parse(localStorage.getItem('pegasus_handoff') || 'null'); if (h && h.lines) { cart = h.lines; localStorage.removeItem('pegasus_handoff'); save(); toast(t('Cart restored')); } } catch (x) {} }
    };
    // checkout page summary
    const sum = $('#co-lines');
    if (sum) {
      sum.innerHTML = cart.length ? cart.map(l => `<div class="row"><span>${l.qty} × ${l.title}<br><small class="muted">${l.sub || ''}</small></span><b>${money(l.price * l.qty)}</b></div>`).join('') : '<p class="muted">' + t('Your cart is empty.') + '</p>' + (C.ui ? '<a class="btn btn-dark btn-sm" href="' + url('shop.html') + '">' + t('Browse the shop') + '</a>' : '');
      $('#co-sub').textContent = money(st); $('#co-ship').textContent = shipTxt; $('#co-total').textContent = totalTxt;
      const cob = $('#co-btn'); if (cob) cob.classList.toggle('disabled', !cart.length);
      renderQuote(st, sh, country);
      if (!cart.length) $('#co-ship').textContent = '–';
    }
  }
  // checkout page: EU orders go to Shopify, everything the online checkout cannot price gets a short quote form in the same step
  function renderQuote(st, sh, country) {
    const z = zoneOf(country); const why = cart.length ? quoteReason(sh) : null;
    const cd = $('#co-delivery');
    if (cd) cd.textContent = z.price == null || sh.quote ? t('We state the delivery time in your quote.') : (sh.unknown ? '' : t('Shipping') + COL + (ship0(sh, z)) + ' ' + t('per order') + '. ') + (C.holiday && new Date() < HOLIDAY_END ? (z.id === 'nl' || z.id === 'be' ? t('Holiday break: delivery on 5 January.') : t('Holiday break: we ship again from 4 January.') + ' ' + t('Delivery time') + COL + (LNG === 'de' ? t(C.days[z.id]).replace(/^N/, 'n') : t(C.days[z.id]).toLowerCase()) + ' ' + t('after dispatch') + '.') : t('Delivery time') + COL + (LNG === 'de' ? t(C.days[z.id]).replace(/^N/, 'n') : t(C.days[z.id]).toLowerCase()) + ' ' + t('after dispatch') + '.');
    const q = $('#co-quote'); if (!q) return;
    q.hidden = !why; $('#co-pay').hidden = $('#co-next').hidden = !!why || (!cart.length && closedFor(country));
    if (!why) return;
    $('#cq-why').textContent = t({ country: 'Orders outside the EU go by quote, because the carrier price depends on your address.', pallet: 'Three or more roof hatches ship on a pallet, so we work out the shipping cost for your address.', item: 'One product in your cart is not in our online checkout. You order it by email at the price shown here.', stock: 'One product in your cart is temporarily unavailable. We tell you the delivery time by email before you order.', market: 'Orders to this country go by request for now. You receive our offer by email.' }[why]);
    $('#cq-duties').hidden = z.price != null;
    const f = $('#quote-form'); const other = country === 'Another country';
    $('#cq-other').hidden = !other; f.elements.other_country.required = other; f.elements.postcode.required = !other; $('#cq-postcode label').textContent = t(other ? 'Postcode (if you have one)' : 'Postcode');
    f.elements.country.value = country;
    f.elements.order.value = cart.map(l => l.qty + ' x ' + l.title + (l.sub ? ' (' + l.sub + ')' : '') + ' = ' + money(l.price * l.qty)).join('\n');
    f.elements.order_value.value = money(st) + ' ' + t('incl. VAT');
  }
  const ship0 = (sh, z) => money(sh.price || z.price);
  const openCart = () => { $('#drawer')?.classList.add('open'); $('#overlay')?.classList.add('open'); document.body.style.overflow = 'hidden'; };
  const closeCart = () => { $('#drawer')?.classList.remove('open'); $('#overlay')?.classList.remove('open'); document.body.style.overflow = ''; };
  $$('[data-open-cart]').forEach(b => b.addEventListener('click', (e) => { e.preventDefault(); openCart(); }));
  $$('[data-close-cart]').forEach(b => b.addEventListener('click', closeCart));
  $('#overlay')?.addEventListener('click', () => { closeCart(); closeSearch(); });
  let toastT; function toast(msg) { const t = $('#toast'); if (!t) return; t.querySelector('span').textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600); }

  // quick add from cards
  document.addEventListener('click', (e) => {
    const a = e.target.closest('[data-add-sku]'); if (!a) return;
    e.preventDefault();
    const { p, v } = bySku[a.dataset.addSku] || {};
    if (!p || v.price == null || v.out) { location.href = url('products/' + a.dataset.product + '.html'); return; }
    addLine({ type: 'product', id: p.id, skus: [v.sku], title: p.name, sub: v.label + ' · ' + v.sku, price: v.price, qty: 1, image: imgFor(p, v) });
  });

  /* ---------- search ---------- */
  const openSearch = () => { $('#search').classList.add('open'); setTimeout(() => $('#search-input')?.focus(), 50); };
  const closeSearch = () => $('#search')?.classList.remove('open');
  $$('[data-open-search]').forEach(b => b.addEventListener('click', (e) => { e.preventDefault(); openSearch(); }));
  $('#search-close')?.addEventListener('click', closeSearch);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeSearch(); closeCart(); $('#mnav')?.classList.remove('open'); } });
  // one search for the panel in the header and for the shop page, so both give the same number of results
  const norm = (t) => plain(t).replace(/[\s-]+/g, '');
  const idx = C.products.map(p => ({ p, txt: plain(p.name + ' ' + p.tagline + ' ' + p.summary + ' ' + p.variants.map(v => v.sku + ' ' + v.label).join(' ') + ' ' + p.category + ' ' + ((C.syn || {})[p.category] || '')), n: norm(p.name + ' ' + p.variants.map(v => v.sku).join(' ')) }))
      .concat((C.bundles || []).map(b => ({ b, txt: plain(b.name + ' kit bundle ' + b.tagline + ' ' + b.summary), n: norm(b.name + ' kit') })));
  const found = (x, q) => q.split(/\s+/).every(w => x.txt.includes(w)) || x.n.includes(norm(q));
  const si = $('#search-input');
  if (si) {
    const res = $('#search-res');
    si.addEventListener('input', () => {
      const q = plain(si.value.trim());
      if (!q) { res.innerHTML = ''; return; }
      const all = idx.filter(x => found(x, q));
      if (C.ui) { const at = (x) => { const i = x.n.indexOf(norm(q)); return i < 0 ? 999 : i; }; all.sort((a, b) => at(a) - at(b)); }  // German and French: name matches first
      const hits = all.slice(0, 8);
      res.innerHTML = hits.map(x => x.p
        ? `<a href="${url('products/' + x.p.id + '.html')}"><img src="${ROOT + x.p.images[0]}" alt=""><div><b>${x.p.name}</b><span>${x.p.tagline}</span></div></a>`
        : `<a href="${PAGES}bundles/${x.b.id}.html"><img src="${ROOT + x.b.images[0]}" alt=""><div><b>${x.b.name} <em class="gold">· Kit</em></b><span>${x.b.tagline}</span></div></a>`).join('') + (all.length > 8 ? `<a class="search-more" href="${url('shop.html')}?q=${encodeURIComponent(si.value.trim())}">${t('See all')} ${all.length} ${t('results')}</a>` : '') || '<p class="muted">' + t('No results. Try "Le Mans", "12V", "hatch" or an article number.') + '</p>';
    });
  }

  /* ---------- PDP ---------- */
  const pdp = $('[data-pdp]');
  if (pdp) {
    const p = byId[pdp.dataset.pdp];
    const optNames = Object.keys(p.variants[0].options || {});
    const want0 = new URLSearchParams(location.search).get('sku');  // feed links open the page on the advertised variant
    let sel = { ...(p.variants.find(v => v.sku === want0) || p.variants[0]).options };
    const cur = () => p.variants.find(v => optNames.every(k => v.options[k] === sel[k])) || p.variants.find(v => v.options[optNames[0]] === sel[optNames[0]]) || p.variants[0];
    function renderOpts() {
      optNames.forEach(k => {
        const box = $(`[data-opt="${k}"]`); if (!box) return;
        const vals = [...new Set(p.variants.map(v => v.options[k]))];
        box.innerHTML = vals.map(val => {
          const avail = p.variants.some(v => v.options[k] === val && optNames.every(o => o === k || v.options[o] === sel[o]));
          const sw = /colour|kleur|farbe|couleur/i.test(k) ? `<i class="sw" style="background:${swatch(val)}"></i>` : '';
          return `<button class="opt ${sel[k] === val ? 'on' : ''} ${avail ? '' : 'dim'}" data-k="${k}" data-v="${val}" ${avail ? '' : 'title="' + t('Not available with the current selection; selecting it switches the other option') + '"'}>${sw}${val}</button>`;
        }).join('');
        const lbl = $(`[data-opt-label="${k}"]`); if (lbl) lbl.textContent = sel[k];
      });
      const v = cur();
      $('#pdp-sku').textContent = t('Article no.') + ' ' + v.sku;
      $('#pdp-price').textContent = v.price == null ? t('Quote') : money(v.price);
      const pin = $('#pdp-ex'); if (pin && v.price != null) pin.textContent = money(exv(v));
      const sp = $('#sticky-price'); if (sp) sp.innerHTML = v.price == null ? t('Quote') : money(v.price) + '<small> ' + t('incl. VAT') + '</small>';
      // gallery follows the chosen option when the product maps options to images
      const ii = imgIndex(p, v); if (ii != null) { const th = $$('.thumbs button')[ii]; if (th && !th.classList.contains('on')) th.click(); }
      const pn = $('#photo-note'); if (pn) pn.hidden = !(ii == null && optNames.some(k => /colour|kleur|farbe|couleur/i.test(k) && new Set(p.variants.map(x => x.options[k])).size > 1));
      const ml = $('#motorless-note'); if (ml) ml.hidden = !v.motorless;
      const out = $('#out-note'); if (out) { out.hidden = !v.out; $('.buy-row').hidden = !!v.out; const sa = $('#sticky-add'); if (sa) sa.hidden = !!v.out; $('#out-link').href = url('contact.html') + '?levertijd=' + encodeURIComponent(v.sku); }
      const ss = $('#seller-sku'); if (ss) ss.textContent = t('Article no.') + ' ' + v.sku;
      updateAddons();
    }
    function swatch(val) {
      const m = { 'white': '#FFFFFF', 'black': '#111', 'grey': '#9A9A9A', 'light grey': '#CFCFCF', 'dark grey': '#55585C', 'light grey / dark grey': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)', 'wit': '#FFFFFF', 'zwart': '#111', 'grijs': '#9A9A9A', 'lichtgrijs': '#CFCFCF', 'donkergrijs': '#55585C', 'weiß': '#FFFFFF', 'schwarz': '#111', 'grau': '#9A9A9A', 'hellgrau': '#CFCFCF', 'dunkelgrau': '#55585C', 'hellgrau / dunkelgrau': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)', 'blanc': '#FFFFFF', 'noir': '#111', 'gris': '#9A9A9A', 'gris clair': '#CFCFCF', 'gris foncé': '#55585C', 'gris clair / gris foncé': 'linear-gradient(90deg,#CFCFCF 50%,#55585C 50%)' };
      return m[val.toLowerCase()] || '#ddd';
    }
    pdp.addEventListener('click', (e) => {
      const b = e.target.closest('.opt[data-k]'); if (!b) return;
      sel[b.dataset.k] = b.dataset.v;
      // realign other options to a valid variant
      if (!p.variants.some(v => optNames.every(k => v.options[k] === sel[k]))) {
        const v = p.variants.find(v => v.options[b.dataset.k] === b.dataset.v); sel = { ...v.options };
      }
      renderOpts();
    });
    const qtyI = $('#qty');
    const getQ = () => { const q = Math.max(1, parseInt(qtyI?.value, 10) || 1); if (qtyI) qtyI.value = q; return q; };
    $('#qty-minus')?.addEventListener('click', () => { qtyI.value = Math.max(1, getQ() - 1); updateAddons(); });
    $('#qty-plus')?.addEventListener('click', () => { qtyI.value = getQ() + 1; updateAddons(); });
    qtyI?.addEventListener('change', () => { getQ(); updateAddons(); });
    function addonVariant(i) {
      const ap = byId[i.dataset.product]; if (!ap) return bySku[i.dataset.sku];
      // an explicit choice in the add-on picker wins; otherwise follow the colour / voltage of the main product
      const pick = i.parentElement.querySelector('.addon-var');
      if (pick && pick.dataset.user === '1' && bySku[pick.value]) return bySku[pick.value];
      const want = cur().options || {};
      const match = ap.variants.find(v => v.price != null && !v.out && Object.keys(v.options || {}).every(k => !want[k] || v.options[k] === want[k]) && Object.keys(want).some(k => v.options && v.options[k] === want[k]));
      return match ? { p: ap, v: match } : bySku[i.dataset.sku];
    }
    function renderPick(row, ap, v) {
      const tiles = row.querySelector('.addon-tiles'); const vars = row.querySelector('.addon-vars'); if (!tiles || !vars) return;
      $$('.tile', tiles).forEach(t => t.classList.toggle('on', t.dataset.pid === ap.id));
      const priced = ap.variants.filter(x => x.price != null && !x.out);
      const key = ap.id + '|' + v.sku; if (vars.dataset.key === key) return; vars.dataset.key = key;
      vars.innerHTML = priced.length > 1 ? priced.map(x => { const xo = x.options || {}, col = xo.Colour || xo.Kleur || xo.Farbe || xo.Couleur; const hasImg = imgIndex(ap, x) != null; return `<button type="button" class="opt vchip${x.sku === v.sku ? ' on' : ''}" data-sku="${x.sku}">${hasImg ? `<img src="${ROOT + imgFor(ap, x)}" alt="">` : col ? `<i class="sw" style="background:${swatch(col)}"></i>` : ''}${x.label} <small>${money(x.price)}</small></button>`; }).join('') : '';
    }
    function syncAddonRow(i) {
      const { p: ap, v } = addonVariant(i); const row = i.parentElement;
      const pick = row.querySelector('.addon-var'); if (pick && pick.value !== v.sku) pick.value = v.sku;
      const grp = row.classList.contains('addon-group');
      const ttl = row.querySelector('.addon-title'); if (ttl && !grp && ttl.textContent !== ap.short_name) ttl.textContent = ap.short_name;
      const im = row.querySelector('.addon-main img'); const want = imgFor(ap, v); if (im && want && im.dataset.src !== want) { im.src = ROOT + want; im.dataset.src = want; im.dataset.pid = ap.id; }
      const sub = row.querySelector('.addon-sub'); if (sub) sub.textContent = (grp ? ap.short_name + (v.label !== ap.short_name ? ' · ' + v.label : '') : v.label) + ' · ' + v.sku;
      const pr = row.querySelector('.p'); if (pr) pr.textContent = '+ ' + money(v.price);
      renderPick(row, ap, v);
    }
    function updateAddons() {
      const v = cur(); const q = qtyI ? getQ() : 1; let total = (v.price || 0);
      $$('.addon input').forEach(syncAddonRow);
      $$('.addon input:checked').forEach(i => total += +(addonVariant(i).v.price));
      const tt = $('#addon-total'); if (tt) tt.innerHTML = money(total * q) + ' <small>(' + money(exn(total * q)) + ' ' + t('ex VAT') + ')</small>' + (q > 1 ? ' ' + t('for') + ' ' + q + ' ' + t('sets') : '');
      // same parts cheaper as a kit? compare the chosen set with every kit's item list
      const hint = $('#addon-kit-hint');
      if (hint) {
        const chosen = [v.sku].concat($$('.addon input:checked').map(i => addonVariant(i).v.sku)).sort().join('|');
        const kit = (C.bundles || []).find(b => b.items.length === chosen.split('|').length && b.items.every(it => it.qty === 1) && b.items.map(it => it.sku || (it.choices.find(s => chosen.split('|').includes(s)) || it.choices[0])).sort().join('|') === chosen);
        if (kit) { const full = kit.items.reduce((s, it) => s + bySku[it.sku || (it.choices.find(x => chosen.split('|').includes(x)) || it.choices[0])].v.price, 0); const kp = Math.floor(full * (1 - kit.discount)); hint.innerHTML = 'Same parts cheaper as a kit: <a href="' + ROOT + 'bundles/' + kit.id + '.html">' + kit.name + '</a> for <b>' + money(exn(kp)) + ' ex VAT</b> instead of ' + money(exn(full)) + '.'; hint.style.display = ''; }
        else hint.style.display = 'none';
      }
    }
    $$('.addon input').forEach(i => i.addEventListener('change', updateAddons));
    const chooseAddon = (row, sku) => { const s = row.querySelector('.addon-var'); const hit = bySku[sku]; if (!s || !hit) return; s.value = sku; s.dataset.user = '1'; const i = row.querySelector('input'); i.dataset.sku = hit.v.sku; i.dataset.product = hit.p.id; i.checked = true; updateAddons(); };
    $$('.addon-var').forEach(s => s.addEventListener('change', () => chooseAddon(s.parentElement, s.value)));
    $$('.addon').forEach(row => row.addEventListener('click', (e) => {
      const t = e.target.closest('.tile'); if (t) { const tp = byId[t.dataset.pid]; const first = tp && tp.variants.find(x => x.price != null && !x.out); if (first) chooseAddon(row, first.sku); return; }
      const ch = e.target.closest('.vchip'); if (ch) chooseAddon(row, ch.dataset.sku);
    }));
    // electric hatch: with or without control unit, the buyer has to choose
    const unitR = $$('#unit-choice input[name=unit]');
    unitR.forEach(x => x.addEventListener('change', () => { $('#ad-control-unit').checked = x.value === '1'; $('#unit-msg').hidden = true; updateAddons(); }));
    const add = () => {
      if (unitR.length && !unitR.some(x => x.checked)) { $('#unit-msg').hidden = false; $('#unit-choice').scrollIntoView({ block: 'center', behavior: 'smooth' }); unitR[0].focus({ preventScroll: true }); return; }
      const v = cur(); if (v.price == null || v.out) return;
      const q = getQ();
      addLine({ type: 'product', id: p.id, skus: [v.sku], title: p.name, sub: v.label + ' · ' + v.sku, price: v.price, qty: q, image: imgFor(p, v) });
      $$('.addon input:checked').forEach(i => { const { p: ap, v: av } = addonVariant(i); const aq = ap.id === 'control-unit' && p.category === 'roof-hatches' ? Math.ceil(q / 2) : q; addLine({ type: 'product', id: ap.id, skus: [av.sku], title: ap.name, sub: av.label + ' · ' + av.sku, price: av.price, qty: aq, image: imgFor(ap, av) }); i.checked = false; });
      unitR.forEach(x => { x.checked = false; });
      updateAddons();
    };
    $('#add-btn')?.addEventListener('click', add);
    $('#sticky-add')?.addEventListener('click', add);
    // gallery
    $$('.thumbs button').forEach(b => b.addEventListener('click', () => {
      $$('.thumbs button').forEach(x => x.classList.remove('on')); b.classList.add('on');
      const img = $('#gallery-img'); img.src = b.dataset.src; img.className = b.dataset.scene ? 'scene' : '';
    }));
    // tabs
    $$('.tab-nav button').forEach(b => b.addEventListener('click', () => {
      $$('.tab-nav button').forEach(x => x.classList.remove('on')); b.classList.add('on');
      $$('.tab-panel').forEach(x => x.classList.toggle('on', x.id === b.dataset.tab));
    }));
    renderOpts();
    document.body.classList.add('has-sticky');
  }

  /* ---------- Bundle builder ---------- */
  const bb = $('[data-bundle]');
  if (bb) {
    const b = bundleById[bb.dataset.bundle];
    const choice = b.items.map(it => it.sku || it.choices[0]);
    function calc() {
      let full = 0;
      b.items.forEach((it, i) => { const { v } = bySku[choice[i]]; full += v.price * it.qty; });
      const price = Math.floor(full * (1 - b.discount));
      return { full, price };
    }
    function render() {
      b.items.forEach((it, i) => {
        const { p, v } = bySku[choice[i]];
        const row = $(`[data-bitem="${i}"]`);
        row.querySelector('.b-price').innerHTML = money(exv(v) * it.qty) + `<small>${it.qty > 1 ? it.qty + ' × ' : ''}${v.sku}</small>`;
        const opts = row.querySelector('.b-opts');
        if (opts) opts.innerHTML = it.choices.map(s => `<button class="opt ${s === choice[i] ? 'on' : ''}" data-i="${i}" data-sku="${s}">${bySku[s].v.label}</button>`).join('');
      });
      const { full, price } = calc();
      $('#b-full').textContent = money(exn(full)); $('#b-price').textContent = money(exn(price)); $('#b-save').textContent = 'You save ' + money(exn(full) - exn(price)) + ' ex VAT (' + Math.round(b.discount * 100) + '%)'; const bi = $('#b-incl'); if (bi) bi.textContent = money(price) + ' incl. 21% VAT';
      const sp = $('#sticky-price'); if (sp) sp.innerHTML = money(exn(price)) + '<small> ex VAT</small>';
    }
    bb.addEventListener('click', (e) => { const o = e.target.closest('.opt[data-i]'); if (!o) return; choice[+o.dataset.i] = o.dataset.sku; render(); });
    const add = () => {
      const { price } = calc();
      const sub = b.items.map((it, i) => (it.qty > 1 ? it.qty + '× ' : '') + bySku[choice[i]].p.short_name + (bySku[choice[i]].v.label && bySku[choice[i]].v.label !== bySku[choice[i]].p.short_name ? ' (' + bySku[choice[i]].v.label + ')' : '')).join(' + ');
      addLine({ type: 'bundle', id: b.id, skus: choice.slice(), title: b.name, sub, price, qty: 1, image: b.images[0] });
    };
    $('#add-btn')?.addEventListener('click', add);
    $('#sticky-add')?.addEventListener('click', add);
    $$('.tab-nav button').forEach(bt => bt.addEventListener('click', () => {
      $$('.tab-nav button').forEach(x => x.classList.remove('on')); bt.classList.add('on');
      $$('.tab-panel').forEach(x => x.classList.toggle('on', x.id === bt.dataset.tab));
    }));
    render();
    document.body.classList.add('has-sticky');
  }

  /* ---------- Shop filters ---------- */
  const shop = $('[data-shop]');
  if (shop) {
    const cards = $$('[data-card]', shop);
    const state = { cat: new Set(), veh: new Set(), volt: new Set(), sort: 'featured', q: '' };
    const params = new URLSearchParams(location.search);
    if (params.get('cat')) state.cat.add(params.get('cat'));
    if (params.get('veh')) state.veh.add(params.get('veh'));
    if (params.get('q')) state.q = plain(params.get('q'));
    function apply() {
      let vis = 0;
      const hits = state.q ? new Set(idx.filter(x => x.p && found(x, state.q)).map(x => new URL(url('products/' + x.p.id + '.html'), location.href).pathname)) : null;
      cards.forEach(c => {
        const d = c.dataset;
        let ok = true;
        if (state.cat.size && !state.cat.has(d.cat)) ok = false;
        if (state.veh.size && ![...state.veh].some(v => (d.veh || '').split(',').includes(v))) ok = false;
        if (state.volt.size && ![...state.volt].some(v => (d.volt || '').split(',').includes(v))) ok = false;
        if (hits && !hits.has((c.querySelector('.card-title a') || {}).pathname)) ok = false;
        c.style.display = ok ? '' : 'none'; if (ok) vis++;
      });
      const grid = $('#shop-grid');
      const pv = (c, d) => { const p = +c.dataset.price; return p >= 99999 ? d : p; };
      const sorted = cards.slice().sort((a, b) => {
        if (state.sort === 'price-asc') return pv(a, 1e9) - pv(b, 1e9);
        if (state.sort === 'price-desc') return pv(b, -1) - pv(a, -1);
        if (state.sort === 'name') return a.dataset.name.localeCompare(b.dataset.name);
        return +a.dataset.order - +b.dataset.order;
      });
      sorted.forEach(c => grid.appendChild(c));
      $('#shop-count').textContent = vis + ' ' + (vis === 1 ? t('product') : t('products'));
      let em = $('#shop-empty'); if (!em) { em = document.createElement('div'); em.id = 'shop-empty'; em.className = 'empty'; em.innerHTML = '<b>' + t('No products match these filters') + '</b>' + t('Try fewer filters or search by article number.'); grid.parentNode.insertBefore(em, grid.nextSibling); }
      em.style.display = vis ? 'none' : '';
      const ap = $('#apply-f'); if (ap) ap.textContent = t('Show') + ' ' + vis + ' ' + (vis === 1 ? t('product') : t('products'));
      $$('[data-f]').forEach(i => { const [k, v] = i.dataset.f.split(':'); i.checked = state[k].has(v); });
    }
    $$('[data-f]').forEach(i => i.addEventListener('change', () => { const [k, v] = i.dataset.f.split(':'); i.checked ? state[k].add(v) : state[k].delete(v); apply(); }));
    $('#sort')?.addEventListener('change', (e) => { state.sort = e.target.value; apply(); });
    $('#shop-q')?.addEventListener('input', (e) => { state.q = plain(e.target.value.trim()); apply(); });
    $('#clear-f')?.addEventListener('click', () => { state.cat.clear(); state.veh.clear(); state.volt.clear(); state.q = ''; if ($('#shop-q')) $('#shop-q').value = ''; apply(); });
    $('#mob-filter')?.addEventListener('click', () => { $('.filters').classList.add('open'); document.body.style.overflow = 'hidden'; });
    $('#apply-f')?.addEventListener('click', () => { $('.filters').classList.remove('open'); document.body.style.overflow = ''; });
    apply();
  }

  /* ---------- checkout (hands the cart to Shopify Checkout) ---------- */
  const cof = $('#checkout-form');
  if (cof) {
    const cc = $('#co-country');
    if (cc) { cc.value = getCountry(); cc.addEventListener('change', () => { localStorage.setItem('pegasus_country', cc.value); renderCart(); }); }
    // A kit maps to one Shopify variant: KIT-<ID> plus the chosen option SKUs, in the same order the CSV import generated them
    const kitSku = (l) => {
      const b = bundleById[l.id] || { items: [] };
      const g = b.items.map((it, i) => it.choices ? (l.skus || [])[i] : null).filter(Boolean).slice(0, 3);
      const S0 = C.shopify; const real0 = (sku) => (S0 && S0.alias && S0.alias[sku]) || sku;
      return 'KIT-' + l.id.toUpperCase() + (g.length ? '-' + g.map(real0).join('-') : '');
    };
    cof.addEventListener('submit', (e) => {
      e.preventDefault();
      if (!cart.length) { toast(t('Your cart is empty')); return; }
      const country = getCountry();
      if (manualKits()) { try { window.umami && umami.track('kit-proforma', { kits: cart.filter(l => l.type === 'bundle').map(l => l.id).join(',') }); } catch (x) {} toast(t('Kits are ordered via proforma. Taking you to the order form.')); setTimeout(() => { location.href = url('contact.html') + '?quote=1&kit=1'; }, 1200); return; }
      const shq = shipping(subtotal(), country);
      if (quoteReason(shq)) { renderCart(); return; }
      const S = C.shopify;
      const real = (sku) => (S && S.alias && S.alias[sku]) || sku;
      const parts = [];
      for (const l of cart) {
        const id = S && S.variants && S.variants[l.type === 'bundle' ? kitSku(l) : real((l.skus || [])[0])];
        if (!id) { location.href = url('contact.html') + '?quote=1'; return; }
        parts.push(id + ':' + l.qty);
      }
      // hand the visible cart over to Shopify; keep a 2h backup so an abandoned checkout can be restored
      localStorage.setItem('pegasus_handoff', JSON.stringify({ t: Date.now(), lines: cart }));
      cart = []; save();
      location.href = S.store + (NL ? '/nl' : C.checkout || '') + '/cart/' + parts.join(',');  // Dutch pages open the nl-nl checkout; German and French only when that language is published in Shopify
    });
  }
  const qf = $('#quote-form');
  if (qf) qf.addEventListener('submit', (e) => {
    e.preventDefault(); if (!cart.length) return;
    const b = $('#cq-btn'), lbl = b.innerHTML; b.disabled = true; b.textContent = t('Sending…'); $('#cq-err').hidden = true;
    postForm(atob(qf.dataset.fs), new FormData(qf)).then(() => {
      try { window.umami && umami.track('offerte-land', { land: qf.elements.other_country.value || getCountry(), bedrag: Math.round(subtotal() * 100) / 100 }); } catch (x) {}
      localStorage.setItem('pegasus_handoff', JSON.stringify({ t: Date.now(), lines: cart })); cart = []; save();
      setTimeout(() => { location.href = url('thank-you.html') + '?form=1'; }, 250);
    }).catch(() => { $('#cq-err').hidden = false; b.disabled = false; b.innerHTML = lbl; });
  });
  const ty = $('#order-id'); if (ty) { const qp = new URLSearchParams(location.search); if (qp.get('form')) { $('#ty-order').style.display = 'none'; $('#ty-form').style.display = ''; $('#ty-eyebrow').textContent = t('Message received'); } else { ty.textContent = qp.get('o') ? ' ' + qp.get('o') : ''; } }

  /* ---------- forms: decode endpoint at runtime ---------- */
  $$('form[data-fs]:not(#quote-form)').forEach(f => { try { f.action = atob(f.dataset.fs); } catch (e) {} f.addEventListener('submit', () => { const b = f.querySelector('button'); if (b) { b.disabled = true; b.textContent = t('Sending…'); } }); });

  /* ---------- contact prefill ---------- */
  (function () {
    const ta = $('.contact-grid textarea'); if (!ta) return;
    const q = new URLSearchParams(location.search);
    if (q.get('datasheet')) ta.value = t('Please send me the technical datasheet and drawing for article') + ' ' + q.get('datasheet') + '.';
    if (bySku[q.get('levertijd')]) { const { p, v } = bySku[q.get('levertijd')]; ta.value = t('Please tell me when this product is available again:') + ' ' + p.name + (v.label !== p.short_name ? ' (' + v.label + ')' : '') + ', ' + v.sku + '.'; }
    if (q.get('onderdeel')) ta.value = t('Please send me the price and delivery time of this part:') + ' ' + q.get('onderdeel').slice(0, 60) + '.\n' + t('My fan, hatch or vehicle:') + ' ';
    if (q.get('maten')) ta.value = (q.get('soort') === 'roof' ? t('Flat area on my roof (length x width x roof thickness, mm):') : t('Hole in my roof (length x width x roof thickness, mm):')) + ' ' + q.get('maten').replace(/[^\d.,x? ]/g, '').slice(0, 40) + '.\n' + t('Vehicle:') + ' ';
    if (q.get('product') && byId[q.get('product')]) ta.value = t('Please send me a quote for:') + ' ' + byId[q.get('product')].name + '. ' + t('Vehicle / application:') + ' ';
    if (q.get('quote') && cart.length) {
      const country = getCountry();
      if (q.get('kit')) { ta.value = t('Please send me a proforma for this order:') + '\n' + cart.map(l => l.qty + ' x ' + l.title + (l.sub ? ' (' + l.sub + ')' : '')).join('\n') + '\n' + t('Order value:') + ' ' + money(subtotal()) + ' ' + t('incl. VAT.') + '\n' + t('Delivery country:') + ' ' + t(country) + '\n' + t('Delivery address:') + ' '; return; }
      ta.value = t('Please quote shipping to') + ' ' + t(country) + ' ' + t('for this order:') + '\n' + cart.map(l => l.qty + ' x ' + l.title + (l.sub ? ' (' + l.sub + ')' : '')).join('\n') + '\n' + t('Order value:') + ' ' + money(subtotal()) + ' ' + t('incl. VAT.') + '\n' + t('Delivery address:') + ' ';
    }
  })();

  /* ---------- roof hatch size check (hub.py) ---------- */
  (function () {
    const f = $('#fit'); if (!f) return; const res = $('#fit-res');
    // opening: 970 (+10) x 530 (+5) and 530 (+5) x 530 (+5) mm; outer frames 1080 x 640 and 640 x 640 mm; roof 30 to 70 mm (data sheets)
    const num = (n) => { const v = parseFloat(f.elements[n].value.replace(',', '.').replace(/[^\d.]/g, '')); return v > 0 ? v : null; };
    const mode = () => f.elements.mode.value;
    const sync = () => { $$('[data-m]', f).forEach(e => { e.hidden = e.dataset.m !== mode(); }); f.elements.l.placeholder = mode() === 'roof' ? '1100' : '970'; f.elements.b.placeholder = mode() === 'roof' ? '700' : '530'; $$('.fit-out', res).forEach(e => { e.hidden = true; }); };
    $$('input[name=mode]', f).forEach(r => r.addEventListener('change', sync));
    const fmt = (n) => String(Math.round(n * 10) / 10).replace('.', document.documentElement.lang === 'en' ? '.' : ',');
    f.addEventListener('submit', (e) => {
      e.preventDefault();
      let a = num('l'), c = num('b'), th = num('t'); const raw = th; const show = [];
      if (!a || !c) show.push('empty');
      else {
        const cm = a <= 200 && c <= 200; const thcm = !!th && th < 10; // a roof thickness under 10 can only be centimetres
        if (cm) { a *= 10; c *= 10; if (thcm) th *= 10; show.push('cm'); }
        const L = Math.max(a, c), B = Math.min(a, c); let out;
        if (mode() === 'roof') out = L >= 1080 && B >= 640 ? 'roof-large' : B >= 640 ? 'roof-small' : 'roof-none';
        else if (L >= 970 && L <= 980 && B >= 530 && B <= 535) out = 'hole-large';
        else if (L >= 530 && L <= 535 && B >= 530) out = 'hole-small';
        else out = L <= 980 && B <= 535 ? 'enlarge' : 'hole-big';
        const n = { L, B, sl: 530 - L, sb: 530 - B, ll: 970 - L, lb: 530 - B, R: raw || 0, T: thcm ? raw * 10 : raw || 0 };
        Object.keys(n).forEach(k => $$('[data-n=' + k + ']', res).forEach(s => { s.textContent = fmt(Math.max(0, n[k])); }));
        $$('[data-fit-thcm]', res).forEach(s => { s.hidden = !(cm && thcm); });
        $$('[data-fit-small]', res).forEach(s => { s.hidden = L > 535; });
        show.push(out); if (out !== 'roof-none' && out !== 'hole-big') show.push(!th ? 't-none' : th < 30 ? 't-thin' : th > 70 ? 't-thick' : 't-ok');
        if (!cm && raw >= 3 && raw < 10 && show.includes('t-thin')) show.push('t-cm');
        const q = '?soort=' + mode() + '&maten=' + encodeURIComponent(fmt(L) + ' x ' + fmt(B) + ' x ' + (th ? fmt(th) : '?'));
        $$('[data-fit-link]', res).forEach(x => { x.href = url('contact.html') + q; });
        try { window.umami && umami.track('meethulp', { uitkomst: out, dikte: show.find(x => x.startsWith('t-')) || '', plek: f.dataset.place }); } catch (x) {}
      }
      $$('.fit-out', res).forEach(o => { o.hidden = !show.includes(o.dataset.fit); });
    });
    sync();
  })();

  /* ---------- spare parts: search by number or name ---------- */
  (function () {
    const q = $('#part-q'); if (!q) return; const norm = (s) => plain(s).replace(/[\s\-·]+/g, '');
    const rows = $$('.prow').map(e => [e, norm(e.dataset.part)]);
    const run = () => {
      const words = q.value.toLowerCase().trim().split(/\s+/).map(norm).filter(Boolean); let n = 0;
      rows.forEach(([e, s]) => { const hit = words.every(w => s.includes(w)); e.hidden = !hit; n += hit; });
      $$('.plist').forEach(l => { const any = $$('.prow', l).some(e => !e.hidden); l.hidden = !any; if (l.previousElementSibling) l.previousElementSibling.hidden = !any; });
      $$('.pgroup').forEach(g => { g.hidden = !$$('.prow', g).some(e => !e.hidden); });
      $('#part-none').hidden = n > 0; $('#part-none-link').href = url('contact.html') + '?onderdeel=' + encodeURIComponent(q.value.trim());
    };
    q.addEventListener('input', run);
    const want = new URLSearchParams(location.search).get('q'); if (want) { q.value = want; run(); }
  })();

  /* ---------- newsletter / contact (demo) ---------- */
  $$('form[data-demo]').forEach(f => f.addEventListener('submit', (e) => { e.preventDefault(); toast(t('Thank you, we will be in touch within 24 hours.')); f.reset(); }));

  renderCart();
})();
