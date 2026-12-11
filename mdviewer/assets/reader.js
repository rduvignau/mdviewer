(async () => {
  'use strict';
  if (window.readerContentReady) await window.readerContentReady;
  let mode = 'hand', temporaryHand = false, drag = null, dragFrame = 0, suppressClick = false;
  const body = document.body;
  const isHand = () => mode === 'hand' || temporaryHand;
  const updateCursor = () => {
    body.classList.toggle('hand-mode', isHand());
    body.classList.toggle('select-mode', !isHand());
  };
  function applyDrag() {
    dragFrame = 0;
    if (!drag || !drag.moved) return;
    drag.xTarget.scrollLeft = drag.left - drag.dx;
    drag.yTarget.scrollTop = drag.top - drag.dy;
  }
  const endDrag = () => {
    if (dragFrame) { cancelAnimationFrame(dragFrame); applyDrag(); }
    drag = null; body.classList.remove('panning');
  };
  const scrollParent = (element, axis) => {
    for (let node = element; node && node !== body; node = node.parentElement) {
      const css = getComputedStyle(node);
      if (/(auto|scroll)/.test(axis === 'x' ? css.overflowX : css.overflowY) &&
          (axis === 'x' ? node.scrollWidth > node.clientWidth : node.scrollHeight > node.clientHeight)) return node;
    }
    return document.scrollingElement;
  };
  document.addEventListener('pointerdown', event => {
    suppressClick = false;
    if (!isHand() || event.button !== 0 || event.target.closest('summary, input, button, .reader-data-filter')) return;
    if (document.documentElement.dataset.headingLinks === 'true' &&
        event.target.closest('h1,h2,h3,h4,h5,h6') && !event.target.closest('.reader-heading-anchor')) return;
    // Leave the native scrollbars usable.
    if (event.clientX >= document.documentElement.clientWidth) return;
    const xTarget = scrollParent(event.target, 'x'), yTarget = scrollParent(event.target, 'y');
    drag = {x: event.clientX, y: event.clientY, left: xTarget.scrollLeft,
            top: yTarget.scrollTop, xTarget, yTarget, moved: false};
    event.target.setPointerCapture(event.pointerId);
    body.classList.add('panning');
    event.preventDefault();
  });
  document.addEventListener('pointermove', event => {
    if (!drag) return;
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
    if (drag.moved) {
      drag.dx = dx; drag.dy = dy;
      if (!dragFrame) dragFrame = requestAnimationFrame(applyDrag);
      suppressClick = true;
    }
  });
  document.addEventListener('pointerup', endDrag);
  document.addEventListener('pointercancel', endDrag);
  window.addEventListener('blur', () => { temporaryHand = false; endDrag(); updateCursor(); });
  document.addEventListener('click', event => {
    if (suppressClick) { event.preventDefault(); event.stopPropagation(); suppressClick = false; return; }
    const link = event.target.closest('a');
    if (link && (link.getAttribute('href') || '').startsWith('#')) {
      event.preventDefault();
      try { window.reader.goTo(decodeURIComponent(link.getAttribute('href').slice(1))); } catch (_) { /* malformed anchor */ }
    }
  }, true);
  document.addEventListener('keydown', event => {
    if (event.target.id === 'reader-data-query') return;
    if (event.code === 'Space' && !event.ctrlKey && !event.altKey && !event.metaKey) {
      temporaryHand = true; updateCursor(); event.preventDefault();
    }
  });
  document.addEventListener('keyup', event => {
    if (event.code === 'Space') { temporaryHand = false; endDrag(); updateCursor(); }
  });
  // Keep short columns compact, reserve usable widths for prose, and prefer
  // horizontal scrolling over shrinking a word to a one-character column.
  for (const table of document.querySelectorAll('article table')) {
    const rows = Array.from(table.rows);
    if (!rows.length || Array.from(rows[0].cells).some(cell => cell.colSpan !== 1)) continue;
    const dataRows = rows.slice(1, 65);
    Array.from(rows[0].cells).forEach((header, column) => {
      const samples = dataRows.map(row => row.cells[column])
        .filter(cell => cell && cell.colSpan === 1)
        .map(cell => (cell.textContent || '').trim().replace(/\s+/g, ' '));
      const nonempty = samples.filter(Boolean);
      const compact = nonempty.length === 0 || nonempty.every(text => text.length <= 14 && !/\s/.test(text));
      const average = nonempty.reduce((sum, text) => sum + text.length, 0) / Math.max(1, nonempty.length);
      const headerWord = Math.max(0, ...header.textContent.trim().split(/\s+/).map(word => word.length));
      const longestValue = Math.max(0, ...nonempty.map(text => text.length));
      const preferred = compact ? Math.min(16, Math.max(4, longestValue + 2)) : average <= 24 ? 14 : average <= 80 ? 20 : 32;
      header.style.minWidth = Math.min(40, Math.max(preferred, Math.min(24, headerWord + 2))) + 'ch';
    });
    // Exceptionally long URLs/identifiers may break inside a cell; ordinary words do not.
    for (const cell of table.querySelectorAll('th,td')) {
      if (/\S{65,}/.test(cell.textContent)) cell.classList.add('reader-long-token');
    }
    table.tabIndex = 0;
  }
  for (const heading of document.querySelectorAll('article h1[id], article h2[id], article h3[id], article h4[id], article h5[id], article h6[id]')) {
    const link = document.createElement('a');
    link.className = 'reader-heading-anchor';
    link.href = '#' + encodeURIComponent(heading.id);
    link.title = 'Link to this section';
    link.setAttribute('aria-label', 'Link to section: ' + heading.textContent);
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none'); svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '1.8'); svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS(ns, 'path');
    path.setAttribute('d', 'M10 7l3-3a5 5 0 0 1 7 7l-3 3 M14 17l-3 3a5 5 0 0 1-7-7l3-3 M8 16l8-8');
    svg.appendChild(path); link.appendChild(svg); heading.prepend(link);
  }
  for (const pre of document.querySelectorAll('article pre')) {
    const code = pre.querySelector('code');
    if (!code) continue;
    const wrapper = document.createElement('div'); wrapper.className = 'reader-code-block';
    pre.parentNode.insertBefore(wrapper, pre); wrapper.appendChild(pre);
    const button = document.createElement('button');
    button.className = 'reader-copy-code'; button.type = 'button';
    button.title = 'Copy code to clipboard'; button.setAttribute('aria-label', button.title);
    button.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8" y="3" width="13" height="13" rx="2"/><path d="M16 19v2H3V8h2"/></svg>';
    const original = button.innerHTML;
    button.addEventListener('click', event => {
      event.stopPropagation();
      if (!bridge) return;
      bridge.copy_code(code.textContent, success => {
        if (!success) return;
        button.title = 'Copied!'; button.setAttribute('aria-label', button.title);
        button.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m4 12 5 5L20 6"/></svg>';
        setTimeout(() => {button.innerHTML = original; button.title = 'Copy code to clipboard'; button.setAttribute('aria-label', button.title);}, 1600);
      });
    });
    wrapper.appendChild(button);
  }
  function updateTableLayout() {
    const root = document.documentElement;
    const width = parseInt(root.style.getPropertyValue('--reader-page-width'), 10) || 1100;
    root.style.setProperty('--reader-effective-width', width + 'px');
    let effective = width;
    for (const table of document.querySelectorAll('article table')) {
      if (root.dataset.tableScroll === 'false') {
        const gutter = table.closest('.nb-notebook') ? 52 : 0;
        table.style.width = Math.max(100, width - 90 - gutter) + 'px';
        effective = Math.max(effective, table.scrollWidth + 90 + gutter);
      } else table.style.width = '';
    }
    root.style.setProperty('--reader-effective-width', Math.ceil(effective) + 'px');
  }
  updateTableLayout();
  window.reader = {
    configure(options) {
      const root = document.documentElement;
      if (Number.isFinite(options.pageWidth)) {
        root.style.setProperty('--reader-page-width', Math.max(640, Math.min(2400, Math.round(options.pageWidth))) + 'px');
      }
      if (typeof options.headingLinks === 'boolean') root.dataset.headingLinks = String(options.headingLinks);
      if (typeof options.copyCode === 'boolean') root.dataset.copyCode = String(options.copyCode);
      if (typeof options.tableScroll === 'boolean') root.dataset.tableScroll = String(options.tableScroll);
      updateTableLayout();
      report();
    },
    setScale(value) {
      if (Math.abs((parseFloat(body.style.zoom) || 1) - value) < .000001) return;
      body.style.zoom = value;
      body.style.width = '100%';
      report();
    },
    setMode(value) { mode = value; endDrag(); window.getSelection().removeAllRanges(); updateCursor(); },
    viewportResized(serial) {
      requestAnimationFrame(() => requestAnimationFrame(() => {
        report();
        if (bridge) bridge.painted(serial);
      }));
    },
    position() { return {x: window.scrollX, y: window.scrollY}; },
    restore(position) { window.scrollTo(position.x || 0, position.y || 0); },
    goTo(anchor) { const el = document.getElementById(anchor); if (el) el.scrollIntoView({block: 'start'}); },
    selectAll() {
      const range = document.createRange(); range.selectNodeContents(document.querySelector('article'));
      const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    }
  };
  // Keep the Qt scrollbars in sync with wheel, hand, keyboard, and anchor scrolling.
  let bridge = null, scheduled = false, appliedScrollSerial = 0;
  let nativeScroll = null, nativeFrame = 0;
  const report = () => {
    if (!bridge || scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      const root = document.scrollingElement;
      bridge.metrics(JSON.stringify({x: scrollX, y: scrollY, width: root.scrollWidth,
        height: root.scrollHeight, viewportWidth: innerWidth, viewportHeight: innerHeight,
        scrollSerial: appliedScrollSerial, paperWidth: document.querySelector('article').offsetWidth}));
    });
  };
  const query = document.querySelector('.reader-data-filter input#reader-data-query');
  const count = document.querySelector('.reader-data-filter .reader-data-count');
  if (query && count) {
    const rows = Array.from(document.querySelectorAll('.reader-data-table tbody tr'), row => ({
      row,
      text: Array.from(row.cells, cell => cell.textContent.toLowerCase()).join('\n')
    }));
    const filterRows = () => {
      const term = query.value.trim().toLowerCase();
      let visible = 0;
      for (const {row, text} of rows) {
        row.hidden = !text.includes(term);
        if (!row.hidden) visible++;
      }
      count.textContent = visible + ' of ' + rows.length + ' rows';
    };
    query.addEventListener('input', () => {
      filterRows();
      updateTableLayout();
      report();
    });
    filterRows();
  }
  if (typeof QWebChannel !== 'undefined' && typeof qt !== 'undefined') {
    new QWebChannel(qt.webChannelTransport, channel => {
      bridge = channel.objects.viewport;
      bridge.ready(location.href);
      bridge.scroll_requested.connect((x, y, serial) => {
        nativeScroll = {x, y, serial};
        if (!nativeFrame) nativeFrame = requestAnimationFrame(() => {
          nativeFrame = 0;
          const target = nativeScroll; nativeScroll = null;
          window.scrollTo(target.x, target.y);
          appliedScrollSerial = target.serial;
          report(); // Also acknowledge a request that leaves the position unchanged.
        });
      });
      report();
      new ResizeObserver(report).observe(document.querySelector('article'));
      window.addEventListener('scroll', report, {passive: true});
      window.addEventListener('load', report, true);
      window.addEventListener('resize', () => {
        report();
      });
    });
  }
  updateCursor();
})();
