// Render the icons of one style: squircle plate + glyph.
// Usage: node render.js <icons.json> <dataDir> <outDir> [size] [style]
// Styles: dark (black plate, white glyph), color (black plate, brand-colour glyph), glass (frosted plate, white glyph),
//         glassColor (frosted plate, brand-colour glyph), blue (navy-to-blue plate, white glyph).
const fs = require('fs'), path = require('path');
const { Resvg } = require('@resvg/resvg-js');
const [,, mapFile, dataDir, outDir, sizeArg, styleArg] = process.argv;
const S = 256; const OUT = parseInt(sizeArg || '192', 10);
const FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf';

function squircle(x0, y0, w, h, n = 5, steps = 240) {
  const cx = x0 + w / 2, cy = y0 + h / 2, a = w / 2, b = h / 2; let d = '';
  for (let i = 0; i < steps; i++) {
    const t = (i / steps) * 2 * Math.PI, c = Math.cos(t), s = Math.sin(t);
    const x = cx + a * Math.sign(c) * Math.pow(Math.abs(c), 2 / n);
    const y = cy + b * Math.sign(s) * Math.pow(Math.abs(s), 2 / n);
    d += (i ? 'L' : 'M') + x.toFixed(2) + ' ' + y.toFixed(2);
  }
  return d + 'Z';
}
const SQ = squircle(14, 10, 228, 228, 4.2);

// plate looks: body gradient stops [offset, colour, opacity], top highlight, rim strength, optional glass sheen
const PLATES = {
  dark: { stops: [[0, '#2c2c30', 1], [0.42, '#121214', 1], [1, '#020202', 1]], hl: 0.10, rim: [0.30, 0.05, 0.03, 0.14], shadow: 0.55 },
  glass: { stops: [[0, '#8a909c', 0.62], [0.5, '#4a4f59', 0.62], [1, '#262930', 0.70]], hl: 0.22, rim: [0.70, 0.16, 0.08, 0.34],
           shadow: 0.35, sheen: true },
  blue: { stops: [[0, '#070a18', 1], [0.48, '#1a2563', 1], [1, '#4d66ee', 1]], hl: 0.07, rim: [0.30, 0.06, 0.05, 0.28], shadow: 0.55 },
};
const STYLES = {
  dark: { plate: 'dark', tint: false },
  color: { plate: 'dark', tint: true },
  glass: { plate: 'glass', tint: false },
  glassColor: { plate: 'glass', tint: true },
  blue: { plate: 'blue', tint: false },
};
// colour of this app's own crescent-moon icon in the colour styles
const MOON_TINT = '#FFC94D';

function mix(hex, to, t) {
  const h = hex.replace('#', ''), c = [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16));
  const o = c.map(v => Math.round(v + (to - v) * t));
  return '#' + o.map(v => v.toString(16).padStart(2, '0')).join('');
}

function defs(style, tint) {
  const p = PLATES[STYLES[style].plate];
  const stops = p.stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('');
  const [r0, r1, r2, r3] = p.rim;
  // glyph: soft white, or the brand colour a little lighter at the top and deeper at the bottom
  const g0 = tint ? mix(tint, 255, 0.16) : '#ffffff', g1 = tint ? mix(tint, 0, 0.12) : '#e4e4e6';
  return `<defs>
 <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">${stops}</linearGradient>
 <radialGradient id="hl" cx="0.5" cy="0" r="0.75">
  <stop offset="0" stop-color="#ffffff" stop-opacity="${p.hl}"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
 <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff" stop-opacity="${r0}"/><stop offset="0.3" stop-color="#ffffff" stop-opacity="${r1}"/>
  <stop offset="0.85" stop-color="#ffffff" stop-opacity="${r2}"/><stop offset="1" stop-color="#ffffff" stop-opacity="${r3}"/></linearGradient>
 <linearGradient id="sn" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0.16"/><stop offset="0.48" stop-color="#ffffff" stop-opacity="0.05"/>
  <stop offset="0.5" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
 <linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${g0}"/><stop offset="1" stop-color="${g1}"/></linearGradient>
 <filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="5"/></filter>
 <filter id="gs" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="2.5" stdDeviation="3" flood-color="#000" flood-opacity="${p.sheen ? 0.38 : 0.22}"/></filter>
</defs>`;
}

