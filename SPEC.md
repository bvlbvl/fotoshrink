# Fotoshrink – Spezifikation

## Ziel und Umfang

Eine schlanke, moderne, deutschsprachige Windows-Desktopanwendung in Python unterstützt beim schnellen Sichten, Verteilen und Verkleinern lokaler Fotos. Die erste Version läuft auf dem Rechner des Nutzers als Python-Anwendung; eine spätere eigenständig ausführbare Windows-Version ist vorzusehen, aber nicht Voraussetzung. Der Google-Fotos-Upload erfolgt manuell außerhalb der Anwendung. Keine Anmeldung oder Google-Integration.

## Einrichtung und Profile

- Einen lokalen Quellordner über einen nativen Windows-Ordnerdialog auswählen; auch das Anlegen von Ordnern ermöglichen. Die App verwendet Pfade, auf die Windows bzw. der laufende Benutzer zugreifen kann.
- Optional Unterordner rekursiv durchsuchen. Standardeinstellung: nur der gewählte Quellordner. Ziel- und Auffangordner innerhalb der Quelle samt ihren Unterordnern von der Quellsuche ausschließen.
- Beliebig viele Ziele hinzufügen oder entfernen. Jedes Ziel hat einen Anzeigenamen, einen lokalen Ordner und eine frei wählbare einzelne Buchstabentaste. Ordner per nativem Dialog auswählen oder erstellen.
- Einen Auffangordner und eine frei wählbare Aussortieren-Taste konfigurieren; Standardtaste ist D. Ziel- und Aussortieren-Tasten dürfen sich nicht überschneiden, doppelte Belegungen sind zu verhindern. Steuerungstasten wie Enter und Strg+Z ebenfalls freihalten.
- Einstellungen als benannte Profile in JSON speichern und laden. Das zuletzt verwendete Profil beim Start laden. Ein Profil enthält Quelle, Unterordneroption, Ziele und Tasten, Auffangordner und Taste sowie Bildverarbeitungseinstellungen. Ungültige oder nicht verfügbare Pfade verständlich anzeigen und vor einer betroffenen Aktion prüfen.
- Bearbeitungsfortschritt und Zuordnungen ebenfalls in JSON persistent speichern; Profile verwalten ihren Fortschritt getrennt. Das Protokoll muss zusätzlich profilübergreifend ermitteln können, welche konkreten Ausgaben zu einem Original gehören. Einstellungen und Fortschritt nicht mit tatsächlicher Existenz der Dateien gleichsetzen.

## Bilder und Verarbeitung

- Dateien mit Endung .jpg und .jpeg unabhängig von Groß-/Kleinschreibung berücksichtigen. Natürlich nach Dateinamen sortieren, sodass Foto2 vor Foto10 steht; bei gleichen Namen eine deterministische Reihenfolge verwenden.
- Die einstellbare maximale Länge der längsten Seite beträgt standardmäßig 2560 Pixel. Seitenverhältnis erhalten: Bei Querformat begrenzt sie die Breite, bei Hochformat die Höhe. Kleinere Bilder nicht hochskalieren. Dies entspricht nicht bei jedem Seitenverhältnis derselben Gesamtpixelzahl.
- JPEG-Qualität einstellbar von 1 bis 100; Standard 80. Ausgaben als JPEG speichern. Aufnahmedatum, Kameradaten, GPS-Daten und weitere möglichst erhaltbare Metadaten übernehmen; EXIF-Ausrichtung korrekt berücksichtigen, sodass Vorschau und Ausgabe richtig dargestellt werden und die Ausrichtung nicht doppelt angewendet wird.
- Ausgabename: `<ursprünglicher Dateistamm>_<Name des unmittelbar übergeordneten Quellordners>.<JPEG-Endung>`. Beispiel: `Fotos/Urlaub/Tag1/bild.jpg` wird `bild_Tag1.jpg`. Bei Konflikt fortlaufende Nummer vor der Endung ergänzen, etwa `bild_Tag1_1.jpg`. Vorhandene Dateien niemals überschreiben.
- Jedes Ziel erhält eine eigene verkleinerte Kopie. Originale bleiben beim Verteilen unverändert im Quellordner.

