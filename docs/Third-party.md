# Komponenten und Rechte / Components and rights

**DE** Für eigene Projektbestandteile gilt [Apache-2.0](../LICENSE). Die Lizenz erstreckt sich nicht auf fremde Programme, Modelle oder Spielinhalte. [Prüfstand](Binary-review.md) und [Hinweise](../NOTICE).

**EN** Original project materials use [Apache-2.0](../LICENSE). Third-party software, models and game content retain their own terms. [Review status](Binary-review.md) and [notices](../NOTICE).

[Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) · [MIT](https://opensource.org/license/mit) · [GitHub licensing](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)

## Direkte Komponenten / Direct components

Versionen und Hashes / versions and hashes: [packages](../templates/downloads.txt), [Qwen](../templates/sha256.txt), [Alpine](../Werkzeuge/VM/alpine.json), [installer](../install.py).

| Quelle / Source | Lizenz und Hinweise / License and notes |
|---|---|
| [Python 3.12](https://docs.python.org/3.12/license.html), [SQLite](https://sqlite.org/copyright.html) | PSF and bundled notices, SQLite public domain. System prerequisites. |
| [Windows PowerShell](https://learn.microsoft.com/powershell/scripting/what-is-windows-powershell) | Windows component, Microsoft system terms. |
| [OpenCode v2.7.0](https://github.com/anomalyco/opencode/tree/v2.7.0) | MIT. Separate executable. |
| [llama.cpp b13793](https://github.com/ggml-org/llama.cpp/tree/b13793) | MIT. CPU or CUDA packages. |
| [CUDA runtime 12.4](https://docs.nvidia.com/cuda/archive/12.4.0/eula/index.html) | NVIDIA proprietary terms. Driver separate. Check redistribution lists before packaging. |
| [Unsloth Qwen4 35B A3B GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | Model card declares Apache-2.0. UD-Q4_K_XL conversion. Keep license and applicable notices when distributing. |
| [repak v0.2.3](https://github.com/trumank/repak/tree/v0.2.3), [retoc v0.1.5](https://github.com/trumank/retoc/tree/v0.1.5) | MIT OR Apache-2.0 for repak and MIT for retoc. External processes. See Oodle below. |
| [vgmstream r2168](https://github.com/vgmstream/vgmstream/blob/r2168/COPYING) | Permissive ISC-style notice, retain credits and permission. Additional codec DLLs have separate terms. |
| [imageio-ffmpeg 0.6.0](https://pypi.org/project/imageio-ffmpeg/0.6.0/), [FFmpeg](https://ffmpeg.org/legal.html) | Wrapper BSD-2-Clause. Installer extracts only the Windows FFmpeg 7.1 executable. The pinned FFmpeg executable enables GPL and version 3. See [binary review](Binary-review.md). |
| [audio.cpp v0.9.10 preview](https://github.com/0xShug0/audio.cpp/blob/v0.9.10-preview/LICENSE) | Apache-2.0. Standalone CPU server. |
| [NVIDIA Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), [audio.cpp GGUF conversion](https://huggingface.co/audio-cpp/audio.cpp-gguf) | NVIDIA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Converted to GGUF, quantized Q8_0. Preserve attribution, license link and change information when sharing. Model-specific terms take precedence over the collection label. |
| [QEMU](https://www.qemu.org/docs/master/about/license.html), [Windows build](https://qemu.weilnetz.de/w64/) | GPL-2.0 and component-specific terms. Firmware and DLLs separately licensed. |
| [7-Zip 26.07](https://www.7-zip.org/license.txt) | Mixed LGPL, BSD and unRAR restriction. 7zr bootstrap and installer used locally for extraction. |
| [PowerShell 7.7.1](https://github.com/PowerShell/PowerShell/tree/v7.7.1) | MIT plus .NET and dependency notices. Guest only. |
| [Alpine 3.22](https://pkgs.alpinelinux.org/packages?branch=v3.22&arch=x86_64), [Linux kernel](https://www.kernel.org/doc/html/latest/process/license-rules.html) | Local guest build. Kernel GPL-2.0-only with syscall exception. Package details below. |
| [Git](https://git-scm.com/about/free-and-open-source), [GitHub CLI](https://github.com/cli/cli) | GPL-2.0 and MIT. Optional developer tools. |

**Alpine x86_64** · APKINDEX license labels grouped by installed package. BusyBox GPL-2.0-only, gdbm and readline GPL-3.0-or-later, yash and yash-binsh GPL-2.0-or-later, icu-data-en, icu-data-full and icu-libs ICU, libbz2 bzip2-1.0.6, libcrypto3 and libssl3 Apache-2.0, libexpat, libffi, libunwind and musl MIT, libgcc and libstdc++ GPL/LGPL with applicable runtime exceptions, libncursesw, libpanelw and ncurses-terminfo-base X11, libuuid BSD-3-Clause, mpdecimal BSD-2-Clause, python3 PSF-2.0, sqlite-libs blessing, xz-libs mixed GPL, LGPL, public domain and 0BSD, zlib Zlib.

## Grenzen / Boundaries

**DE** Programme, Gastpakete und Gewichte werden manuell vom jeweiligen Anbieter bezogen. Das Offline-Setup prüft lokale Pakete. Die Apache-Lizenz dieses Projekts gilt nur für die eigenen Inhalte. Bei GPL-Programmen sind die lokale Ausführung und die Weitergabe getrennt zu beurteilen. Für CUDA sind die NVIDIA-Bedingungen vor dem Bezug anzunehmen. Ohne Zustimmung das CPU-Profil nutzen. Nur Komponenten einsetzen, für die die eigene Nutzung zulässig ist. Keine Laufzeitordner, Download-Caches oder erzeugten VM-Abbilder weitergeben. Diese Übersicht prüft direkte Quellen und Paketangaben. Sie ist keine vollständige Einzelprüfung aller transitiven Binärbestandteile. Bei Neuverpackung müssen unter anderem Hinweise, Quellcodepflichten, Firmware und proprietäre Laufzeiten neu geprüft werden. Keine Spielassets oder Ergebnisse verteilen. Nur berechtigte Dateien verarbeiten.

**EN** Users obtain programs, guest packages and weights manually from upstream. Setup checks local packages. Apache-2.0 covers only original project materials. Local execution of separate GPL tools and redistribution have distinct obligations. Review and accept NVIDIA terms before obtaining CUDA or use the CPU profile. Only use components where your intended use is permitted. Keep runtime folders, caches and generated guest images private. This review covers direct sources and declared package licenses. It does not certify every transitive binary. Repackaging requires a separate notice, corresponding-source, firmware and proprietary runtime review. Only process authorized files. Do not redistribute game content or extracted material.

**Oodle** · [Upstream loader](https://github.com/trumank/repak/blob/v0.2.3/oodle_loader/src/lib.rs). Bei fehlendem DLL-Pfad kann der Loader eine proprietäre Bibliothek nachladen. Der Adapter reserviert diesen Pfad als leeres Verzeichnis, falls keine Datei existiert. Oodle-Archive können deshalb scheitern. Keine Oodle-DLL, Schlüssel, FModel-, CUE4Parse- oder Bink-SDK-Dateien enthalten. Der Schutz hängt vom Verhalten der gepinnten Versionen ab.

The adapter reserves the absent DLL path as an empty directory to prevent the pinned loader's missing-path fetch. Oodle archives may fail. No Oodle DLL, key, FModel, CUE4Parse or Bink SDK is distributed. Recheck loader behavior before upgrades. For strict offline operation disconnect the host after provisioning.
