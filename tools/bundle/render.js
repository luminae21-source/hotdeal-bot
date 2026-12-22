// node render.js <html> <jpg> (cwd = tools/card: @playwright/test). 글자가 칸을 넘으면 글씨만 줄이고, 사진이 하나라도 안 열리면 실패.
const {chromium} = require(process.cwd() + '/node_modules/@playwright/test');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1080, height: 1350}});
  await p.goto('file://' + process.argv[2], {waitUntil: 'load'});
  await p.evaluate(async () => {
    await document.fonts.ready;
    if ([...document.images].some(i => !i.naturalWidth)) throw new Error('사진 안 열림');
    const fit = (e, w) => { for (let s = parseFloat(getComputedStyle(e).fontSize); s > 20 && e.scrollWidth > w; s -= 2) e.style.fontSize = s + 'px'; };
    const h = document.querySelector('h1'); h.style.width = 'max-content'; for (let s = 98; s > 40 && h.offsetWidth > 690; s -= 2) h.style.fontSize = s + 'px';
    document.querySelectorAll('.u').forEach(e => fit(e, e.clientWidth));
    document.querySelectorAll('.b,.c').forEach(c => { const w = c.querySelector('.w'), k = c.querySelector('.k'); for (let s = 40; s > 24 && w.offsetWidth + k.offsetWidth > 425; s -= 2) w.style.fontSize = s + 'px'; });
  });
  await p.screenshot({path: process.argv[3], type: 'jpeg', quality: 90});
  await b.close();
})().catch(e => { console.error(String(e)); process.exit(1); });
