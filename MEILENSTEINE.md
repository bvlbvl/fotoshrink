# Meilensteinplanung

Die verbindlichen Anforderungen stehen in [SPEC.md](SPEC.md). Das Sichtungsfenster orientiert sich an Variante A des UI-Prototyps. Die Meilensteine teilen die Umsetzung in überprüfbare Schritte; sie ersetzen keine Anforderungen der Spec.

## 1. Desktop-Grundgerüst und Praxistest

**Ziel:** Auf Windows mit echten lokalen Fotos prüfen, ob sich Gestaltung, Bedienung und technische Grundlage gut anfühlen.

- Eine schlanke Python-Desktopoberfläche mit eigenem Fenster und deutscher Beschriftung aufbauen; die gewählten Abhängigkeiten und den Start dokumentieren.
- Variante A als Vorlage verwenden: großes Bild links, Fortschritt und Ziele rechts, Profil und Einstellungen in der Kopfzeile.
- Einen Quellordner über einen nativen Windows-Dialog auswählen und lokale JPEGs anzeigen. Zwischen Bildern navigieren und die Bildansicht mit Zoom, Verschieben und Einpassen erproben.
- Eine beispielhafte Mehrfachauswahl von Zielen mit sichtbaren Schaltflächen und Tasten ermöglichen. Fortschritt und Status für den Test darstellen; der Umfang der tatsächlich funktionierenden Aktionen muss in der Oberfläche erkennbar sein.
- Große Bilder und die Reaktion der Oberfläche mit realistischen Dateien manuell unter Windows prüfen. Erkenntnisse und gewünschte Änderungen festhalten.

**Abnahme:** Das Grundgerüst lässt sich anhand der Anleitung starten, zeigt echte lokale Fotos und erlaubt es, Aufbau und zentralen Sichtungsablauf praktisch zu beurteilen. Es ist noch keine vollständige Anwendung; insbesondere dürfen simulierte Dateiaktionen nicht als echte Verarbeitung erscheinen. Die im Grundgerüst umgesetzten Funktionen erhalten geeignete Prüfungen.

## 2. Vollständige Anwendung in Iterationen

**Ziel:** Die Anforderungen aus `SPEC.md` vollständig und zuverlässig umsetzen. Die Reihenfolge kann anhand der Erkenntnisse aus Meilenstein 1 angepasst werden.

1. **Einrichtung und Datenbasis:** Quell-, Ziel- und Auffangordner, konfigurierbare Tasten, benannte Profile, getrennten persistenten Fortschritt und robuste JSON-Ablage umsetzen. Rekursive Suche, Ausschlüsse und die Aktualisierung bei veränderten Dateien berücksichtigen.
2. **Verteilen und Sichten:** JPEG-Verarbeitung einschließlich Ausrichtung und Metadaten, konfliktfreie Dateinamen, Mehrfachzuordnung und nachträgliche Änderungen umsetzen. Fehlende Kopien, Teilfehler und Wiederholung sichtbar machen.
3. **Aussortieren und Rückgängig:** Originale sicher verschieben, profilübergreifende Kopien anhand nachvollziehbarer Identitäten behandeln und extern veränderte Dateien schützen. Sitzungsweites Rückgängig und Wiederherstellung bei Teilerfolg umsetzen.
4. **Absicherung und Abschluss:** Fehlerfälle und langsame Laufwerke behandeln, die geforderten automatisierten Tests ergänzen und die Anwendung unter Windows manuell prüfen. Deutsche Anleitung für Installation, Bedienung, Profile und Datenablage vervollständigen; spätere Paketierung berücksichtigen.

Nach jeder Iteration werden die umgesetzten Abläufe geprüft und offene Punkte festgehalten. Gestaltung und Bedienung können anhand des Feedbacks weiterentwickelt werden, solange die Anforderungen der Spec erhalten bleiben.

**Abnahme:** Alle Anforderungen und Abnahmepunkte aus `SPEC.md` sind umgesetzt und geprüft; verbleibende Einschränkungen oder noch ausstehende manuelle Prüfungen sind ausdrücklich dokumentiert.
