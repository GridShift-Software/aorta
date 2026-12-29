# Aorta

![Aorta logo](assets/aorta-128.png)

[Release history](CHANGELOG.md) · [Contributing and Git Flow](CONTRIBUTING.md)

Aorta is a **multi-language desktop code editor written in Blood** for Linux and Windows x64. The editor and its library bindings use Blood, GTK 3 and GtkSourceView 4. The Windows setup wizard uses WPF and Windows Installer.

## Windows

[Download Aorta 0.2.1 for Windows x64](https://github.com/GridShift-Software/aorta/releases/download/v0.2.1/Aorta-0.2.1-windows-x64-setup.exe) · [Release notes and checksum](https://github.com/GridShift-Software/aorta/releases/tag/v0.2.1)

Run the installer and choose **Install Aorta**. The installer is unsigned, so Windows may show a publisher warning. Setup works offline and installs the editor for your account. Open it from Start or enable the optional desktop shortcut. GTK and the language definitions are included. Install Blood separately for compiler commands and Blood LSP.

Run the same setup file again to repair or uninstall Aorta. Uninstalling keeps your documents and preferences. See the [Windows build and verification guide](docs/windows.md) for screenshots, prerequisites and packaging commands.

## Launch

```sh
./aorta                 # welcome screen, or start typing
./aorta main.blood      # existing file or new path
./aorta app.py main.rs  # open multiple tabs
./aorta ./src           # browse a folder
```

Open files from **Explorer** or **File → Open File**. Click a folder to expand or collapse its contents in place. Ctrl+Up moves the Explorer root up one directory; Ctrl+R refreshes the tree. Each tab retains its own edits, selection, scroll position and undo history. Reopening a file selects the existing tab. A **+** indicates a new file; a **●** replaces the close icon when there are unsaved edits. Click the dot or × to close. Aorta checks for changes on disk before saving and prompts before closing unsaved tabs.

Click **Search in file** at the top center or press Ctrl+F. Matches are selected as you type. Enter or F3 advances to the next match, wrapping at the end. Esc returns focus to the editor.

Open **View → Command Palette** with Ctrl+Shift+P or F1. Type part of a command, move with ↑/↓, then press Enter. Esc cancels.

### Appearance

Choose **Theme** in the upper-right corner. **Pulse** pairs black with bright red, **Vein** uses a deep burgundy background, and **Bone** puts dark text on warm paper. The selection applies to every open tab.

**Insane Mode** is a separate switch in the same menu. Turn it on for blood rain and faster pulses. Close the last tab to see the full animation on the welcome screen. Start typing there or press Ctrl+N to write in a blank document.

Aorta saves both choices in `%APPDATA%\Aorta\appearance` on Windows and `$XDG_CONFIG_HOME/aorta/appearance` (normally `~/.config/aorta/appearance`) on Linux. Set `insane=false` in that file to disable the effects before launch.

### Language support

Aorta detects syntax from filenames using the installed GtkSourceView 4 language definitions, including Python, Rust, Go, JavaScript, TypeScript, HTML, JSON and Markdown. Unknown files and untitled buffers start in plain text mode. Saving under a recognized extension selects the corresponding language. All modes have word completion and in-file search. Line comments use the grammar’s comment prefix when available.

Blood files additionally support live language-server features, formatting, checking and linting. These commands are disabled for other file types. Language servers for other languages are not included.

| Shortcut | Action |
| --- | --- |
| Ctrl+Shift+P / F1 | Command palette |
| Ctrl+N / Ctrl+W | New file / Close tab |
| Ctrl+Tab / Ctrl+Shift+Tab | Next / Previous tab (also Ctrl+Page Down / Page Up) |
| Ctrl+O / Ctrl+S | Open / Save |
| Ctrl+B / Ctrl+Up / Ctrl+R | Open folder / Parent directory / Refresh |
| Ctrl+Space | Accept the first visible completion, or click another suggestion |
| Ctrl+Z / Ctrl+Shift+Z | Undo / Redo |
| Ctrl+F / F3 | Find in file / Find next |
| Ctrl+/ | Toggle line comments for the current line or selection |
| Ctrl+Shift+I | Format Blood indentation and trailing whitespace; undoable, never auto-saves |
| Ctrl+K / Ctrl+L | Run `blood check` / `blood lint` for the saved file |
| F8 | Cycle diagnostic output, jumping to matching file locations |
| Ctrl+D / Ctrl+click | Go to definition, including another project file |
| Ctrl+Shift+D | Go to type definition (Platelet) |
| Shift+F12 / Ctrl+F12 | Find references / implementations (Platelet) |
| Ctrl+Shift+Space | Show signature help (Platelet) |
| F2 / Ctrl+. | Rename symbol / apply the quick fix at the cursor (Platelet) |
| Ctrl+E | Fold the innermost enclosing range / expand the current fold |
| Ctrl+Q | Quit |

## Blood language server

Put `blood` on PATH and open a **trusted** project. Aorta uses **Platelet** when installed, otherwise **Blood LSP** (the compiler's `blood lsp`) in a project with `workspace.blood` or `package.blood`. Click the server name to restart. **Local** means no server is configured for the file; **LSP offline** means the server failed. Editing and local tools remain available.

### Optional: Blood Platelet

The external stdio server from Blood Platelet works without VS Code. On Windows put `server.js` and `node.exe` together in `%LOCALAPPDATA%\Aorta\blood-tools`. On Linux, install from a trusted Platelet 0.2.0 VSIX with Node.js 22 and unzip:

```sh
dest="$HOME/.local/share/aorta/blood-tools"
mkdir -p "$dest"
unzip -jo blood-platelet-0.2.0.vsix extension/dist/server.js extension/dist/THIRD-PARTY-NOTICES.txt extension/BLOOD-LICENSE.txt extension/LICENSE.txt -d "$dest"
ln -sfn "$(command -v node)" "$dest/node"
```

Set `AORTA_BLOOD_TOOLS` to another absolute directory containing both files, or to an empty string to disable it. Aorta never looks in the opened project for these executables.

- Hover a standard-library method or struct field for documentation and a focused declaration preview. Ctrl+click an export alias to follow its function.
- Click the counts above functions to follow references or implementations. One result jumps directly; multiple results appear in the lower sidebar. Concrete functions omit implementation counts.
- Parameter hints appear beside calls. Signature help appears in the status bar after `(` or `,`. Completion and formatting use Platelet when available.
- Rename opens changed files as unsaved tabs. Review each tab before saving; undo is per tab. Quick fixes cover redundant `mut` and dotted paths. These features use a syntax index, not a full type checker.
- Only the active document sends unsaved content. Other project files are indexed from disk at startup (up to 1,000 Blood files, 512 directories; skips hidden folders, target and node_modules). Restart after external changes. Standalone files get Platelet analysis without indexing the containing directory or launching the compiler.

### Common features

- **Live diagnostics:** Aorta sends unsaved text after a 160 ms typing pause. Hover over underlines for details. F8 cycles live issues, then uses manual command output when there are no live issues.
- **Hover and definition:** Hover over a symbol to see its server signature and documentation. Ctrl+D follows definitions across files. Definitions in other files open in their own tabs.
- **Outline and workspace search:** Open a `.blood` file to initialize the project index. The lower sidebar lists document symbols. Type into **Workspace symbols** to search across the project, click a result to navigate, or clear the query to restore the outline.
- **Folding:** Ctrl+E hides one server-provided range at a time without deleting text. Editing or navigating expands it.

Without Platelet, Blood 0.0.19 does not advertise LSP completion or formatting. Aorta supplies local prefix suggestions, syntax colors, keyword help and a brace-based formatter. Check and Lint are separate, synchronous commands on the saved file, with a 15-second timeout.

## Build

See the [local comparison with Helix](docs/performance.md) for the benchmark method, results and limitations.

For Windows x64, follow the [Windows build instructions](docs/windows.md). For Linux, use Blood 0.0.25, Clang, GTK 3 and GtkSourceView 4. Install the development libraries (Debian/Ubuntu: `libgtk-3-dev libgtksourceview-4-dev`), then:

```sh
blood check
blood lint
blood test --engine native
blood build --release --opt 3 -o ./aorta
```

On this Nix host, set these variables **before** testing or building so the linker and runtime use compatible GTK and Pango versions:

```sh
sourceview=$(nix-build '<nixpkgs>' --no-out-link -A gtksourceview4)
gtk=$(nix-build '<nixpkgs>' --no-out-link -A gtk3)
glib=$(nix-build '<nixpkgs>' --no-out-link -A glib.out)
export NIX_LDFLAGS="-L$sourceview/lib -rpath $sourceview/lib:$gtk/lib:$glib/lib"
```

### Desktop launcher

The window uses the standalone A monogram. To install the launcher and icon for your user after building, make sure `~/.local/bin` is on your desktop session’s PATH, then run:

```sh
install -Dm755 aorta ~/.local/bin/aorta
share="${XDG_DATA_HOME:-$HOME/.local/share}"
data="$share/aorta"
install -Dm644 -t "$data" assets/aorta-128.png assets/heart.png
install -Dm644 -t "$data/styles" assets/styles/*.xml
install -Dm644 assets/aorta-icon.png "$share/icons/hicolor/512x512/apps/aorta.png"
install -Dm644 assets/aorta-128.png "$share/icons/hicolor/128x128/apps/aorta.png"
install -Dm644 assets/aorta.desktop "$share/applications/aorta.desktop"
```

If you installed the previous launcher, remove its old `~/.local/share/icons/hicolor/scalable/apps/aorta.svg` to prevent it from overriding the new icon. For Windows packaging, `assets/aorta.ico` contains ten sizes from 16 to 256 pixels.

The integration test starts a real `blood lsp` in a temporary package. The native widget tests exercise formatting, undo, tab switching and language detection when a graphical display is available. Use Xvfb for headless verification; without a display the widget test returns early. Set `BLOOD_NO_VERDICT_CACHE=1` to force a fresh run.

## Design and limits

- `tabs.blood` manages independent document buffers. `commands.blood` and `keys.blood` handle menus, palette and shortcuts. `modes.blood` selects syntax rules and `editing.blood` handles search and commenting.
- `screen.blood` builds the window. `appearance.blood` handles theme settings, `theme.blood` applies the palette, and `motion.blood` draws the animations. `gtk.blood` declares the native API.
- `explorer.blood` handles directory browsing. `insight.blood` indexes current-buffer declarations and resolves hover text. `completion.blood` supplies prefix suggestions.
- `desktop.blood` handles events, file dialogs, syntax tags and cursor synchronization. GtkSourceView owns interactive editing and undo history.
- `main.blood` handles startup and atomic saves. `document.blood` converts Unicode and byte positions. `language.blood` implements lexical tools and compiler commands.
- `blood_tools.blood` handles Platelet requests, `annotations.blood` positions native overlays and `workspace_edits.blood` validates edits.
- `server.blood` manages the child process. `lsp_wire.blood` handles nonblocking stdio, JSON-RPC framing, file URIs and UTF-16 positions. `lsp.blood` manages requests, versions and notifications. `lsp_ui.blood` connects replies to the editor.
- Designed for small files: the server uses full-text sync and local highlighting rescans the buffer. Local fallback lookup uses the first declaration, not lexical scope. Review formatter changes before saving.

See [editor research](docs/editors.md) for the VS Code, Zed, Helix and Neovim comparisons.
