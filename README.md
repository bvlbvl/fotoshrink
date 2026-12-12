# Fotoshrink – Praxistest

Dieses Desktop-Grundgerüst dient zur Beurteilung von Variante A mit lokalen Fotos. Es kopiert, verschiebt, verändert und löscht keine Fotos. Bestätigen und Aussortieren sind eine **Simulation**; Fortschritt und Auswahl bleiben nur während der Sitzung erhalten. Profile, echtes Aussortieren, Rückgängig und Bildexport folgen später.

## Start unter Windows

Python 3.10 oder neuer mit Tkinter installieren und im Projektordner in PowerShell ausführen:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python fotoshrink.py
```

Tkinter ist normalerweise in der Windows-Python-Installation enthalten. Pillow übernimmt die JPEG-Vorschau und EXIF-Ausrichtung. Keine Cloud oder Anmeldung nötig.

## Bedienung

Über „Einstellungen“ Quellordner, Ziel-Aliase und -Ordner, Buchstabentasten, Auffangordner und Auflösung festlegen. Anfangs sind drei Ziele vorhanden; weitere lassen sich hinzufügen und vorhandene entfernen. Die Bestätigung ist standardmäßig auf die Leertaste gelegt und kann auf Enter umgestellt werden. Speichern übernimmt die Werte dauerhaft in `%LOCALAPPDATA%\Fotoshrink\einstellungen.json`; sie werden beim nächsten Start geladen. Auflösung und Zielordner werden im Praxistest noch nicht für einen Export verwendet.

JPEGs im Quellordner werden natürlich sortiert angezeigt; Unterordner werden noch nicht durchsucht. Mit ← und → oder den Schaltflächen wechseln, mit Mausrad zoomen, bei Vergrößerung mit gedrückter linker Maustaste verschieben und mit 0 oder „Einpassen“ zurücksetzen. Die angezeigten Tasten oder Zielknöpfe wählen mehrere Ziele; die Bestätigungstaste oder die Schaltfläche bestätigt sie simuliert. D beziehungsweise die eingestellte Taste simuliert das Aussortieren. Beim Zurückkehren sind bestätigte Auswahl und Fortschritt sichtbar. Nicht bestätigte Änderungen gehen beim Wechsel verloren. Fehlerhafte Bilder können übersprungen werden.

## Prüfung und offene Praxiserfahrung

Automatisierte Prüfungen: `py -m unittest discover -s tests`. Der manuelle Windows-Praxistest mit eigenen großen JPEGs steht noch aus. Bitte dabei Ladezeit, Bedienreaktion beim Zoom und Verschieben, EXIF-Ausrichtung, Navigation und Lesbarkeit beurteilen und Beobachtungen hier ergänzen. Das Laden und Dekodieren läuft im Hintergrund; beim Zeichnen großer Vorschauen kann die Oberfläche kurz reagieren müssen. Die Vorschau ist auf 3000 Pixel Kantenlänge begrenzt und dient nicht zur Beurteilung der Exportqualität.
