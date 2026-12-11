window.readerContentReady = (async () => {
  'use strict';
  const blocks = Array.from(document.querySelectorAll('article .reader-diagram'));
  try {
    mdMermaid.initialize({
      startOnLoad: false, securityLevel: 'strict', suppressErrorRendering: true,
      theme: document.documentElement.dataset.theme === 'dark' ? 'dark' : 'default',
      fontFamily: 'sans-serif', htmlLabels: false,
      flowchart: {htmlLabels: false, useMaxWidth: false},
      maxTextSize: 50000, maxEdges: 500, deterministicIds: true,
      secure: ['secure', 'securityLevel', 'startOnLoad', 'suppressErrorRendering', 'maxTextSize', 'maxEdges', 'htmlLabels', 'themeCSS', 'theme', 'themeVariables', 'fontFamily', 'flowchart']
    });
    for (let index = 0; index < blocks.length; index++) {
      const block = blocks[index];
      const source = block.textContent;
      try {
        const result = await mdMermaid.render('reader-diagram-' + index, source);
        const svg = new DOMParser().parseFromString(result.svg, 'image/svg+xml').documentElement;
        const box = (svg.getAttribute('viewBox') || '').trim().split(/[ ,]+/).map(Number);
        // Mermaid sometimes uses width=100%; give the image its actual diagram
        // dimensions so small sequence diagrams do not expand to page width.
        if (box.length === 4 && box.every(Number.isFinite) && box[2] > 0 && box[3] > 0) {
          svg.setAttribute('width', String(box[2]));
          svg.setAttribute('height', String(box[3]));
          svg.style.width = box[2] + 'px';
          svg.style.height = box[3] + 'px';
          svg.style.removeProperty('max-width');
        }
        const serialized = new XMLSerializer().serializeToString(svg);
        const image = document.createElement('img');
        image.alt = 'Mermaid diagram';
        image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(serialized);
        // Decode before revealing the page and restoring its reading position.
        await image.decode();
        block.replaceChildren(image);
        block.classList.add('reader-diagram-rendered');
      } catch (error) {
        block.classList.add('reader-diagram-error');
        block.title = 'Could not render this diagram: ' + error.message;
      }
    }
  } catch (error) {
    for (const block of blocks) {
      block.classList.add('reader-diagram-error');
      block.title = 'Could not load the diagram renderer: ' + error.message;
    }
  } finally {
    document.documentElement.classList.remove('reader-diagrams-loading');
  }
})();
