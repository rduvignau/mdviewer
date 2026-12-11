# A quieter place to read Markdown

Welcome to **Md Viewer**, version **0.9.5**, a Qt app with local GitHub-style rendering and native KDE controls.
Open a document with **Ctrl+O**, or drop a Markdown, CSV, TSV, or source file into the window.

## Move or select

Choose a tool in the toolbar:

| Tool | Shortcut | What it does |
| :--- | :---: | :--- |
| **Browse** | **Ctrl+1** | Drag the page to move around, like Okular. |
| **Text Selection** | **Ctrl+2** | Drag across text to select it. Press **Ctrl+C** to copy. |

While selecting, hold **Space** to temporarily use the hand tool. Release it to
continue selecting. Clicking links works in both modes; dragging a link moves
the page in hand mode.

## Make yourself comfortable

- **Ctrl+F** opens search; **F3** finds the next match. Use **Aa** to match case.
- **Ctrl++ / Ctrl+−** zoom in and out; **Ctrl+0** resets the zoom.
- **Alt+Enter** opens file information, including the word count, file size, and
  any title, author, or tags supplied in YAML front matter.
- **Ctrl+P** opens the system print dialog.
- **File → Export as PDF…** saves the current preview with selectable text.
- **F5** reloads the current file from disk and keeps your reading position.
- **F6** shows the heading outline.
- **F11** toggles full screen; **Esc** closes search or exits full screen.
- **View → Document theme** offers light, dark, and follow-system colours.
- **Alt+Left / Alt+Right** move between documents you have opened.

The viewer remembers your tool, zoom, and reading positions. Changes made to an
open file are picked up automatically, including saves made by replacing the file.

## A familiar reading surface

The page has a fixed width, like Okular. Resizing the window keeps the text layout
stable; a narrow window gives you a horizontal scrollbar. Zoom scales the entire
page, and the percentage in the toolbar follows zoom buttons and Ctrl+wheel. The viewer waits **200 ms** after you stop resizing before updating its
viewport. The page stays at its current position during the drag and recentres
after that pause.

The **#61768c** blue-grey canvas, square paper edges, native menus, and native scrollbars
follow the Okular experience. Document formatting still follows GitHub.

## Reading preferences

Open **Settings → Configure Md Viewer…** (**Ctrl+,**) to adjust the page
width without changing text size. Try **1280 px** for wider documents or tables.
Changes preview immediately; **Apply** saves them, **Cancel** returns to the last
applied settings, and **Restore Defaults** brings back the original controls.

Heading link icons are off by default. The same dialog can enable them on hover. Right-click a heading link to copy its file-and-section URL.

Wide tables give prose columns more space and scroll horizontally when needed,
instead of breaking short words and IDs into individual letters.

CSV and TSV files use the first record as the column headers. Use **Filter rows**
to find rows by text in any column.

## Familiar formatting

Regular paragraphs, **bold**, *italics*, ~~strikethrough~~, `inline code`,
[links](https://github.com), and tables use familiar GitHub styling.

GitHub emoji shortcodes work offline. For example, `:warning:` renders as
:warning: and `:bulb:` renders as :bulb:.

> A reader should keep the focus on the document.
>
> Local files are rendered on your machine, without sending their contents to a server.

### Code blocks

```python
from pathlib import Path

for document in Path.home().glob("*.md"):
    print(f"Ready to read: {document.name}")
```

### Task lists

- [x] Local Markdown rendering
- [x] A hand tool for moving the document
- [x] Text selection and copying
- [ ] Your feedback on the first beta

### Details and footnotes

<details>
<summary>Small touches</summary>

Relative links to other Markdown files open here. Web links open in your browser.
Local images work relative to the Markdown file. Remote images are not fetched.

</details>

Footnotes are supported too.[^reader]

[^reader]: This is a viewer. The selection tool selects text; it does not edit your source file.

## Beta 0.4

This version focuses on reading. Mermaid diagrams and mathematical typesetting
are not included yet. GitHub-style rendering is a close local approximation;
it does not use GitHub's online rendering API.

---

**Try it:** switch to the hand, drag this document, then switch to text selection
and copy a paragraph.


## Credits and source license

The application code was written entirely by **OpenAI Codex**, guided by
**Romaric Duvignau**’s requirements, screenshots, testing, and feedback. The reading experience
is heavily inspired by **Okular**, and document styling by **GitHub rendering**.

Original application source code is **MIT licensed**. See **Help → About** for
credits, the full license text, and third-party component acknowledgements.


## Display options in 0.5

The default page width is **1100 px**. **Settings → Configure Md Viewer…**
lets you adjust it, enable optional heading links (off by default), hide code-copy
buttons, or switch wide tables between their own scrollbar and whole-document
scrolling. Code-copy buttons copy only the code, including its line breaks.

The zoom list includes **Fit Width** and **Auto Fit** alongside Okular-style
percentages from 12% to 400%. Auto Fit stops at 100%; Fit Width can enlarge.
Opening or closing Contents keeps the previous frame until the new layout is ready.


## Markdown and “My document”

**Md Viewer** also opens source files directly. Try a `.py` file: its contents
appear in a Python-highlighted code block, ready to read, search, select, or copy.
Other recognised extensions choose their own language; unknown text files use
plain text. In Markdown, use a language label after the opening code fence to
choose highlighting. All colouring happens locally with Pygments.

Created by OpenAI Codex with **Romaric Duvignau**’s direction and feedback.
Contact: [✉ duvignau@chalmers.se](mailto:duvignau@chalmers.se).


## Mathematics

Inline math such as $e^{i\pi}+1=0$ and $\frac{a}{b}$ now renders locally.
Use dollar delimiters for inline math and double dollars for display equations;
fenced blocks labelled `math` and LaTeX bracket delimiters work too.

Open **Help → Math examples** for integrals, matrices, aligned equations, and
syntax examples. In Text Selection mode, copying an equation produces LaTeX.
Equations follow your light/dark theme and appear in printed output. Code blocks
keep their original text. Everything works offline, with no TeX installation.


## Jupyter notebooks

Open an **`.ipynb`** file to read its Markdown, equations, code, and saved outputs
in the same viewer. Saved tables, plots, text, and errors appear beneath their
cells. All cells remain visible; execution labels show the counts saved by Jupyter.

This is an offline preview of saved results. Code does not run when opening a
notebook. Interactive outputs use a saved static representation when available.
The usual hand tool, selection, search, copy, zoom, and printing work here too.
Try **Help → Notebook examples**. File → Information lists cell and output counts.


## Diagrams

Fenced code blocks labelled **`mermaid`** now display as diagrams, including in
notebook Markdown cells. Open **Help → Diagram examples** to see flowcharts,
sequence diagrams, class diagrams, timelines, and more. Rendering is offline,
uses the document theme, and works with printing. Invalid diagrams stay readable
as source. Ordinary code blocks keep their original text.

## Alerts

GitHub-style Note, Tip, Important, Warning, and Caution blocks now render
with coloured borders and icons. See **Help → Alert examples**.
