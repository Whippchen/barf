# barf

BARF-Bestand, Wochenplan und Bestellerinnerungen (Kalender „BARF“, Datei `barf.ics`).

## Händler

- Lehner's Tierfutter: Abholung Di–Fr vormittags. Betriebsferien 24.12.2026–10.01.2027.
- Barfgold: 500-g-Packungen, in zwei Geschäften vor Ort vorrätig, keine Bestellung nötig.

## Dateien

- `bestand.csv`: Bestand je Zutat, Stand siehe `stand.txt`.
- `plan.csv`: Wochenplan für 700 g pro BARF-Tag.
- `futter.csv`: ab welchem Tag welche Futtermenge gilt; `barf.py` rechnet die Planmengen entsprechend um.
- `puffer.txt`: so viele Gramm pro BARF-Tag rechnet der Kalender bei den Bestellmengen zusätzlich (Reserve).
- `barf.py`: erzeugt `barf.ics` (`python3 -I barf.py`).
- Ein täglicher geplanter Auftrag übernimmt Änderungen der Futtermenge aus dem BARF-Rechner.
