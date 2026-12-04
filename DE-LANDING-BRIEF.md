# Brief Duitse pagina Le Mans (directeur, 29 nov 2026)

Doel: één Duitse landingspagina voor de bestseller. Geen complete Duitse site (max 1 nieuwe pagina per week).

URL: /de/dachluefter-le-mans.html
Title (max 60): Le Mans Dachlüfter 850 m³/h, 12V/24V · Pegasus Depot
Description (120-160): Elektrischer Dachlüfter Le Mans: 850 m³/h saugen und blasen, 12V oder 24V, nur 64 mm hoch, EMV-geprüft. Versand nach Deutschland in 2 bis 3 Werktagen.
H1: Le Mans Dachlüfter für Wohnmobil, Pferdetransporter und Kastenwagen

Feiten (alleen uit data/catalog.json, id le-mans; niets erbij verzinnen):
- 850 m³/h, saugen und blasen (umkehrbar)
- 12V oder 24V DC, 80 W (ca. 6 A bei 12V), 2600 U/min
- 52 dB(A) bei voller Drehzahl
- 64 mm über dem Dach, 385 x 312 mm
- Dachausschnitt Ø 230 mm (Außenring Ø 245 mm), 1,3 kg
- ABS-Dachring, PA6-Haube, Weiß RAL 9010 oder Schwarz RAL 9005
- EMV-geprüfter Motor (Prüfbericht verfügbar)
- Zubehör: 3-Wege-Schalter, Drehzahlregler, Innenventil, Schneefilter
- Motorlose Ausführung mit gleichem Ausschnitt

Prijzen: per variant uit catalog.json (12V wit 127,05 incl. btw; overige varianten uitlezen in build.py, niet overtypen).
Verzending (shipping-returns.html): Deutschland 24,50 € pro Bestellung, 2 bis 3 Werktage; besteld vóór 15:00 op werkdagen gaat dezelfde dag weg.

FAQ (4, FAQPage): 12V oder 24V? · Passt er neben Solarmodule (64 mm)? · Wie laut ist er (52 dB(A))? · Was kostet der Versand nach Deutschland?

Techniek: hreflang de + en + nl + x-default, canonical, og-tags, Product JSON-LD met echte prijs, in sitemap.xml en llms.txt, Umami pagina + koopknop plek de-lemans, daarna `cd ../seo-gap && python3 indexnow.py pegasusdepot`.

Niet doen: geen 'getestet'-claim, geen beoordelingscijfers, geen nieuwe garantie- of retourbeloftes, geen bol-affiliatelinks, geen em- of en-dashes, geen levering beloven buiten de tabel.

---

# Brief Duitse pagina Turbo III (directeur, 4 dec 2026, GROTE_ZETTEN #21a)

Bouwvoorwaarde: pas bouwen na de meting van de-lemans op 13 dec (10+ DE/AT/CH-bezoekers, 2+ koopknop-kliks) of als die meting dan nog niet kan. Model: page_de_lemans() in build.py.

URL: /de/dachluefter-turbo-iii.html
Title (max 60): Turbo III Lüfter ohne Strom, 120 m³/h · Pegasus Depot
Description (120-160): Windbetriebener Dachlüfter Turbo III: ca. 120 m³/h bei 100 km/h, null Watt, nur 59,5 mm hoch, Ausschnitt 80 mm. Versand nach Deutschland in 2 bis 3 Werktagen.
H1: Turbo III Dachlüfter ohne Strom für Boot, Hundebox und Kastenwagen

Feiten (alleen uit data/catalog.json, id turbo-iii; niets erbij verzinnen):
- windbetrieben, kein Stromverbrauch, Funktion Absaugen
- ca. 120 m³/h bei 100 km/h (weniger bei niedriger Geschwindigkeit und im Stand)
- Haube Ø 210 mm, nur 59,5 mm hoch, 2 Kugellager
- Dachausschnitt Ø 80 mm, Einbautiefe 14,5 mm, Dachstärke 1 bis 17 mm
- mit Innengitter und Auf/Zu-Ventil, Montage ohne Kleber
- ABS, Weiß oder Schwarz, 0,55 kg

Prijzen: uitlezen uit catalog.json (02-6000 Weiß en 02-6100 Schwarz, nu 96,80 incl. btw), niet overtypen. Verzending: zone Germany uit BRAND['shipping'] (zoals de-lemans).

FAQ (4, FAQPage, vertaald uit catalog faq): Hilft er gegen Kondenswasser im Winter? · Kann ich ihn im Winter schließen? · Wie viel Luft bewegt er? · Passt er unter meinen Dachträger?

Interne link: van en naar /de/dachluefter-le-mans.html ('Mit Strom und auch im Stand: Le Mans').
Techniek: hreflang de + en + nl + x-default, canonical, og-tags, Product JSON-LD met echte prijs en gtin, sitemap.xml, llms.txt, Umami plek de-turbo, daarna indexnow.
Niet doen: geen 'getestet', geen beoordelingscijfers, geen nieuwe beloftes, geen bol-affiliatelinks, geen em- of en-dashes.
Meetpunt 18 dec (of 14 d na livegang): 10+ DE/AT/CH-bezoekers, 1+ koopknop-klik.
