# Mitwirken / Contributing

## Deutsch

Beiträge müssen unter [Apache-2.0](LICENSE) zulässig sein. Änderungen auf einem eigenen Branch mit einem reproduzierbaren synthetischen Beispiel, erwartetem Verhalten und Testergebnis vorschlagen. Keine Spiele, Transkripte, Schlüssel, Modellgewichte, Benutzernamen oder privaten Pfade in Issues, Screenshots oder Patches. Sicherheitsprobleme vertraulich an die Projektverantwortlichen melden.

Änderungen an MCP-Werkzeugen in **Werkzeuge/gx.py** registrieren und in **Werkzeuge/Audio.md** erklären. Transaktionen in **gxstore.write** kurz halten. Für neue Zustände Migration und Wiederaufnahme prüfen. Hilfsskripte ausschließlich im Gast ausführen. Neue Abhängigkeiten mit Version, Herstellerquelle, Prüfsumme und Lizenz dokumentieren. Keine externe KI-Anbindung einführen.

## English

Contributions must be eligible for distribution under [Apache-2.0](LICENSE). Use a topic branch and include a synthetic reproduction, expected behavior and test results. Keep games, transcripts, keys, model weights, usernames and private paths out of issues, screenshots and patches. Report security issues privately to the maintainers.

Register MCP changes in **Werkzeuge/gx.py** and update **Werkzeuge/Audio.md**. Keep **gxstore.write** transactions short. Test migrations and resumption. Run helper scripts in the guest only. Document versions, upstream URLs, checksums and licensing for new dependencies. Keep inference local.

## Tests

From the repository root / im Projektstamm

```powershell
py -3.12 -X utf8 -I -B tests/smoke.py
py -3.12 -I -B install.py --dry-run --profile cuda
git diff --cached --check
```

Der Offline-Test nutzt ein temporäres Verzeichnis. Nach vollständiger Installation erzeugt **tests/unit.py --fixtures** synthetische Eingaben. Danach **tests/testvm.py** für den Gast, **tests/tctx.py** für absichtlichen Kontextabbruch oder **tests/dbctx.py** für Wiederaufnahme nach Import starten. **tests/testflow.py** erfordert zusätzlich eine eigene lizenzierte kurze Sprachprobe unter **Ergebnisse/Abnahme/speech.wav**. Diese Tests erzeugen lokale, ignorierte Dateien.

The offline smoke test uses a temporary folder. After installation, run **tests/unit.py --fixtures** to create synthetic input, then **tests/testvm.py** for guest isolation, **tests/tctx.py** for injected failure or **tests/dbctx.py** for recovery after import. **tests/testflow.py** additionally needs a short authorized voice fixture at **Ergebnisse/Abnahme/speech.wav**. These integration tests write ignored local files. Run Python scripts with the same interpreter and flags as the smoke test. Never force-add ignored files. Review the complete staged diff before committing.
