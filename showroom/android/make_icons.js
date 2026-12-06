// Draws the launcher icons into res/mipmap-*/ (run once: node make_icons.js)
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const CAR='<path d="M3 18v-5l6-1.5L15.5 5h15L39 11.5l6 1.3V18h-4.2a4.6 4.6 0 0 0-9 0H16.2a4.6 4.6 0 0 0-9 0z" fill="#fff"/><circle cx="11.7" cy="18.4" r="3.3" fill="#fff"/><circle cx="36.3" cy="18.4" r="3.3" fill="#fff"/>';
// car 48x24 drawn in a 108 box: width 60, centred a bit high; a gold road line under it
const FG=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><g transform="translate(24 36) scale(1.25)">${CAR}</g><rect x="30" y="70" width="48" height="5" rx="2.5" fill="#f5c518"/></svg>`;
const LEG=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><rect x="4" y="4" width="100" height="100" rx="22" fill="#1d4f91"/><g transform="translate(20 34) scale(1.42)">${CAR}</g><rect x="28" y="74" width="52" height="6" rx="3" fill="#f5c518"/></svg>`;
const D={mdpi:1,hdpi:1.5,xhdpi:2,xxhdpi:3,xxxhdpi:4};
(async()=>{const b=await chromium.launch();const p=await b.newPage();
for(const [d,k] of Object.entries(D)){const dir=path.join(__dirname,'res','mipmap-'+d);fs.mkdirSync(dir,{recursive:true});
  for(const [name,svg,size] of [['ic_launcher_fg',FG,108],['ic_launcher',LEG,48]]){const px=Math.round(size*k);
    await p.setViewportSize({width:px,height:px});
    await p.setContent(`<html><body style="margin:0;background:transparent">${svg.replace('<svg ',`<svg width="${px}" height="${px}" `)}</body></html>`);
    await p.screenshot({path:path.join(dir,name+'.png'),omitBackground:true,clip:{x:0,y:0,width:px,height:px}});}}
await b.close();})();
