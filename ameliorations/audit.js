(() => {
  const lum = c => { const m = c.match(/[\d.]+/g); if (!m) return null; const [r, g, b] = m.slice(0, 3).map(x => { x = x / 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return { L: .2126 * r + .7152 * g + .0722 * b, a: m[3] == null ? 1 : +m[3] }; };
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.backgroundImage && cs.backgroundImage !== 'none' && /gradient/.test(cs.backgroundImage)) { const m = cs.backgroundImage.match(/rgba?\([^)]+\)/); if (m) return { c: m[0], el: e }; } const l = lum(cs.backgroundColor); if (l && l.a > .5) return { c: cs.backgroundColor, el: e }; } return { c: 'rgb(10,11,14)', el: document.body }; };
  const out = new Set();
  document.querySelectorAll('body *').forEach(el => {
    if (!el.childNodes.length || ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight) return;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || +cs.opacity === 0) return;
    let fg = lum(cs.color); const b = bgOf(el), bg = lum(b.c); if (!fg || !bg) return;
    if (cs.webkitTextFillColor && /rgba?\(0, 0, 0, 0\)/.test(cs.webkitTextFillColor)) return;
    const cr = (Math.max(fg.L, bg.L) + .05) / (Math.min(fg.L, bg.L) + .05);
    if (cr < 3) out.add(`${cr.toFixed(1)} | ${el.tagName.toLowerCase()}.${[...el.classList].join('.')} "${el.textContent.trim().slice(0, 30)}" fg ${cs.color} bg ${b.c} sur ${b.el.tagName.toLowerCase()}.${[...b.el.classList].join('.')}`);
  });
  return [...out];
})()
