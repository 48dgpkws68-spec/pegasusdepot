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
