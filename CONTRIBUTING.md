# Contributing to Aorta

Aorta uses [Git Flow](https://nvie.com/posts/a-successful-git-branching-model/) and [Semantic Versioning](https://semver.org/). Git alone is sufficient; no Git Flow extension is required.

- `main` is the default branch and holds released code.
- `develop` integrates work for the next release. Start `feature/<topic>` and `bugfix/<topic>` from the latest `develop` and open pull requests back to it.
- Branch `release/X.Y.Z` from `develop` for stabilization. Update the version in `package.blood` and the release notes in `CHANGELOG.md`. Merge into `main` with a merge commit, tag that commit with an annotated `vX.Y.Z` tag, then merge `main` back into `develop`.
- For urgent fixes, branch `hotfix/X.Y.Z` from `main`. Follow the same version, changelog, test, merge, tag and back-merge steps as a release.

For example, to start a feature:

```sh
git fetch origin
git switch -c feature/example origin/develop
```

Before opening a pull request, run the checks, native tests and build in the [README](README.md#build). Use a graphical display or Xvfb for widget tests. Describe any UI changes and how you verified them.

## Version policy

The public interface includes the CLI, documented editing commands and file-handling behavior. Use patch releases for compatible fixes, minor releases for compatible features, and major releases for breaking changes after 1.0. During initial development (`0.x`), put breaking changes in a minor release and call them out in the changelog. Never reuse a published tag.
