(() => {
  'use strict';
  // Run once before reader layout and scroll synchronisation are initialised.
  const macros = {};
  for (const element of document.querySelectorAll('article .math.inline, article .math.block')) {
    if (element.closest('pre, code')) continue;
    const source = element.textContent.trim();
    try {
      katex.render(source, element, {
        displayMode: element.classList.contains('block'), output: 'htmlAndMathml',
        throwOnError: true, trust: false, strict: 'ignore',
        maxSize: 10, maxExpand: 1000, macros
      });
    } catch (error) {
      // Error strings can include input markup; never insert them as HTML.
      element.textContent = source;
      element.classList.add('reader-math-error');
      element.title = 'Could not render this equation: ' + error.message;
    }
  }
  // Fit an unusually wide display to the printable width rather than cropping it.
  window.addEventListener('beforeprint', () => {
    for (const element of document.querySelectorAll('article .math.block')) {
      element.style.removeProperty('--reader-math-print-size');
      const display = element.querySelector('.katex-display');
      if (!display || !element.clientWidth) continue;
      const ratio = element.clientWidth / display.scrollWidth;
      if (ratio < 1) {
        const size = parseFloat(getComputedStyle(element).fontSize);
        element.style.setProperty('--reader-math-print-size', (size * ratio * .99) + 'px');
      }
    }
  });
  window.addEventListener('afterprint', () => {
    for (const element of document.querySelectorAll('article .math.block')) {
      element.style.removeProperty('--reader-math-print-size');
    }
  });
})();
