// Renderiza a camada de animação retemporizada pela fala.
// Uso: node render_graphics.js <video.html> <plan.json> <saida.mp4>
const {chromium} = require('playwright');
const {spawn} = require('child_process');
const fs = require('fs');
const [html, planPath, out] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(planPath));
const FPS = plan.fps, N = Math.ceil(plan.total * FPS);

function localTime(seg, t) {
  const k = seg.keys;
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (t <= k[i][0]) { const [x0, y0] = k[i - 1], [x1, y1] = k[i]; return y0 + (y1 - y0) * (t - x0) / (x1 - x0); }
  }
  return k[k.length - 1][1];
}

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1080, height: 1920}});
  await p.goto('file://' + html + '?compose');
  await p.waitForTimeout(800);
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'fast', out], {stdio: ['pipe', 'inherit', 'inherit']});
  let blank = null;
  for (let i = 0; i < N; i++) {
    const t = i / FPS;
    const seg = plan.segments.find(s => t >= s.start && t < s.end) || plan.segments[plan.segments.length - 1];
    let buf;
    if (seg.kind === 'G') {
      const lt = localTime(seg, t);
      await p.evaluate(([lt, prog]) => { seek(lt); document.getElementById('barFill').style.width = prog + '%'; }, [lt, t / plan.total * 100]);
      buf = await p.screenshot({type: 'jpeg', quality: 92});
    } else {
      if (!blank) { await p.evaluate(() => { document.body.innerHTML = '<div style="width:1080px;height:1920px;background:#000"></div>'; });
        blank = await p.screenshot({type: 'jpeg', quality: 92}); await p.goto('file://' + html + '?compose'); await p.waitForTimeout(500); }
      buf = blank;
    }
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 600 === 0) console.log(`${i}/${N}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
