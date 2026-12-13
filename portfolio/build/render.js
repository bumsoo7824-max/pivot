// usage: node render.js <portfolio_dir> <dpr>
const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
(async () => {
  const dir = process.argv[2]; const dpr = Number(process.argv[3] || 1);
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: dpr });
  await ctx.route(/cdn\.jsdelivr\.net/, r => r.abort());
  const p = await ctx.newPage();
  await p.goto('file://' + path.join(dir, 'portfolio.html'), { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  const fontsOk = await p.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + f.weight));
  console.log('fonts loaded:', fontsOk.length);
  // overflow check: any element extending beyond its .page box
  const issues = await p.evaluate(() => {
    const out = [];
    document.querySelectorAll('.page').forEach((pg, i) => {
      const pr = pg.getBoundingClientRect();
      pg.querySelectorAll('*').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width === 0) return;
        if (r.right > pr.right + 1 || r.bottom > pr.bottom + 1 || r.left < pr.left - 1) out.push(`p${i + 1} ${el.tagName}.${el.className} r=${Math.round(r.right - pr.left)} b=${Math.round(r.bottom - pr.top)}`);
        if (el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).overflow === 'hidden' && !el.classList.contains('page')) out.push(`p${i + 1} clipped ${el.className}`);
      });
    });
    return out.slice(0, 40);
  });
  console.log('issues:', issues.length); issues.forEach(x => console.log('  ', x));
  const pngDir = path.join(dir, 'preview'); fs.mkdirSync(pngDir, { recursive: true });
  const pages = await p.$$('.page');
  for (let i = 0; i < pages.length; i++) await pages[i].screenshot({ path: path.join(pngDir, `page-${String(i + 1).padStart(2, '0')}.png`) });
  await p.emulateMedia({ media: 'print' });
  await p.pdf({ path: path.join(dir, 'portfolio.pdf'), width: '1920px', height: '1080px', printBackground: true, pageRanges: '' });
  await b.close();
})();
