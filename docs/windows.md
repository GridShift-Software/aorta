# Aorta for Windows x64

Run `Aorta-<version>-windows-x64-setup.exe` on Windows x64 with .NET Framework 4.8. Choose **Continue**, optionally select **Create a desktop shortcut**, then select **Install Aorta**. The offline installer writes to `%LOCALAPPDATA%\Programs\Aorta` and creates a Start menu shortcut for your account.

<img src="windows/setup.png" alt="Aorta Setup with a dithered sunset over a lake" width="410">

Open Aorta from Start, or pass files or a folder to the installed editor from PowerShell.

```powershell
$aorta = "$env:LOCALAPPDATA\Programs\Aorta\bin\aorta.exe"
& $aorta .\main.blood .\README.md
& $aorta .\src
```

![Windows editor with three tabs and Blood LSP connected](windows/editor.png)

The top toolbar doubles as the Windows title bar. Drag empty space to move the window, or double-click it to maximize or restore. The filename and unsaved marker still appear in the task switcher. Aorta uses the Windows display scale at startup. After changing your primary display's scale, relaunch the editor.

At 100% scale the interface uses 13 px Segoe UI and the editor uses 14 px Consolas. At 150% the same sizes become 19.5 and 21 physical pixels. The Explorer, tab strip, window controls and welcome artwork scale with the text.

The editor includes GTK 3, GtkSourceView 4, syntax definitions, themes and artwork. For Blood diagnostics, language-server features and compiler commands, install the Blood compiler on PATH and restart Aorta. Open only trusted Blood projects. The optional Platelet server reads `node.exe` and `server.js` from `%LOCALAPPDATA%\Aorta\blood-tools` or the absolute directory named by `AORTA_BLOOD_TOOLS`.

## Updates and removal

Save your work and close Aorta before running setup again. The same installer offers **Repair Aorta** and **Uninstall Aorta**. You can also remove Aorta from **Settings → Apps → Installed apps**. Documents and the preferences file at `%APPDATA%\Aorta\appearance` stay in place.

A newer setup upgrades the installed copy and keeps your shortcut choices. Setup refuses to overwrite an unrelated installation folder, downgrade a newer version or replace a different build with the same version. Keep the original setup EXE for repairs.

## Build from source

Use a 64-bit Windows machine with Python 3.12 or newer, Visual Studio 2022 Build Tools with the C++ desktop workload, x64 Windows SDK, MSBuild and Roslyn, and the .NET Framework 4.8 targeting pack. The build uses Windows `curl.exe` and a `tar.exe` that reads Zstandard archives.

From the repository root, run the following in PowerShell.

```powershell
python -B packaging/windows/build.py --test
python -B packaging/windows/runtime.py --sources dist/Aorta-runtime-sources.zip
```

The first command downloads and checks the SHA-256 digests of Blood 0.0.25, LLVM-MinGW 20261215, WiX 3.14.1 and the MSYS2 packages listed in [runtime.lock](../packaging/windows/runtime.lock). The tools stay in `.build` and the build sets PATH only for its own processes. The test option runs the Blood checker, linter and native suite before compiling the release. Omit it to package only.

To use your own tools, put Blood, Clang, LLD, `llvm-rc` and `llvm-readobj` on PATH in an x64 Visual Studio developer shell. Set `BLOOD_CC` to the Clang executable and pass `--wix C:\tools\wix314` to the build command.

The second command collects the matching dependency source archives. When preparing a release, use a new version in `package.blood`, keep the Windows setup EXE, its SHA-256 file and the source ZIP together under `dist`, and retain the separate Linux release assets. The local build produces an unsigned installer. If you sign it, regenerate its checksum afterwards.

## Verify setup

The build checks the GUI subsystem, icon and embedded package. The following commands render the actual WPF pages with animation paused, then check the MSI's target directory, shortcut features and collision handling without installing.

```powershell
python -B packaging/windows/build.py --screenshots dist/screenshots
powershell.exe -NoProfile -File packaging/windows/test-msi.ps1 -Msi .build/Aorta.msi
```

For an end-to-end test, use a clean interactive Windows account. The script installs the editor, checks both shortcuts, launches it, removes a known test asset, verifies repair restores the original bytes, then uninstalls and checks for leftovers. It refuses to start when an existing Aorta installation or shortcut is present.

```powershell
$setup = (Get-ChildItem dist\Aorta-*-windows-x64-setup.exe | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
powershell.exe -NoProfile -File packaging/windows/test-setup.ps1 -Setup $setup
```

## Check animation timing

With the installed editor closed, run the following on an interactive Windows desktop. Leave the test window visible. The script uses a temporary preferences folder and samples changing pixels beside the heart. It reports visible updates and the intervals between them. The heart itself pauses between beats.

```powershell
$editor = "$env:LOCALAPPDATA\Programs\Aorta\bin\aorta.exe"
python -B packaging/windows/test-motion.py $editor --maximize
python -B packaging/windows/test-motion.py $editor --simulate-150
```

The second command simulates a 2560×1600 window with 144 DPI in GTK on a 100% desktop. It leaves the system display settings intact. Use `--theme bone` or `--insane` to check the other effects.
