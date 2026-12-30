# GameExtract AI · v0.1.0-alpha

**Lokale Sprachsuche für Unreal Engine 4 und 5 unter Windows x64**

[English](README.md) · [Praxistest](docs/Ground-Zero.md) · [Abhängigkeiten](docs/Third-party.md) · [Mitwirken](CONTRIBUTING.md) · [Release](RELEASE.md)

GameExtract AI unterstützt die Vorbereitung von Synchronisationen. Qwen untersucht freigegebene Spielordner, ordnet zusammengehörige Audiodaten zu und bewertet englische Sprache anhand lokaler Spracherkennung und weiterer Belege. Unsichere Fälle bleiben separat prüfbar.

Der Ground-Zero-Test erreichte den Abschlussbericht mit 1.548 klassifizierten WAVs. 592 galten als englisch, 578 blieben unklar. Eine unabhängige Messung der Trefferquote steht aus. Das Repository enthält ausschließlich Quelltext, Vorlagen und Dokumentation. Für die eigenen Projektbestandteile gilt [Apache-2.0](LICENSE). Siehe [Hinweise](NOTICE) und [Binärprüfung](docs/Binary-review.md).

## Installation

1. [Python 3.12 x64](https://www.python.org/downloads/windows/) mit Python-Launcher installieren oder als **python** im Suchpfad verfügbar machen. Einen kurzen lokalen Pfad auf einem Dateisystem mit großen Dateien und SQLite-Sperren verwenden. Die [Nutzungsbedingungen](docs/Third-party.md) vor dem Download lesen. Ein normales Benutzerkonto genügt.
2. **Install.cmd** starten. Enter wählt diesen Ordner. Alternativ einen leeren lokalen Ordner angeben. **cuda** benötigt einen kompatiblen NVIDIA-Treiber für CUDA 12.4. **cpu** ist experimentell. Der Vorschlag beruht auf nvidia-smi und prüft keinen freien Grafikspeicher.
3. Das Setup hält bei fehlenden Paketen an. Im Ziel **Downloads/sources.html** öffnen. Nach Prüfung der [Lizenzen](docs/Third-party.md) die benötigten Dateien **manuell** über die verlinkten Anbieter beziehen. Alle Dateien unverändert mit den angezeigten Namen direkt in **Downloads** speichern. Keine Archive entpacken. Erneut **Install.cmd** mit gleichem Ziel und Profil starten. Das Setup prüft die Hashes, richtet Programme lokal ein und baut den isolierten Gast. Die Dateien und ihre Lizenzhinweise privat aufbewahren.
4. Im Zielordner **GameExtract AI starten.bat** öffnen. Das erste Laden kann mehrere Minuten dauern. Das Backend nutzt lokal Port 18491, die Spracherkennung 18492 und die Kontextsteuerung einen dynamischen lokalen Port. Bei Startfehlern freie Ports, Speicher und **Protokolle** prüfen.

```powershell
py -3.12 -I -B install.py --dry-run --profile cpu
py -3.12 -I -B install.py --target ".\Lokaler Test" --profile cuda
py -3.12 -I -B install.py --target ".\Lokaler Test" --profile cuda --offline
& ".\Lokaler Test\GameExtract AI starten.bat" --check
```

**--dry-run** listet den Bedarf. Das Setup arbeitet immer offline. **--offline** bleibt kompatibel. **--check** prüft nur die OpenCode-Version. Nur vertrauenswürdige Installationsordner verwenden. Bereits installierte Programme werden ohne erneute Prüfung aller DLLs verwendet. Bei Prüfsummenfehlern die genannte Datei prüfen. Einstellungen vor erneuter Konfiguration sichern. **--no-vm** überspringt die Gastinstallation. Ohne eingerichtete VM stehen keine Hilfsskripte zur Verfügung. Niemals auf dem Host ausführen. Für lokale Kopien zusätzlich Platz in Größe der heruntergeladenen Dateien einplanen.

### Hardware und Messwerte

| Grundlage | Angaben |
|---|---|
| Ursprünglicher Test | Windows 10 x64, Ryzen 7 5800X, 64 GB RAM, RTX 4090 mit 24 GB, HDD |
| Gemessen | Backend-Arbeitssatz ca. 25,35 GiB einschließlich eingeblendeter Daten. Insgesamt 20,6–20,8 GiB VRAM inklusive Desktop, Zuwachs ca. 17,5 GiB. Zwei kurze Antworten mit 128 Token erreichten 57,2 und 61,1 Token/s. |
| Geschätzt | Für CUDA 64 GB RAM und 24 GB VRAM einplanen, für CPU versuchsweise 64 GB RAM. Rund 50 GB frei für die Installation plus Rohdaten, WAVs, Exporte und Protokolle. SSD empfohlen. |

Qwen4 35B A3B UD-Q4_K_XL umfasst zwei Teile mit zusammen ca. 36,62 GB. Das Kontextfenster bleibt bei 32.768 Token. Verifizierte Mindestwerte fehlen. CPU-Betrieb dürfte deutlich langsamer sein. Bei knapper VRAM-Kapazität CPU wählen. Kleinere GPUs, Windows 11 und andere Spiele sind noch zu testen.

## Bedienung

1. Absoluten Pfad eines autorisierten, unveränderten Spielordners außerhalb der Installation angeben. Keine ganzen Laufwerke, Mods oder fremden Daten einbeziehen.
2. Im Feld **Auftrag** startet Enter nur die Analyse. Kurzauftrag direkt eintippen. Für mehrere Zeilen **/mehr** verwenden und mit **/ende** auf eigener Zeile abschließen. **/datei** akzeptiert einen TXT- oder MD-Pfad. Ein Dateiname allein bezieht sich auf **Arbeitsaufträge**. **/text** erzwingt wörtliche Kurzaufträge.
3. Für den gesamten Ablauf [UE.md](Arbeitsaufträge/UE.md) eingeben. [Ground Zero.md](Arbeitsaufträge/Ground%20Zero.md) enthält den ausführlichen Praxistest mit portablem Ziel. Der [kurze Testauftrag](templates/Ground%20Zero%20-%20Testauftrag.txt) beschreibt ein separates Untertitelszenario. Eigene Prompts privat kopieren. Die Begriffe „Sprachklassifizierung“ und „Audio“ aktivieren die Phasensteuerung. Bei gegliederten Langaufträgen werden später passende Markdown-Abschnitte ausgewählt.
4. Zum Fortsetzen die Auftragsnummer im Startmenü wählen oder **--resume-id AUFTRAGS_ID** übergeben. Installation, Spiel und Auftragsordner am gleichen Ort belassen. Das Fenster wartet nach Programmende. Auf bestätigten Abschluss und Bericht achten.
5. Unter **Projekte/&lt;Spielordner&gt;/** enthält **02** englische Kandidaten, **03** Prüffälle, **04** Berichte und **05** Prüfprotokolle. Belege, Hashes und offene Fälle vor der Nutzung prüfen. Ein anderer Auftrag mit demselben Spielordnernamen kann am Überschreibschutz scheitern. Unabhängige Durchläufe getrennt installieren. Laufzeitordner privat halten.

## Architektur und Grenzen

- **Agent/start.py** richtet Auftrag und llama.cpp ein. **Agent/context_manager.py** zählt formatierte Eingaben von OpenCode und wechselt ab 21.500 Token die Sitzung. Drei Wechsel ohne Fortschritt oder wiederholte Kontextfehler können den Auftrag stoppen.
- **Werkzeuge/gx.py** stellt begrenzte MCP-Funktionen bereit. **gx_manual**, **gx_progress** und das [Handbuch](Werkzeuge/Audio.md) erklären die Schnittstelle. repak liest PAK, retoc liest IoStore. Rekonstruierte SoundWaves gehen an vgmstream oder FFmpeg. Parakeet liefert Textbelege in Stapeln bis zehn. Qwen begründet E, N oder U.
- **gxstore.py**, **ledger.py** und **flow.py** steuern Inventur → Extraktion → Dekodierung → Sprachklassifizierung → Fehlernachbearbeitung → Qualitätskontrolle → Export → Abschlussbericht. **Projekte/&lt;Auftrag&gt;/werkzeugstand/stand.sqlite** speichert Aufgaben, Fortschritt und Fehler. **Ergebnisse/&lt;Auftrag&gt;/** enthält Arbeitsdateien. Beide Bäume samt Auftrag erhalten. Zum Sichern Anwendung schließen und SQLite inklusive Begleitdateien kopieren.
- **Werkzeuge/VM** führt Hilfsskripte mit expliziten Eingabekopien in einem Alpine-Gast ohne Netzwerkkarte oder Hostfreigabe aus. Grenzen sind 2 virtuelle CPUs, 1.536 MiB, 150 Sekunden, 24 Dateien mit zusammen 256 MiB und 4 MiB Ausgabe. Hostwerkzeuge laufen außerhalb der VM. Proxyvorgaben ersetzen keine Firewall.
- Unbekannte Formate, Verschlüsselung, fehlende Mappings, verteilte Bink-Streams und ASR-Fehler begrenzen die Abdeckung. Kein Umgehen von Schutzmaßnahmen. Geplant sind schnellere Stapel, bessere Zuordnung, mehr Formate, Stichproben zur Sprachqualität und Tests auf weiteren Rechnern.
