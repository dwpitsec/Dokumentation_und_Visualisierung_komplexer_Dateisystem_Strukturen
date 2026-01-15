# Enterprise Structure Architect Pro v1.4

## Projektbeschreibung
Dieses Tool dient der grafischen Aufarbeitung von Verzeichnis- und Dateistrukturen. 
Es wurde unter Berücksichtigung von Enterprise-Standards (Modularity, OOP, Persistence) 
entwickelt.

## Technische Details
- **Sprache:** Python 3.13
- **GUI-Framework:** `tkinter` mit `ttkbootstrap` (Theming-Support)
- **Datenbank:** SQLite3 (lokale Datei: `structure_explorer_pro.db`)
- **PDF-Engine:** ReportLab
- **Architektur:** Event-driven mit Auto-Scan-Funktionalität

## Installation
Stellen Sie sicher, dass Python installiert ist, und führen Sie folgende Befehle aus:

```bash
pip install ttkbootstrap reportlab