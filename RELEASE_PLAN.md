# Arbeitsauftrag für einen Agenten – Windows-Release von Fotoshrink

## Ziel

Erstelle eine eigenständige Windows-Anwendung aus `fotoshrink.py` und automatisiere die Erstellung und Veröffentlichung zukünftiger Versionen über GitHub Actions. Empfänger sollen Fotoshrink als einzelne EXE von [GitHub Releases](https://github.com/bvlbvl/fotoshrink/releases) herunterladen und ohne zusätzliche Python-Installation starten können.

Lies zuerst `AGENTS.md`, `README.md` und die vorhandene Projektstruktur. Das Release soll zunächst Windows x64 unterstützen. Als Beispielversion dient `v0.1.0`.

## 1. Lokalen Build vorbereiten

- Prüfe Git-Status, Python-Version, Prozessorarchitektur und installierte Abhängigkeiten. Berücksichtige vorhandene Änderungen des Nutzers.
- Verwende die vorhandene virtuelle Umgebung `.venv` oder erstelle sie mit einer unterstützten 64-Bit-Python-Version. Im Projekt wurde Python 3.13 bereits festgestellt.
- Installiere die Laufzeitabhängigkeiten aus `requirements.txt` sowie PyInstaller. Halte die erfolgreich getestete PyInstaller-Version in einer separaten `requirements-build.txt` fest.
- Führe die vorhandenen Tests aus und behebe etwaige Build-relevante Fehler.

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install pyinstaller
.\.venv\Scripts\python -m unittest discover -s tests -v
```

**Abgeschlossen, wenn** die Build-Abhängigkeiten installiert sind und die automatisierten Tests erfolgreich laufen.

## 2. Windows-EXE bauen und testen

Erstelle ein wiederverwendbares PowerShell-Skript `build.ps1`, das lokal und in GitHub Actions verwendet wird. Es soll Tests und Build ausführen, bei Fehlern mit einem Fehlercode abbrechen und die erzeugte EXE an einem vorhersehbaren Pfad ablegen.

Verwende PyInstaller mit folgenden Optionen als Grundlage.

```powershell
.\.venv\Scripts\python -m PyInstaller --onefile --windowed --name Fotoshrink --specpath build --distpath dist --workpath build fotoshrink.py
```

- Prüfe, ob Tkinter, Pillow und die lokalen Python-Module korrekt enthalten sind. Ergänze PyInstaller-Optionen, falls der tatsächliche Build oder Start dies erfordert.
- Starte `dist\Fotoshrink.exe` in einer Umgebung mit separatem `LOCALAPPDATA`, damit der Test keine vorhandenen Fotoshrink-Profile verändert.
- Prüfe den Start des Fensters und die Bedienung mit temporären Test-JPEGs. Teste Vorschau, Verkleinern, Verteilen, Aussortieren, Rückgängig und Einstellungen. Nutze die bestehenden Tests als Grundlage.
- Teste die EXE nach Möglichkeit auf einem Windows-x64-System ohne Python. Dokumentiere auch manuelle Prüfungen, die in der Agentenumgebung nicht möglich sind.
- Halte generierte Build-Dateien in den bereits von Git ignorierten Ordnern `build/` und `dist/`.

**Abgeschlossen, wenn** `dist\Fotoshrink.exe` existiert, die Tests erfolgreich sind und der Start sowie der Umfang der Funktionsprüfung dokumentiert sind.

## 3. GitHub Actions einrichten

Erstelle `.github/workflows/release.yml` mit zwei Auslösern.

- `workflow_dispatch` baut und testet die Anwendung auf manuellen Aufruf und stellt die EXE als Workflow-Artefakt zum Download bereit.
- Ein Push eines Versions-Tags wie `v0.1.0` baut und testet die Anwendung und veröffentlicht sie unter GitHub Releases.

Der Workflow soll folgende Schritte ausführen.

1. Auf einem Windows-x64-Runner den zum Ereignis gehörenden Git-Commit auschecken.
2. Die lokal geprüfte Python-Version einrichten und eine virtuelle Umgebung erzeugen.
3. Laufzeit- und Build-Abhängigkeiten installieren.
4. `build.ps1` ausführen und bei einem Fehler abbrechen.
5. Für einen Release-Tag die EXE als `Fotoshrink-v0.1.0-Windows-x64.exe` benennen, wobei die Versionsnummer aus dem Tag stammt.
6. Die erzeugte EXE als Workflow-Artefakt hochladen.
7. Nur bei einem Tag-Push und erfolgreich abgeschlossenem Build die EXE in einen GitHub Release des entsprechenden Tags hochladen und Release-Notizen generieren.

Verwende die offiziellen GitHub Actions für Checkout, Python-Setup und Artefakte. Prüfe deren unterstützte Versionen bei der Implementierung. Für die Veröffentlichung eignet sich die GitHub CLI mit dem bereitgestellten `GITHUB_TOKEN` als `GH_TOKEN` und `contents: write` für den Release-Job. Verwende für den Build `contents: read`.

Ein möglicher Release-Befehl, nachdem die EXE aus dem Build übernommen wurde, ist folgender.

```powershell
gh release create $env:GITHUB_REF_NAME $exePath --verify-tag --title "Fotoshrink $env:GITHUB_REF_NAME" --generate-notes
```

Berücksichtige bei einer Wiederholung des Workflows bereits bestehende Releases. Prüfe bestehende Release-Dateien, bevor Änderungen vorgenommen werden, und erhalte veröffentlichte Versionen.

**Abgeschlossen, wenn** der Workflow syntaktisch gültig ist, den gemeinsamen Build ausführt, manuelle Builds als Artefakte bereitstellt und Veröffentlichungen auf erfolgreiche Versions-Tag-Builds beschränkt.

## 4. README aktualisieren und Automatisierung prüfen

- Ergänze in `README.md` einen Abschnitt zum Download der Windows-EXE mit Link zu den GitHub Releases und zur Ausführung per Doppelklick.
- Dokumentiere für Entwickler den lokalen Build über `build.ps1`, den manuellen Workflow-Aufruf und die Veröffentlichung durch Versions-Tags.
- Prüfe den Git-Diff und stelle sicher, dass ausschließlich relevante Quell-, Build-, Workflow- und Dokumentationsdateien zur Übernahme vorgesehen sind. Persönliche Einstellungen, Fotos und die EXE gehören in lokale beziehungsweise Release-Artefakte.
- Bringe die Dateien im Rahmen der erteilten GitHub-Berechtigungen auf den Standardbranch. Starte dort den Workflow manuell, warte auf dessen Ergebnis und prüfe das erzeugte Windows-Artefakt. Behebe auftretende Fehler und wiederhole den Build.

**Abgeschlossen, wenn** der manuelle GitHub-Actions-Build erfolgreich war und die daraus erzeugte EXE heruntergeladen werden kann. Falls kein GitHub-Schreibzugriff besteht, liefere die lokal geprüften Dateien und benenne die noch ausstehende Online-Prüfung.

## 5. Ersten Release veröffentlichen

Sofern der Ausführungsauftrag die erste Veröffentlichung umfasst, prüfe die gewünschte Versionsnummer und bereits vorhandene Tags und Releases. Verwende den geprüften Commit auf `main` und stelle sicher, dass die Release-Automatisierung darin enthalten ist.

Beispiel für die erste Veröffentlichung mit `v0.1.0`.

```powershell
git tag v0.1.0
git push origin v0.1.0
```

Verfolge den gestarteten Workflow bis zu seinem Abschluss. Prüfe unter [GitHub Releases](https://github.com/bvlbvl/fotoshrink/releases), ob der Release mit der richtigen Version und der passenden EXE vorhanden ist. Lade die EXE herunter und prüfe sie nach Möglichkeit erneut.

**Abgeschlossen, wenn** der Release mit funktionierendem Download verfügbar ist. Wenn der Auftrag zunächst die Einrichtung der Automatisierung umfasst, endet die Umsetzung nach dem erfolgreichen manuellen Workflow-Build in Schritt 4.

## Ergebnisbericht

Liefere dem Nutzer zum Abschluss die folgenden Informationen.

- Pfad zur lokal erzeugten EXE und ihre Dateigröße.
- Geänderte Dateien, inklusive Build-Skript und Workflow.
- Ergebnisse der Tests, des EXE-Starts und der manuellen Funktionsprüfung.
- Status des GitHub-Actions-Builds und gegebenenfalls den direkten Link zum veröffentlichten Release.
- Ausstehende Prüfungen oder konkrete Zugriffsprobleme.
- Die Befehle, mit denen der Nutzer künftig eine neue Version veröffentlicht.

## Referenzen

- [PyInstaller – Verwendung und Optionen](https://pyinstaller.org/en/stable/usage.html)
- [GitHub Actions – Workflow-Syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [GitHub Actions – Workflow-Artefakte](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts)
- [GitHub CLI – Release erstellen](https://cli.github.com/manual/gh_release_create)
