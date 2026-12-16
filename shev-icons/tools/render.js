// Render dark icons: black glossy squircle + white glyph. Usage: node render.js <icons.json> <dataDir> <outDir> [size]
const fs = require('fs'), path = require('path');
const { Resvg } = require('@resvg/resvg-js');
const [,, mapFile, dataDir, outDir, sizeArg] = process.argv;
const S = 256; let OUT = parseInt(sizeArg || '192', 10);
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
const DEFS = `<defs>
 <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#2c2c30"/><stop offset="0.42" stop-color="#121214"/><stop offset="1" stop-color="#020202"/></linearGradient>
 <radialGradient id="hl" cx="0.5" cy="0" r="0.75">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0.10"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
 <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0.30"/><stop offset="0.3" stop-color="#ffffff" stop-opacity="0.05"/>
  <stop offset="0.85" stop-color="#ffffff" stop-opacity="0.03"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.14"/></linearGradient>
 <linearGradient id="gl" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e4e4e6"/></linearGradient>
 <filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="5"/></filter>
</defs>`;
function base(inner) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${S}" height="${S}" viewBox="0 0 ${S} ${S}">${DEFS}
<path d="${SQ}" transform="translate(0 6)" fill="#000" fill-opacity="0.55" filter="url(#sh)"/>
<path d="${SQ}" fill="url(#bg)"/><path d="${SQ}" fill="url(#hl)"/>
<path d="${SQ}" fill="none" stroke="url(#rim)" stroke-width="2.4"/>${inner}</svg>`;
}
const CX = 128, CY = 124; // optical centre of the squircle
function siGlyph(slug) {
  const svg = fs.readFileSync(path.join(dataDir, 'si/package/icons', slug + '.svg'), 'utf8');
  const d = svg.match(/<path d="([^"]+)"/)[1];
  // size by the glyph's real bounds so wide wordmarks are not tiny and every logo has a similar visual weight
  let bb = null;
  try { bb = new Resvg(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="240" height="240"><path d="${d}"/></svg>`).innerBBox(); } catch (e) {}
  if (!bb || !(bb.width > 0) || !(bb.height > 0)) bb = { x: 0, y: 0, width: 24, height: 24 };
  const bw = bb.width, bh = bb.height, bx = bb.x, by = bb.y;   // in the 24x24 viewBox units
  const sc = Math.min(150 / bw, 116 / bh, 116 / Math.sqrt(bw * bh));
  const tx = CX - (bx + bw / 2) * sc, ty = CY - (by + bh / 2) * sc;
  return `<g transform="translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${sc.toFixed(4)})" fill="url(#gl)"><path d="${d}"/></g>`;
}
function msGlyph(name, G = 150) {
  let f = path.join(dataDir, 'ms/package/rounded', name + '-fill.svg');
  if (!fs.existsSync(f)) f = path.join(dataDir, 'ms/package/rounded', name + '.svg');
  const svg = fs.readFileSync(f, 'utf8');
  const ds = [...svg.matchAll(/<path d="([^"]+)"/g)].map(m => `<path d="${m[1]}"/>`).join('');
  const sc = G / 960;
  return `<g transform="translate(${CX - G / 2} ${CY - G / 2}) scale(${sc}) translate(0 960)" fill="url(#gl)">${ds}</g>`;
}
function monoGlyph(text) {
  const n = [...text].length;
  const fs_ = n <= 1 ? 132 : n === 2 ? 104 : n === 3 ? 80 : 62;
  const y = CY + fs_ * 0.36;
  const esc = text.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  return `<text x="${CX}" y="${y.toFixed(1)}" text-anchor="middle" font-family="Inter" font-weight="800" font-size="${fs_}" letter-spacing="${n > 2 ? -2 : -3}" fill="url(#gl)">${esc}</text>`;
}
function render(svg, file, size) {
  const r = new Resvg(svg, { fitTo: { mode: 'width', value: size || OUT }, font: { fontFiles: [FONT], loadSystemFonts: false, defaultFontFamily: 'Inter' } });
  fs.writeFileSync(file, r.render().asPng());
}
function main() {
  fs.mkdirSync(outDir, { recursive: true });
  const map = JSON.parse(fs.readFileSync(mapFile, 'utf8'));
  let n = 0;
  for (const g of map.glyphs) {
    const inner = g.kind === 'si' ? siGlyph(g.ref) : g.kind === 'ms' ? msGlyph(g.ref) : monoGlyph(g.ref);
    render(base(inner), path.join(outDir, g.res + '.png')); n++;
  }
  // back-plate drawn behind apps that have no icon in the pack (<iconback>)
  render(base(''), path.join(outDir, 'iconback.png'));
  // this app's own launcher icon (crescent moon) at every density, plus adaptive foreground
  const moon = msGlyph('dark_mode', 132);
  for (const [dpi, px] of [['mdpi', 48], ['hdpi', 72], ['xhdpi', 96], ['xxhdpi', 144], ['xxxhdpi', 192]])
    render(base(moon), path.join(outDir, '_launcher_' + dpi + '.png'), px);
  const fg = `<svg xmlns="http://www.w3.org/2000/svg" width="432" height="432" viewBox="0 0 432 432">
   <g transform="translate(150 150) scale(${132 / 960}) translate(0 960)" fill="#ffffff">${
     [...fs.readFileSync(path.join(dataDir, 'ms/package/rounded/dark_mode-fill.svg'), 'utf8').matchAll(/<path d="([^"]+)"/g)]
       .map(m => `<path d="${m[1]}"/>`).join('')}</g></svg>`;
  render(fg, path.join(outDir, '_launcher_fg.png'), 432);
  console.log('rendered', n, 'icons + iconback + launcher icons');
}
if (require.main === module) main();
module.exports = { base, siGlyph, msGlyph, monoGlyph, render };