## Sichtung und Tastaturworkflow

- Die Gestaltung des Sichtungsfensters orientiert sich an Variante A („Fokus & Seitenleiste“) des UI-Prototyps `prototype.html?variant=A`: dunkle, ruhige Oberfläche mit einem großen Bildbereich links und einer Seitenleiste rechts.
- In der Kopfzeile stehen Profil und Zugang zu den Einstellungen. Am Bildbereich sind Dateiname, Bildinformationen, Position und Navigation sichtbar. Die rechte Seitenleiste zeigt Fortschritt, auswählbare Ziele mit ihren Tasten sowie die Aktionen zum Bestätigen und Aussortieren. Statuslegende und Bedienhinweise bleiben sichtbar.
- Der Browser-Prototyp dient nur als Gestaltungsvorlage; die Anwendung selbst läuft in einem eigenen Windows-Desktopfenster. Beispielinhalte und der Variantenumschalter gehören nicht zur fertigen Oberfläche.
- Großes Bild, Fortschritt, Dateiname, sichtbare Zielnamen und ihre Tasten sowie eine Legende für Statussymbole anzeigen. Übersichtliche deutsche Oberfläche; sowohl Tastatur als auch sichtbare Bedienelemente verwenden können.
- Mausrad zoomt; vergrößertes Bild mit gedrückter Maustaste verschieben. Eine Taste setzt die Ansicht auf Einpassen zurück.
- Ziel-Buchstabentasten schalten die jeweilige Auswahl um. Mehrere Ziele können vor Bestätigung gewählt werden. Enter führt die Änderungen aus und zeigt bei Erfolg sofort das nächste Bild; Enter ohne Ziele bzw. Änderungen löst keine Dateiaktion aus.
- Beim Zurückkehren zu einem bereits verteilten Bild dessen Bearbeitungsstatus und bisherige Ziele bzw. Tasten sichtbar anzeigen. Bisherige Ziele sind markiert: Abwählen entfernt die zugehörige Kopie erst bei Enter, Anwählen eines weiteren Ziels erstellt bei Enter eine zusätzliche Kopie. Bis Enter sind Änderungen vorgemerkt. Unveränderte bestehende Zuordnungen erzeugen keine Duplikate.
- Vorwärts überspringen und zum vorherigen Bild zurückkehren, beispielsweise mit Pfeiltasten. Übersprungene Bilder sind weiterhin unbearbeitet und werden beim späteren Fortsetzen wieder angeboten. Bereits bearbeitete Bilder bleiben zugänglich.
- Den Fortschritt je Profil und Quellordner über Neustarts speichern. Beim Fortsetzen unbearbeitete und übersprungene Bilder wieder anbieten. Neue oder entfernte Quelldateien und fehlende Ausgaben angemessen berücksichtigen.
- Eine fehlende Zielkopie sichtbar als fehlend kennzeichnen und eine erneute Erstellung ermöglichen. Statussymbole durch eine Legende erklären.

## Aussortieren

- Die konfigurierte Aussortieren-Taste oder der entsprechende sichtbare Knopf führt die Aktion sofort ohne allgemeine Bestätigung aus. Danach direkt zum nächsten Bild wechseln und einen kurzen Toast-ähnlichen Hinweis anzeigen.
- Das Original unverändert verschieben, nicht transformieren und nicht endgültig löschen. Ziel ist `<Auffangordner>/<Name des unmittelbar übergeordneten Originalordners>/<Originaldateiname>`. Den Unterordner bei Bedarf anlegen. Gleichnamige Originalordner verschiedener Pfade dürfen denselben Auffang-Unterordner nutzen.
- Bei Dateikonflikten im Auffangordner niemals überschreiben; einen laufenden Suffix ergänzen, z. B. `bild_1.jpg`. Den tatsächlichen Namen im Hinweis anzeigen.
- Beim nachträglichen Aussortieren auch die bekannten geschrumpften Kopien dieses Originals aus allen Profilen entfernen. Die Oberfläche soll erkennbar machen, wenn Zuordnungen anderer Profile bestehen. Das Original und alle Ausgaben über stabile, nachvollziehbare Identitäten und konkrete Pfade zuordnen; nicht allein anhand gleicher Dateinamen löschen.
- Falls eine zu entfernende Zielkopie seit ihrer Erstellung extern verändert wurde, vor ihrer Entfernung nachfragen und bis zur Entscheidung beim aktuellen Bild bleiben. Dies gilt ebenso beim Abwählen eines Ziels. Nicht blind überschreiben oder löschen.

