# Ground Zero · 29–30 December 2026

[Deutsch](../README.de.md) · [English](../README.md)

## Ergebnis / Outcome

| Messung / Measure | Anzahl / Count | Bedeutung / Meaning |
|---|---:|---|
| Manifest | 1,594 | SoundWave + BulkData candidates |
| WAV, ASR, Entscheidung, technische Prüfung / decision, QC | 1,548 | 97.1% of candidate pairs |
| E | 592 | Englisch eingestuft / labeled English |
| N | 378 | Ausgeschlossen / excluded |
| U | 578 | Unklar / uncertain |
| Export | 1,170 | 592 E + 578 U in separate folders |
| Dekodierung offen / unresolved decode | 46 | 1,594 − 1,548 |
| Zuordnung offen / unresolved mapping | 298 | Separate asset records, outside the pair denominator |

### Deutsch

**Befund.** Der Auftrag erreichte selbstständig den Bericht und die interne Endmarke 8. Das belegt einen technischen Durchlauf bis zum Ende. Die Sprachqualität bleibt offen. 37,3 % der klassifizierten Dateien landeten in der Prüfgruppe. Die 298 Zuordnungsfälle sind keine bestätigten zusätzlichen Dialoge. Eine vollständige englische Sprachsammlung lässt sich aus den Zählern nicht ableiten.

1. **Vorbereitung.** Nach Tests mit synthetischen Archiven, locres und Sprachproben wurde der erste Spielauftrag unterbrochen. Die deutsche Mod wurde separat gesichert und deaktiviert. Der weitere Versuch begann in einem frischen Arbeitsbereich mit den englischen Originalen.
2. **Audiodekodierung.** Isolierte BulkData mit SEEK ließen sich nicht als Audiodatei öffnen. BINKA/BINKAS waren Hinweise. Die neue Paarbildung verband Paket-ID und Assetpfad. Ein ABEU-Header im Export und Nutzdaten hinter einer konstanten SEEK-Tabelle ermöglichten die Bink-v1-Rekonstruktion. Eine technische Probe ergab 58.263 Frames bei 44,1 kHz mono. Andere Layouts blieben teilweise offen.
3. **Werkzeuge.** Die Beschränkung auf einzelne Skriptzeilen wich einer Offline-VM für Python und PowerShell. Werkzeugaufrufe und gespeicherte Ergebnisse dienten zur Prüfung, wenn die Oberfläche „Unknown“ zeigte. Der Agent konnte Index und Daten in Stapeln weiterverwenden.
4. **Kontext.** Die Verdichtung erreichte ihr Ausgabelimit. Beim Wiederanlauf zählten die 652 vorhandenen WAVs, Manifest und Datenbank. Ein isolierter Zwischenzähler von 691 war unzuverlässig. Die Steuerung zählt Token vor der Anfrage, sichert die Aufgabe außerhalb des Modells und wechselt frühzeitig. Ein erzwungener Kontextfehler prüfte die Wiederaufnahme.
5. **SQLite.** Ein früher Rücksprung nach einem Schreibversuch konnte eine Transaktion offen lassen. Kurze explizite Transaktionen, Rollback, WAL, begrenzte Wiederholungen und ein Stoppsignal für anhaltende Sperren beseitigten diese Fehlerquelle. Fünf MCP-Prozesse arbeiteten parallel zu einem Leser.
6. **Analyseschleife.** Nach 1.548 WAVs konnten erfolgreiche Hilfsanalysen weiteren Fortschritt vortäuschen. Die neue Steuerung speichert Meilensteine, Analysen, Entscheidungen und offene Fehler getrennt. Parakeet liefert Textbelege. Qwen bewertet den Inhalt. Dateinamen allein reichen nicht für Ausschlüsse.
7. **Abschluss.** Die Sitzungstabelle enthält 42 vorbeugende Wechsel, vier weitere Wechsel der kombinierten Kategorie Phase/Stillstand/Test und eine Antwort. Die später eingeführte Rotationstabelle enthält 16 Wechsel mit Fortschritt. Beide Tabellen überlappen sich. Die Sitzungszeitstempel reichen von 19:10 bis 02:04 Uhr Ortszeit, einschließlich Entwicklungsunterbrechungen. Daraus ergibt sich keine reine Laufzeit. Aufwand und Geschwindigkeit bleiben Entwicklungsziele.

**Prüfgrundlage.** Lokaler Abschlussbericht, SQLite-Tabellen gx_manifest, gx_sessions, rotations, tasks, issues und flow, gezählte WAVs in den beiden Exportordnern, technische Abnahme und frühere Fehlerprotokolle. Die Historie beschreibt mehrere Entwicklungsstände. Rohprotokolle und Einzelbelege bleiben privat.

### English

**Finding.** The agent reached its report and terminal state 8 independently. This demonstrates end-to-end technical feasibility. It leaves 37.3% of classified files for review. The 298 unmatched records do not represent a known number of additional lines. There is no ground truth establishing recall or precision.

1. **Preparation.** Synthetic archives, locres and speech samples preceded the first game run. That run was paused. A German mod was backed up and disabled separately before a fresh job used the original English sources.
2. **Audio.** Standalone SEEK-prefixed bulk data failed to open. BINKA/BINKAS were clues. Pairing by package ID and asset path allowed the decoder to join an ABEU export header to payload following a constant SEEK table. A Bink v1 probe yielded 58,263 mono frames at 44.1 kHz. Other layouts still failed.
3. **Tools.** An offline Python and PowerShell guest replaced line-level restrictions. Tool records and persisted output allowed checks when the UI showed “Unknown”. Indexes and batches could be reused.
4. **Context.** A compaction summary hit its output limit. Recovery reconciled 652 WAVs with the manifest and database despite an unreliable 691 counter. The controller now counts tokens before requests, keeps state outside the model and rotates early. An injected context failure exercised recovery.
5. **SQLite.** An early return after a write could leave a transaction open. Short explicit transactions, rollback, WAL, bounded retries and a persistent-lock stop addressed this failure. Five MCP workers were tested alongside a reader.
6. **Repetition.** After decoding 1,548 WAVs, successful helper analyses could appear to be progress. The phase controller now records milestones, analyses, decisions and outstanding issues separately. Parakeet supplies evidence. Qwen assesses content without excluding by filename alone.
7. **Completion.** Session records show 42 preventive switches, four switches in a combined phase/stall/test category and one answer. A later rotation table records 16 switches with progress. These counts overlap. Recorded sessions span 19:10 to 02:04 local time including development breaks. This is not a continuous runtime benchmark. Throughput needs work.

**Evidence.** Local completion JSON, SQLite tables gx_manifest, gx_sessions, rotations, tasks, issues and flow, counts of WAV files in both export folders, technical acceptance notes and historical error records. This history spans multiple builds. Raw evidence and individual recordings remain private.
