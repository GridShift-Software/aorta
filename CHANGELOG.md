# Changelog

## Unreleased

- Integrate the Windows caption buttons into the editor toolbar, scale text and layout at fractional DPI, and synchronize the heart animation with GTK's frame clock.

- Add Windows x64 support and a per-user offline installer with Start menu and optional desktop shortcuts, updates, repair and removal.
- Handle Windows drive letters, UNC shares, Unicode paths and file URIs in the editor, compiler diagnostics and language server.

- Coalesce queued edits, sync changed GTK ranges, color Blood files progressively and defer symbol reindexing during typing. Preserve atomic saves and external-change checks.

- Integrate optional Blood Platelet with enhanced hover docs, reference and implementation counts, signature help, parameter hints, navigation, completion, formatting, quick fixes and workspace rename.

- Add multi-file tabs, independent undo history, unsaved markers and multi-file launch.
- Replace the toolbar with File, Code and View menus and a searchable command palette.
- Add multi-language syntax highlighting, word completion, search and line commenting.
- Shortcut changes: Ctrl+N creates a tab, F8 goes to the next diagnostic, Ctrl+F finds text, and Ctrl+Shift+I formats Blood.

- Use the standalone A monogram for the application window and Linux desktop launcher.

## 0.2.0 — Initial public release

- Native Linux desktop editor for Blood with a file explorer, undo/redo, atomic saves and external-change detection.
- Syntax highlighting, local completion, hover documentation and indentation formatting.
- Blood language server integration for live diagnostics, definitions, document and workspace symbols, and code folding.
- On-demand compiler checks and linting.
