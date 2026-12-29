# Changelog

## 0.2.1 — Windows x64 release

### Windows

- Install Aorta offline for your account with a Start menu shortcut and an optional desktop shortcut. Setup supports upgrades, repair and removal.
- Use the integrated toolbar to move, minimize, maximize and close the window. Text, controls and artwork follow the Windows display scale.
- Handle Windows drive letters, UNC shares, Unicode paths and file URIs in the editor, compiler diagnostics and language server.

### Editor

- Add multi-file tabs, independent undo history, unsaved markers and multi-file launch.
- Browse folders in the expandable Explorer tree. Use File, Code and View menus or the searchable command palette.
- Add multi-language syntax highlighting, word completion, search and line commenting.
- Choose Pulse, Vein or Bone and optionally enable Insane Mode. The heart animation now follows GTK's frame clock.
- Coalesce queued edits, sync changed GTK ranges, color Blood files progressively and defer symbol reindexing during typing. Preserve atomic saves and external-change checks.
- Integrate optional Blood Platelet with enhanced hover docs, reference and implementation counts, signature help, parameter hints, navigation, completion, formatting, quick fixes and workspace rename.
- Use the standalone A monogram for the application window and Linux desktop launcher.

### Shortcut changes

Ctrl+N creates a tab, F8 goes to the next diagnostic, Ctrl+F finds text, and Ctrl+Shift+I formats Blood.

## 0.2.0 — Initial public release

- Native Linux desktop editor for Blood with a file explorer, undo/redo, atomic saves and external-change detection.
- Syntax highlighting, local completion, hover documentation and indentation formatting.
- Blood language server integration for live diagnostics, definitions, document and workspace symbols, and code folding.
- On-demand compiler checks and linting.
