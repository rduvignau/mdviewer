# Diagrams in Md Viewer

Fenced blocks labelled `mermaid` render locally as diagrams. They work offline,
follow the light/dark document theme, and appear in printed output.

## Flowchart

```mermaid
flowchart LR
    A[Open notebook] --> B{Saved outputs?}
    B -->|Yes| C[Display plots and tables]
    B -->|No| D[Display code only]
```

## Sequence diagram

```mermaid
sequenceDiagram
    participant Reader
    participant Viewer
    Reader->>Viewer: Open document
    Viewer-->>Reader: Show saved content
```

## Class diagram

```mermaid
classDiagram
    Document <|-- Notebook
    Document : title
    Document : render()
    Notebook : cells
```

## State diagram

```mermaid
stateDiagram-v2
    [*] --> Loading
    Loading --> Reading
    Reading --> Loading: Open another file
    Reading --> [*]: Close
```

## Entity relationship diagram

```mermaid
erDiagram
    NOTEBOOK ||--o{ CELL : contains
    CELL ||--o{ OUTPUT : stores
```

## Timeline

```mermaid
timeline
    title Reading features
    Markdown : Styled documents
    Code : Syntax highlighting
    Notebooks : Saved outputs
    Diagrams : Mermaid rendering
```

## Pie chart

```mermaid
pie title Notebook cells
    "Markdown" : 16
    "Code" : 16
```

## Gantt chart

```mermaid
gantt
    title A small project
    dateFormat YYYY-MM-DD
    section Work
    Draft :2026-01-01, 2d
    Review :2026-01-03, 1d
```

## Mind map

```mermaid
mindmap
  root((Md Viewer))
    Markdown
    Code
    Mathematics
    Notebooks
```

## Alongside mathematics

Equations such as $e^{i\pi}+1=0$ still render in the same document.

## Source and compatibility

Use a normal fenced block with the language name `mermaid`. For example:

````markdown
```mermaid
flowchart LR
    A[Read] --> B[Understand]
```
````

Rendering happens once when the document loads. Zoom and resizing reuse the
finished diagram. Diagram links and callbacks are inactive in this static viewer.
If a diagram is invalid or unsupported, its source stays visible; hover over it
for the error. Ordinary code blocks keep their original text.