## Rückgängig

- Strg+Z macht die letzte Aktion während der laufenden Sitzung rückgängig; keine sitzungsübergreifende Undo-Historie erforderlich. Bei Dateikonflikten oder externen Änderungen nicht ungeprüft überschreiben oder löschen, sondern erklären und nachfragen.
- Eine Verteilungsänderung rückgängig machen, indem neu erstellte Kopien entfernt und zuvor entfernte Zuordnungen wiederhergestellt werden. Beim Aussortieren das Original an seinen ursprünglichen vollständigen Pfad zurückverschieben und entfernte Zielkopien neu erstellen, statt die alten Kopien zusätzlich aufzubewahren. Hierfür pro Zuordnung die ursprünglich verwendete Bildgröße und JPEG-Qualität protokollieren; die neu erstellten Dateien müssen nicht bytegleich sein.
- Wenn das Original wiederhergestellt wurde, aber eine Kopie nicht erneut erstellt werden kann, Teilerfolg anzeigen, tatsächlichen Zustand protokollieren und erneuten Versuch ermöglichen. Original erhalten.

## Fehlerbehandlung und Datenintegrität

- Bei Fehlern bei mehreren Zielen auf dem aktuellen Bild bleiben und erfolgreiche sowie fehlgeschlagene Aktionen klar anzeigen. Teilweise Erfolge im JSON festhalten und Wiederholung ermöglichen, ohne bereits erfolgreich erzeugte Kopien zu duplizieren.
- Bei Abbruch oder Fehler beim Entfernen/Erstellen einzelner Kopien den tatsächlich erreichten Zustand anzeigen und protokollieren. Fehler beim Verschieben dürfen nicht zum Verlust des Originals führen; insbesondere bei laufwerksübergreifenden Verschiebungen erst nach erfolgreicher Kopie und Prüfung die Quelle entfernen.
- Externe Änderungen und fehlende Dateien berücksichtigen. Zum Schutz vor versehentlicher Entfernung einer veränderten Kopie eine geeignete überprüfbare Dateisignatur speichern und prüfen. JSON robust schreiben, etwa über temporäre Datei und atomaren Austausch, und Fehler verständlich melden.
- Große Bilder und langsame Laufwerke sollen die Oberfläche möglichst nicht blockieren. Fehlerhafte oder nicht unterstützte JPEGs verständlich melden; das nächste Bild muss erreichbar bleiben.

## Technische Umsetzung und Abnahme

- Python-basierte Desktopanwendung mit moderner Oberfläche, nativem Windows-Ordnerdialog und Bildverarbeitungsbibliothek. Die konkrete Bibliothekswahl liegt beim implementierenden Agenten; Abhängigkeiten möglichst schlank halten und eine spätere Windows-Paketierung berücksichtigen.
- Projekt mit Abhängigkeitsdefinition und deutscher Anleitung für Installation, Start, Tastaturbedienung, Profile und Datenablage liefern. Keine Cloud-Dienste voraussetzen.
- Kernabläufe mit geeigneten automatisierten Tests und manueller Prüfung auf Windows absichern: Verkleinerung einschließlich Hochformat/EXIF, Konfliktnamen, Mehrfachzuordnung und Abwahl, profilübergreifendes Aussortieren, Schutz extern veränderter Dateien, Undo und Teilfehler sowie JSON-Persistenz.
- Google Fotos kann im Modus „Speicherplatz sparen“ selbst zusätzlich komprimieren; das lokale JPEG ist keine Garantie für unveränderte Darstellung oder Dateigröße nach dem Upload. Die gewählten Standardwerte dienen dem lokalen WQHD-orientierten Workflow, nicht einer Garantie für verlustfreie Qualität.
