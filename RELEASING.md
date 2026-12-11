# Release checklist

## Before tagging

1. Run `tools/check.sh` with the locked dependencies and system PyQt5 WebEngine
   on Ubuntu 24.04. A regular user account is required for installation checks.
2. Check the [changelog](CHANGELOG.md) and move the relevant entries from
   **Unreleased** into a dated release section.
3. Set the same release version in `mdviewer/__init__.py`, `README.md`, and
   `examples/WELCOME.md`. Commit the updates and wait for the checks on `main` to pass.
4. Create an annotated tag such as `v1.0.0` on the tested commit. Push the tag to
   run the same checks against it. The workflow verifies the tag against the
   application's version.
5. Download the `mdviewer-source` workflow artifact from the successful tag run.
   Verify its SHA-256 checksum and attach the archive and checksum to a GitHub
   release with notes from the changelog.

## Build and verify locally

The builder uses a committed Git tree and its commit timestamp. It fixes the tar
permissions and omits the gzip filename and timestamp. Use the same Git and gzip
toolchain when comparing builds. Ubuntu 24.04 supplies the CI toolchain. The
archive includes the bundled browser assets and the pinned dependency list.
Mermaid asset rebuild instructions are in [tools/mermaid](tools/mermaid/README.md).

```sh
tools/build-release.sh HEAD
(cd dist && sha256sum --check mdviewer-*.tar.gz.sha256)
tools/check-install.sh dist/mdviewer-*.tar.gz
```

GitHub Actions compares two independent archive builds byte for byte and runs
the install lifecycle in a temporary home. Release publication is manual.

## Open findings from 1.0 release testing

- A queued autosave of the previous file can supersede an explicit open while a
  large notebook is rendering.
- A second save between the renderer reading the file and displaying the result
  can leave the preview on an older revision.
- CI targets Qt 5.15 on Ubuntu 24.04. The macOS setup uses the experimental
  PySide6 runtime. See the [installation instructions](README.md#macos).

Private test documents, local configuration, virtual environments, old
snapshots, and generated release archives belong outside the tracked source.
