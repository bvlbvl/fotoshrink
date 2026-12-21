# Fotoshrink

Fotoshrink sichtet lokale JPEG-Fotos, verteilt verkleinerte Kopien und verschiebt aussortierte Originale in einen Auffangordner. Die Anwendung verarbeitet Dateien tatsächlich; die Originale bleiben beim Verteilen unverändert.

## Ansicht

![Fotoshrink in der Standardansicht](assets/standard_view.png)

## Start unter Windows

Python 3.10 oder neuer mit Tkinter installieren und im Projektordner in PowerShell ausführen:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python fotoshrink.py
```

Tkinter ist normalerweise in der Windows-Python-Installation enthalten. Pillow übernimmt die JPEG-Vorschau und EXIF-Ausrichtung. Keine Cloud oder Anmeldung nötig.

## Windows-Download

Die eigenständige Windows-x64-Version gibt es unter [GitHub Releases](https://github.com/bvlbvl/fotoshrink/releases). Lade `Fotoshrink-v<VERSION>-Windows-x64.exe` aus dem gewünschten Release herunter und starte die Datei per Doppelklick. Python muss dafür nicht installiert sein.

Eine Schritt-für-Schritt-Anleitung auf Russisch steht in [ANLEITUNG_RU.md](ANLEITUNG_RU.md).

## Build und Veröffentlichung

Für einen lokalen Windows-x64-Build Python 3.13 installieren und in PowerShell ausführen:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\build.ps1
```

Das Skript führt die Tests aus, baut `dist\Fotoshrink.exe` und prüft den Programmstart mit einem temporären `%LOCALAPPDATA%`. In GitHub Actions lässt sich derselbe Build über **Actions → Windows release → Run workflow** starten; die EXE steht anschließend als Workflow-Artefakt bereit. Zum Veröffentlichen einer neuen Version den geprüften Commit auf `main` pushen und danach einen Versions-Tag erstellen und pushen:

```powershell
git switch main
git pull --ff-only
git tag v0.1.0
git push origin v0.1.0
```

Ein erfolgreicher Tag-Build erstellt den passenden GitHub Release und hängt die EXE an. Für weitere Versionen `v0.1.0` durch die neue Versionsnummer ersetzen.

## Bedienung

Über „Einstellungen“ Quellordner, Ziel-Aliase und -Ordner, Buchstabentasten, Auffangordner, Auflösung und JPEG-Qualität festlegen. Anfangs sind drei Ziele vorhanden; weitere lassen sich hinzufügen und vorhandene entfernen. Die Bestätigung ist standardmäßig auf die Leertaste gelegt und kann auf Enter umgestellt werden. „+ Profil“ erstellt ein weiteres benanntes Profil; über die Auswahl in der Kopfzeile kann gewechselt werden. Einstellungen, Zuordnungen und letztes Profil liegen in `%LOCALAPPDATA%\Fotoshrink\profile.json`. Bisherige Einstellungen aus `einstellungen.json` werden beim ersten Start übernommen.

JPEGs im Quellordner werden natürlich sortiert angezeigt. Optional werden Unterordner durchsucht; konfigurierte Ziel- und Auffangordner innerhalb der Quelle sind dabei ausgeschlossen. Mit ← und → oder den Schaltflächen wechseln, mit Mausrad zoomen, bei Vergrößerung mit gedrückter linker Maustaste verschieben und mit 0 oder „Einpassen“ zurücksetzen. Die angezeigten Tasten oder Zielknöpfe wählen mehrere Ziele; die Bestätigungstaste oder die Schaltfläche führt die Zuordnung aus. D beziehungsweise die eingestellte Taste sortiert das Original aus. Strg+Z macht eine Aktion rückgängig. Beim Zurückkehren sind bestätigte Auswahl und Fortschritt sichtbar. Nicht bestätigte Änderungen gehen beim Wechsel verloren. Fehlerhafte Bilder können übersprungen werden.

Veränderte Kopien werden vor ihrer Entfernung angezeigt; ohne Zustimmung bleiben sie erhalten. Fehlende Kopien sind mit `!` markiert und können durch erneutes Bestätigen erstellt werden. Ein gespeichertes Aussortierprotokoll erlaubt bei unterbrochenen Vorgängen die Wiederherstellung mit Strg+Z. Große Dateiaktionen werden derzeit synchron ausgeführt und können die Oberfläche vorübergehend blockieren. Google Fotos kann beim späteren manuellen Upload zusätzlich komprimieren; das lokale Ergebnis garantiert keine unveränderte Darstellung oder Dateigröße nach dem Upload.

## Prüfung und offene Praxiserfahrung

Automatisierte Prüfungen: `py -m unittest discover -s tests`. Der manuelle Windows-Praxistest mit eigenen großen JPEGs steht noch aus. Bitte dabei Ladezeit, Bedienreaktion beim Zoom und Verschieben, EXIF-Ausrichtung, Navigation und Lesbarkeit beurteilen und Beobachtungen hier ergänzen. Das Laden und Dekodieren läuft im Hintergrund; beim Zeichnen großer Vorschauen kann die Oberfläche kurz reagieren müssen. Die Vorschau ist auf 3000 Pixel Kantenlänge begrenzt und dient nicht zur Beurteilung der Exportqualität.