function base(style, inner, tint) {
  const p = PLATES[STYLES[style].plate];
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${S}" height="${S}" viewBox="0 0 ${S} ${S}">${defs(style, tint)}
<path d="${SQ}" transform="translate(0 6)" fill="#000" fill-opacity="${p.shadow}" filter="url(#sh)"/>
<path d="${SQ}" fill="url(#bg)"/><path d="${SQ}" fill="url(#hl)"/>${p.sheen ? `<path d="${SQ}" fill="url(#sn)"/>` : ''}
<path d="${SQ}" fill="none" stroke="url(#rim)" stroke-width="${p.sheen ? 3 : 2.4}"/>${inner ? `<g filter="url(#gs)">${inner}</g>` : ''}</svg>`;
}

const CX = 128, CY = 124; // optical centre of the squircle
function siGlyph(slug, fill = 'url(#gl)') {
  const svg = fs.readFileSync(path.join(dataDir, 'si/package/icons', slug + '.svg'), 'utf8');
  const d = svg.match(/<path d="([^"]+)"/)[1];
  // size by the glyph's real bounds so wide wordmarks are not tiny and every logo has a similar visual weight
  let bb = null;
  try { bb = new Resvg(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="240" height="240"><path d="${d}"/></svg>`).innerBBox(); } catch (e) {}
  if (!bb || !(bb.width > 0) || !(bb.height > 0)) bb = { x: 0, y: 0, width: 24, height: 24 };
  const bw = bb.width, bh = bb.height, bx = bb.x, by = bb.y;   // in the 24x24 viewBox units
  const sc = Math.min(150 / bw, 116 / bh, 116 / Math.sqrt(bw * bh));
  const tx = CX - (bx + bw / 2) * sc, ty = CY - (by + bh / 2) * sc;
  return `<g transform="translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${sc.toFixed(4)})" fill="${fill}"><path d="${d}"/></g>`;
}
function msPaths(name) {
  let f = path.join(dataDir, 'ms/package/rounded', name + '-fill.svg');
  if (!fs.existsSync(f)) f = path.join(dataDir, 'ms/package/rounded', name + '.svg');
  return [...fs.readFileSync(f, 'utf8').matchAll(/<path d="([^"]+)"/g)].map(m => `<path d="${m[1]}"/>`).join('');
}
function msGlyph(name, G = 150, fill = 'url(#gl)') {
  return `<g transform="translate(${CX - G / 2} ${CY - G / 2}) scale(${G / 960}) translate(0 960)" fill="${fill}">${msPaths(name)}</g>`;
}
function monoGlyph(text, fill = 'url(#gl)') {
  const n = [...text].length;
  const fs_ = n <= 1 ? 132 : n === 2 ? 104 : n === 3 ? 80 : 62;
  const y = CY + fs_ * 0.36;
  const esc = text.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  return `<text x="${CX}" y="${y.toFixed(1)}" text-anchor="middle" font-family="Inter" font-weight="800" font-size="${fs_}" letter-spacing="${n > 2 ? -2 : -3}" fill="${fill}">${esc}</text>`;
}
function render(svg, file, size) {
  const r = new Resvg(svg, { fitTo: { mode: 'width', value: size || OUT }, font: { fontFiles: [FONT], loadSystemFonts: false, defaultFontFamily: 'Inter' } });
  fs.writeFileSync(file, r.render().asPng());
}

function main() {
  const style = styleArg || 'dark';
  if (!STYLES[style]) throw new Error('unknown style ' + style);
  const tinted = STYLES[style].tint;
  fs.mkdirSync(outDir, { recursive: true });
  const map = JSON.parse(fs.readFileSync(mapFile, 'utf8'));
  let n = 0;
  for (const g of map.glyphs) {
    const glyph = g.kind === 'si' ? siGlyph(g.ref) : g.kind === 'ms' ? msGlyph(g.ref, 150) : monoGlyph(g.ref);
    render(base(style, glyph, tinted ? g.tint : null), path.join(outDir, g.res + '.png'));
    n++;
  }
  // back-plate drawn behind apps that have no icon in the pack (<iconback>)
  render(base(style, ''), path.join(outDir, 'iconback.png'));
  // this app's own launcher icon (crescent moon) at every density, plus the adaptive foreground
  const moonTint = tinted ? MOON_TINT : null;
  for (const [dpi, px] of [['mdpi', 48], ['hdpi', 72], ['xhdpi', 96], ['xxhdpi', 144], ['xxxhdpi', 192]])
    render(base(style, msGlyph('dark_mode', 132), moonTint), path.join(outDir, '_launcher_' + dpi + '.png'), px);
  const fg = `<svg xmlns="http://www.w3.org/2000/svg" width="432" height="432" viewBox="0 0 432 432">
   <g transform="translate(150 150) scale(${132 / 960}) translate(0 960)" fill="${moonTint || '#ffffff'}">${msPaths('dark_mode')}</g></svg>`;
  render(fg, path.join(outDir, '_launcher_fg.png'), 432);
  // plate colours for the adaptive-icon background
  fs.writeFileSync(path.join(outDir, '_plate.json'), JSON.stringify(PLATES[STYLES[style].plate]));
  console.log(style + ':', 'rendered', n, 'icons + iconback + launcher icons');
}
if (require.main === module) main();
module.exports = { STYLES, PLATES };
