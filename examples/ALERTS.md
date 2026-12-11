# GitHub-style alerts

Alerts highlight useful information without interrupting the reader with controls.
They render offline in Markdown documents and notebook Markdown cells.

> [!NOTE]
> Useful context, even when skimming a document.

> [!TIP]
> Press **Ctrl+F** to search, or use the Contents sidebar to find a heading.

> [!IMPORTANT]
> Notebook previews display **saved outputs**. Opening a notebook never runs its code.

> [!WARNING]
> Check your changes before replacing an existing file.

> [!CAUTION]
> Deleting the only copy of a document loses its contents.

## Writing an alert

Put the marker alone on the first line of a blockquote:

```markdown
> [!NOTE]
> This is a note with **bold text**, a [link](https://example.com),
> and inline math: $x^2 + y^2 = z^2$.
```

> [!NOTE]
> This is a note with **bold text**, a [link](https://example.com),
> and inline math: $x^2 + y^2 = z^2$.

Body paragraphs, lists, and code blocks keep their normal Markdown formatting.
Only Note, Tip, Important, Warning, and Caution markers are recognised.
Ordinary blockquotes and markers inside code stay literal. Like GitHub, alerts
must be at the document level, outside lists or other blockquotes.
