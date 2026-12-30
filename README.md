# GameExtract AI · v0.1.0-alpha

**Windows x64 · local inference · source-only preview**

[Deutsch](README.de.md) · [Test history](docs/Ground-Zero.md) · [Dependencies](docs/Third-party.md) · [Contributing](CONTRIBUTING.md) · [Release notes](RELEASE.md)

GameExtract AI helps people preparing game localization find spoken English in authorized Unreal Engine 4 and 5 installations. A local agent inspects containers, pairs audio assets, decodes supported streams and separates likely speech from exclusions and review cases. Each decision keeps provenance for review. The agent currently works primarily in German.

**Alpha evidence.** One Ground Zero run reached a final report with 1,548 classified WAVs. Of these, 592 were labeled English and 578 still needed review. No independently measured precision or recall is available. The project includes no game data, voices, transcripts, model weights or third-party programs. Original project materials use [Apache-2.0](LICENSE). See [NOTICE](NOTICE) and the [binary review](docs/Binary-review.md).

## Install

1. Use a short local folder on a drive supporting large files and SQLite locking. Install [Python 3.12 x64](https://www.python.org/downloads/windows/) with its launcher or make Python 3.12 available as `python`. Use a normal user account. Read [dependency terms](docs/Third-party.md) before downloading.
2. Run **Install.cmd**. Press Enter for the current folder or enter an empty local destination. Select **cuda** for a compatible NVIDIA driver supporting CUDA 12.4 or **cpu** for the experimental CPU path. The default checks for nvidia-smi, not free memory.
3. Setup stops when packages are missing. Open **Downloads/sources.html** in the destination. After reviewing the [terms](docs/Third-party.md), **manually** obtain the files from the linked upstream providers. Save each unchanged under the exact filename shown in **Downloads**. Leave archives intact. Repeat **Install.cmd** with the same destination and profile. Setup verifies hashes, installs locally and builds the isolated guest. Retain the packages and license notices privately.
4. Launch **GameExtract AI starten.bat** from the installed directory. Allow several minutes for the first load. The backend and ASR server use loopback ports 18491 and 18492. The controller allocates another local port. An occupied port, a missing runtime or insufficient memory can prevent startup.

### Command line

```powershell
py -3.12 -I -B install.py --dry-run --profile cpu
py -3.12 -I -B install.py --target ".\Local build" --profile cuda
py -3.12 -I -B install.py --target ".\Local build" --profile cuda --offline
& ".\Local build\GameExtract AI starten.bat" --check
```

**--dry-run** lists requirements. Setup always runs offline and accepts **--offline** for compatibility. **--check** only checks OpenCode. Use trusted install folders. Existing installed programs are reused without checking every DLL again. Inspect any file flagged for checksum mismatch. Back up settings before reconfiguration. **--no-vm** skips guest provisioning. Without a configured VM, helper scripts are unavailable. Never run them on the host. Allow additional space equal to your downloaded files for local copies.

### Hardware

| Evidence | Configuration |
|---|---|
| Original test | Windows 10 x64, Ryzen 7 5800X, 64 GB RAM, GeForce RTX 4090 24 GB, HDD |
| Observed | Backend working set about 25.35 GiB including mapped data. Total VRAM 20.6–20.8 GiB including desktop, about 17.5 GiB added. Short 128-token responses measured 57.2 and 61.1 tokens/s. |
| Planning estimates | 64 GB RAM and 24 GB VRAM for the CUDA preset. For CPU try 64 GB RAM and expect slower processing. Budget 50 GB free for installation plus space for raw assets, WAVs, exports and logs. SSD recommended. No validated minimum. |

Qwen4 35B A3B UD-Q4_K_XL is about 36.62 GB across two files. The context stays at 32,768 tokens. CPU-only, smaller GPUs, Windows 11 and other games need independent tests. Use CPU if the CUDA preset exceeds available VRAM. There is no automatic low-memory tuning.

## First job

1. Select the **absolute path of the authorized game folder** outside the installation. Exclude mods and unrelated files. Do not select a whole drive.
2. At **Auftrag**, press Enter for analysis only, enter a short instruction, type **/mehr** followed by lines and **/ende** on its own line, or use **/datei** followed by a TXT/MD path. A bare filename resolves under **Arbeitsaufträge**. Use **/text** for literal text ending in .md or .txt.
3. For a full workflow use [UE.md](Arbeitsaufträge/UE.md). [Ground Zero.md](Arbeitsaufträge/Ground%20Zero.md) preserves the detailed German benchmark instructions with a portable output location. The [short assignment](templates/Ground%20Zero%20-%20Testauftrag.txt) describes a separate subtitle workflow. Copy and adapt prompts privately. Include “speech classification” and “audio” to enable the phase controller. Long structured prompts use selected Markdown sections after a transition.
4. Resume by selecting the job number on launch or passing **--resume-id JOB_ID**. Keep the installation, game and job paths stable. The console pauses on exit. Only a confirmed completion or final report indicates success.
5. Inspect **Projekte/&lt;game folder&gt;/**. Folder **02** contains English candidates, **03** review cases, **04** reports and **05** audit records. Check hashes, evidence and unresolved issues before use. Another job targeting the same game folder name can hit the ownership guard. Keep separate installations for independent runs. Never upload runtime directories.

## Architecture and limits

- **Agent/start.py** sets up local paths, starts llama.cpp and assigns one job. **Agent/context_manager.py** mediates OpenCode requests, counts formatted tokens and rotates at 21,500. Three stalled rotations or repeated context failures can stop work.
- **Werkzeuge/gx.py** exposes restricted MCP operations. The tool prefix is gx. Use **gx_manual**, **gx_progress** and the [tool reference](Werkzeuge/Audio.md). PAK uses repak. IoStore uses retoc. SoundWave reconstruction feeds vgmstream or FFmpeg. Local Parakeet provides ASR evidence in batches up to ten. Qwen assigns E, N or U with reasons.
- **gxstore.py**, **ledger.py** and **flow.py** persist inventory → extraction → decoding → classification → issue review → QC → export → report. **Projekte/&lt;job&gt;/werkzeugstand/stand.sqlite** holds tasks, milestones and issues. **Ergebnisse/&lt;job&gt;/** holds working files. Preserve both trees and the original task. Close the application before copying SQLite together with its sidecars.
- **Werkzeuge/VM** runs helper scripts in QEMU using an Alpine guest without a NIC or shared host mount. Explicit input copies only, 2 virtual CPUs, 1,536 MiB, 150 seconds, 24 files totaling 256 MiB and 4 MiB output. Host tools run outside this guest. Local inference settings and proxy defaults are not a system firewall.
- Unsupported layouts, encrypted containers, missing mappings, split Bink streams and hallucinated speech can leave gaps. No protection bypass. The current focus is faster batching, review of uncertain speech, better asset matching, more codecs and clean-machine tests. See [release gates](RELEASE.md).
