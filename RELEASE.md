# GameExtract AI v0.1.0-alpha

**Pre-release · Windows x64 · source only**

## Deutsch

Erste technische Vorschau für die lokale Vorbereitung von UE4- und UE5-Sprachprojekten. Enthalten sind ein Windows-Installer mit CPU- und CUDA-Profilen, Qwen-Steuerung über OpenCode, Paketzuordnung, Bink-v1-Rekonstruktion, lokale Parakeet-Stapel, SQLite-Wiederaufnahme, automatische Kontextwechsel, abgeschottete Skripte und ein überprüfbarer Abschlussbericht.

Ground Zero erreichte 1.548 Entscheidungen. 592 Aufnahmen wurden als englisch eingestuft, 378 ausgeschlossen und 578 zur Prüfung zurückgestellt. Offen bleiben 46 Dekodierungsfehler und 298 ungeklärte Zuordnungen. Die Alpha eignet sich für technische Versuche. Geschwindigkeit, Zuordnungen und Klassifikationsgüte benötigen weitere Arbeit.

[Installation](README.de.md) · [Messwerte und Grenzen](docs/Ground-Zero.md) · [Komponenten](docs/Third-party.md)

## English

First technical preview for local UE4 and UE5 voice localization workflows. Includes Windows setup with CPU and CUDA profiles, Qwen orchestration through OpenCode, asset pairing, Bink v1 reconstruction, local Parakeet batches, SQLite recovery, automatic session rotation, isolated scripts and an auditable final report.

Ground Zero reached 1,548 decisions. The agent labeled 592 recordings English, excluded 378 and set aside 578 for review. There were 46 unresolved decode failures and 298 unmatched asset records. This alpha demonstrates feasibility. Throughput, matching and classification accuracy need further work.

[Installation](README.md) · [Evidence and limitations](docs/Ground-Zero.md) · [Components](docs/Third-party.md)

[Technische Abnahme / Technical verification](docs/Verification.md)

## Installation und Grenzen / Installation and limits

Nur Quellcode. Externe Programme und Modelle müssen separat manuell bezogen werden. Das Offline-Setup erzeugt eine lokale Checkliste. Lizenzbedingungen und [offene Fragen zu Fremdpaketen](docs/Binary-review.md) vor dem Einsatz prüfen. Eine vollständige Neuinstallation auf weiterer Hardware steht aus.

Source only. Obtain external tools and models manually. Offline setup generates a local checklist. Review the [external package limitations](docs/Binary-review.md) before use. A full fresh installation on additional hardware remains untested.
