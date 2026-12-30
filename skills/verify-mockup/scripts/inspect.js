() => {
  const faults = new Set();
  const root = document.documentElement;
  if (root.scrollWidth > root.clientWidth + 1) faults.add('Horizontal overflow: ' + root.scrollWidth);
  if (!document.body.innerText.trim()) faults.add('No visible content');
  const luminance = color => color.match(/[\d.]+/g).slice(0,3).reduce((sum, c, i) => {
    const n = Number(c)/255;
    return sum + [0.2126,0.7152,0.0722][i]*(n <= .04045 ? n/12.92 : ((n+.055)/1.055)**2.4);
  },0);
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (!el.getClientRects().length || cs.visibility !== 'visible') continue;
    if (el.matches('img') && !el.naturalWidth) faults.add('Broken image');
    if (el.matches('button,a[href]') && !(el.innerText?.trim() || el.getAttribute('aria-label') ||
        el.getAttribute('aria-labelledby') || el.querySelector('img[alt],svg title'))) faults.add('Unnamed control');
    if (!Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    // Screen-reader-only table cells can retain their intrinsic text width.
    const hiddenBox = cs.position === 'absolute' && cs.clipPath === 'inset(50%)' &&
        el.clientWidth <= 1 && el.clientHeight <= 1 && !el.matches('button,a,input,select,textarea,[tabindex]');
    if (!hiddenBox && ['clip','hidden'].includes(cs.overflowX) && el.scrollWidth > el.clientWidth + 1 &&
        cs.textOverflow !== 'ellipsis') faults.add('Clipped text in ' + el.localName);
    let bg = 'rgb(255, 255, 255)';
    for (let node = el; node; node = node.parentElement) {
      const s = getComputedStyle(node);
      if (s.backgroundImage !== 'none' || s.opacity !== '1') { bg = null; break; }
      if (s.backgroundColor !== 'rgba(0, 0, 0, 0)') { bg = s.backgroundColor; break; }
    }
    if (!bg?.startsWith('rgb(') || !cs.color.startsWith('rgb(') || el.matches(':disabled')) continue;
    const a = luminance(cs.color), b = luminance(bg);
    const ratio = (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    const size = parseFloat(cs.fontSize);
    if (ratio < (size >= 24 || (size >= 18.67 && +cs.fontWeight >= 700) ? 3 : 4.5))
      faults.add('Contrast ' + ratio.toFixed(2) + ':1 on ' + el.localName + ' ' + cs.color + ' / ' + bg);
  }
  return [...faults];
}
