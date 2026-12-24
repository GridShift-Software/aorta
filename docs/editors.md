# Editor architecture and tooling

## What the editors do

- **VS Code:** The [piece-tree buffer](https://github.com/microsoft/vscode/blob/main/src/vs/editor/common/model/pieceTreeTextBuffer/pieceTreeTextBuffer.ts) provides snapshots and converts between positions and offsets. The [language API](https://github.com/microsoft/vscode-docs/blob/main/api/language-extensions/programmatic-language-features.md) separates diagnostic collections from providers that return formatting edits. Both features can be supplied directly or through a language server.
- **Zed:** Its [language buffer](https://github.com/zed-industries/zed/blob/main/crates/language/src/buffer.rs) keeps a syntax map and diagnostic sets keyed by server. [Language configuration](https://github.com/zed-industries/zed/blob/main/docs/src/configuring-languages.md) separates Tree-sitter highlighting and structure from semantic services. Servers typically supply lint results; formatting can also use an external command.
- **Helix:** The [document](https://github.com/helix-editor/helix/blob/master/helix-view/src/document.rs) uses a rope for text and transactions for edits. A [configured formatter](https://github.com/helix-editor/helix/blob/master/book/src/languages.md) takes precedence over LSP formatting: it reads the entire document on stdin and writes formatted text to stdout.
- **Neovim:** [Buffer events](https://github.com/neovim/neovim/blob/master/runtime/doc/api.txt) carry a change counter that clients can check before applying results. [Diagnostic producers](https://github.com/neovim/neovim/blob/master/runtime/doc/diagnostic.txt) use separate namespaces, so a linter can update its findings independently of an LSP client. [LSP formatting](https://github.com/neovim/neovim/blob/master/runtime/doc/lsp.txt) can target a specific client.

## Recommended first version in pure Blood

1. **Keep one document model.** Start with UTF-8 text, line starts and a revision counter. Route typing, deletion and formatting through the same undoable range replacement. Keep storage private; adopt a rope or piece tree only if measured edit costs warrant it.
2. **Separate findings from changes.** Run lint on demand against a snapshot. Replace only that producer’s diagnostics, including when the new list is empty. Discard stale results. A formatter should return proposed text, never write the file; apply changed output only if the revision still matches.
3. **Keep language support optional.** Begin with built-in Blood functions for highlighting, linting and formatting where available. Leave unavailable actions disabled. Defer subprocesses, LSP, native parser dependencies and a plugin host. Editing and saving should work without any of them.
