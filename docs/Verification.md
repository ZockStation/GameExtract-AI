# v0.1.0-alpha · Technische Abnahme / Technical verification

Die Tabelle trennt Prüfungen der Veröffentlichungskopie von historischen Ergebnissen. Alle Spielresultate stammen aus dem [früheren Praxistest](Ground-Zero.md). Der Test wurde nicht wiederholt.

The checks below concern the release copy. All game metrics come from the [historical run](Ground-Zero.md). No game was processed during release preparation.

| Test | Ergebnis / Result |
|---|---|
| Python 3.12 x64, JSON, Markdown | Python syntax, JSON parsing and local links checked |
| Installer | Dry run, two profiles, target with spaces and non-ASCII text, missing offline cache, invalid checksum, two runs with synthetic packages and unchanged key passed |
| Source-only setup | Offline CPU checklist generated with 41 local inputs including guest files. Invalid hashes stopped installation before unpacking. Missing guest files stopped the helper without host execution. A fresh installation with all real upstream packages remains untested. |
| Package checks | Qwen shard hashes matched upstream metadata. Cached OpenCode and llama.cpp CUDA archives verified and unpacked. FFmpeg and audio.cpp archive entry names checked remotely. |
| Archive adapters | Official repak and retoc packages verified and run against synthetic PAK and IoStore fixtures. Embedded RIFF hash matched. Missing Oodle paths remained directories. |
| VM | Verified 7-Zip bootstrap and cached QEMU installer extraction. Separate guest rebuild with pinned Alpine packages and existing QEMU runtime passed Python and PowerShell helper tests. Python checked loopback-only networking, regex, slicing, sets, sorting and two-file processing. |
| SQLite | 5 MCP workers, 80 calls with concurrent reader, rollback, temporary lock recovery, persistent lock stop after 5 attempts, blocked gate and integrity check passed |
| Workflow | Four synthetic batches with SQLite reopen, QC, separate exports, report and stall counter passed. Synthetic ASR and labels were supplied. No live model in this test. |
| Input and paths | Multiline UTF-8 prompt preserved line breaks and spaces. Three invalid paths rejected. Synthetic locres versions 0–3 passed. |

**Offen.** Frische Offline-Installation mit allen Modellen, reale CPU-Leistung, weitere Windows-Systeme, Oodle-abhängige Daten, vollständige transitive Lizenzprüfung und unabhängige Klassifikationsgüte. Ein geänderter Alpine-Paketbestand kann neue Hashes und eine erneute VM-Abnahme erfordern.

**Outstanding.** Full offline installation and model load, CPU performance, other Windows systems, Oodle-dependent assets, full transitive license review and independent classification quality. Alpine mirror changes may require new pins and a guest retest.

**Datenschutz / Privacy.** Source allowlist and Git index reviewed for private paths, credentials, the original runtime key and unexpected binary files. Runtime logs, databases, recordings, transcripts, games, models, downloadable packages and VM images are excluded. Review any subsequent change before publishing.
