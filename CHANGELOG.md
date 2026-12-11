# Changelog

## 1.1 (2026-12-11)

- Scope Ctrl+wheel zoom handling to the WebEngine view to avoid a startup
  crash with PySide6 on macOS.
- Document macOS setup alongside the Ubuntu and Kubuntu installation
  instructions.

## 1.0.1

- Streamline the project README and add five screenshots of the viewer.
- Bundle the sample documents and notebook under `examples/`, accessible from
  the **Help** menu.
- Move checkout instructions and regression check documentation to
  [tests/README.md](tests/README.md).
- Fall back to built-in syntax highlighting when the preferred notebook lexer
  is unavailable. Run Qt checks with a virtual display and wait for alert theme
  reloads before checking colors.

## 1.0.0

- Remember the Contents pane's width, dock side, visibility, and floating layout.
- Export A4 PDFs with selectable, searchable text from **File → Export as PDF…**.
- Install and uninstall per user on Ubuntu/Kubuntu 24.04 with system Qt 5.
- Build identical source archives from the same commit, with SHA-256 checksums.
- Run Python, Qt, and packaged installation checks in GitHub Actions.

See the [release checklist](RELEASING.md) for the open reload findings from
release testing and the supported Qt target.

## 0.9.5 beta

- Preview CSV and TSV files as tables with a case-insensitive row filter. The
  first record supplies the headers, and quoted cells can include delimiters,
  doubled quotes, and line breaks.
- Show row and column totals in Document Information. Print the currently
  visible rows and open data tables from Dolphin’s **Open With** menu.

## 0.9.4 beta

- Render GitHub Unicode emoji shortcodes offline in Markdown and notebook cells.
  Escaped shortcodes and names without a Unicode alias remain visible as text.

## 0.9.3 beta

- Reload the current file from disk with F5 and retain the reading position.
  **Ctrl+R** and **File → Reload** also reload the file.

## 0.9.2 beta

- Show YAML front matter title, author, and tags in Document Information.
  Authors and tags accept a string or a list. A valid header is excluded from
  the reading page and word count. Malformed headers remain readable.

## 0.9.1 beta

- Render GitHub-style Note, Tip, Important, Warning, and Caution alerts in
  Markdown and notebook Markdown cells, with icons and colored borders in both
  themes and printed output.

## 0.9.0 beta

- Render Mermaid diagrams offline, including flowcharts, sequence diagrams,
  timelines, and pie charts. Invalid or unsupported diagrams show readable
  source with an error tooltip.
- Reuse diagram images on resize and restore the reading position after the
  diagram layout completes.

## 0.8.1 beta

- Keep the rendered document in place while dragging the Contents divider,
  including repeated drags during a pending refresh and either dock side.

## 0.8.0 beta

- Preview saved Jupyter notebooks offline, including Markdown, code, plots,
  tables, equations, and saved errors. Notebook code stays inert.
- Load embedded attachments and local images, show cell and output counts,
  and reuse the reader’s search, zoom, outline, reload, and printing tools.

## 0.7.0 beta

- Render inline and display math offline with KaTeX. Support dollar signs,
  LaTeX brackets, and fenced math blocks.
- Copy selected equations as TeX. Keep malformed or unsupported equations
  visible as source.

## 0.6.0 beta

- Rename the app to Md Viewer and add highlighted previews of source files.
  Code uses a lexer selected by filename, with a plain-text fallback.
- Register source files in KDE’s **Open With** menu alongside Markdown.

## 0.5.0 beta

- Add configurable code copy and wide-table scrolling, Fit Width and Auto Fit,
  and buffered Contents opening and closing.
- Use a 1100 px default page width and hide heading links by default. Keep
  explicitly saved custom widths.

## 0.4.0 beta

- Add display preferences with live page-width preview, optional heading links,
  and content-aware table widths. Publish the application source under the
  MIT license.

## 0.3.0 beta

- Add responsive scrolling, buffered resize, native printing, and KDE
  **Open With** registration.
