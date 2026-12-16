# Design

## Context

Die AppBar enthält bereits zwei `PopupMenuButton` (Ansicht, Sicherung) und
einen Theme-Umschalter; die App kennt ihre Version über
`epuby/core/version.py` (`importlib.metadata`, Fallback `0.1.0`) und ihre Pfade
über `Config` (`db_dir`, `archive_dir`). Dialoge folgen in der App dem Muster
`ft.AlertDialog` mit `open=True`; Links werden über `webbrowser.open`
geöffnet (vgl. `context_menu.py`). Tests nutzen Stub-Page/Import-Smoke, weil
die GUI headless nicht startbar ist.

## Goals / Non-Goals

**Goals:**

- Ein zentraler „Über epuby“-Dialog mit Version, Laufzeit und Pfaden.
- Kopfzeilen-Aufbau (Texte/Werte) ohne GUI testbar halten.
- Minimalinvasiv: keine neuen Einstellungen, keine Update-Prüfung.

**Non-Goals:**

- Keine Lizenzdatei, keine Änderung der Release-Pipeline.
- Keine automatische Update-Prüfung oder Netzwerkabfrage.
- Keine Änderung an DB-Schema, Import/Export oder Reader.

## Decisions

**1. Trennung von Aufbau und Dialog.** `epuby/ui/components/about.py` bekommt
eine reine Funktion `about_entries(cfg)`, die eine Liste aus (Label, Wert)
liefert (App-Version, Flet, Python, DB, Archiv, Lizenz). Der Dialog selbst
(`build_about_dialog`) ist eine dünne Flet-Hülle. So ist der Inhalt per
`unittest` prüfbar, ohne Page/Flet-Context – analog zu den übrigen
UI-Smoke-Tests.

**2. Version und Laufzeit.** App-Version aus `version.app_version()` (Fallback
`0.1.0`), Flet aus `flet.__version__` (Fallback „unbekannt“), Python aus
`platform.python_version()`.

**3. Einstieg über die AppBar.** Ein `ft.IconButton` mit `Icons.INFO_OUTLINE`
und Tooltip „Über epuby“ neben dem Theme-Schalter öffnet den Dialog. Kein
neuer PopupMenu-Eintrag, damit der Zugang ein Klick bleibt und die
Sicherungs-Menüs unverändert bleiben.

**4. Link und Schließen.** Der Repository-Link ist ein `ft.TextButton`/`ft.Text`
mit `on_click`, das `webbrowser.open("https://github.com/DrGonzales/epuby")`
aufruft; ein „Schließen“-Button setzt `dialog.open = False` und `page.update()`.
Die URL steht als Konstante im Modul (testbar).

**5. Header-Badge = Version.** Das bestehende Badge (bisher „M1 · SQLite“)
behält Größe/Farbe, zeigt aber `version_label()` = `v` + `app_version()`.
Dieselbe Funktion nutzen Dialog und Badge, damit beide nie auseinanderlaufen;
der Fallback `v0.1.0` gilt für Quellstarts ohne installierte Metadaten.

## Risks / Trade-offs

- **Flet-Version intern:** `flet.__version__` ist vorhanden (1.1.4), aber kein
  offiziell garantiertes API; Fallback „unbekannt“ verhindert Abstürze.
- **Kein echter UI-Test:** Der Dialog wird nur strukturell geprüft; das
  visuelle Ergebnis bleibt Teil der manuellen GUI-Checkliste.
- **Zusätzlicher AppBar-Button:** Bei sehr schmalen Fenstern kann die Leiste
  enger werden; Icon-Buttons sind kompakt, daher vertretbar.
