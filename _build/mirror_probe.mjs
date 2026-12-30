// 多镜像可用性实测：给「所有人都能用」的安装地址挑主备
// 用法：node _build/mirror_probe.mjs
const FILE = encodeURIComponent('学习通答题-精简版.user.js');
const RAW = `https://raw.githubusercontent.com/yyjNautilus/chaoxing-ai-answer/main/${FILE}`;
const JSD = `https://cdn.jsdelivr.net/gh/yyjNautilus/chaoxing-ai-answer@main/${FILE}`;
const PREFS = [
  ['直连 raw', ''],
  ['ghproxy.net', 'https://ghproxy.net/'],
  ['gh-proxy.com', 'https://gh-proxy.com/'],
  ['ghfast.top', 'https://ghfast.top/'],
  ['gitmirror', 'https://hub.gitmirror.com/'],
  ['gh.llkk.cc', 'https://gh.llkk.cc/'],
  ['ghp.ci', 'https://ghp.ci/'],
];
const CAND = PREFS.map(([n, p]) => [n, p ? p.replace(/\/+$/, '') + '/' + RAW : RAW]);
CAND.push(['jsDelivr', JSD]);

for (const [name, url] of CAND) {
  const t = Date.now();
  try {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 25000);
    const r = await fetch(url, { headers: { Range: 'bytes=0-0' }, signal: ctl.signal });
    clearTimeout(timer);
    const cr = r.headers.get('content-range') || '';
    const m = /bytes\s+\d+-\d+\/(\d+)/i.exec(cr);
    const total = m ? Number(m[1]) : Number(r.headers.get('content-length') || 0);
    let ok = null;
    if (r.status === 200) {
      const tx = await r.text();
      ok = tx.slice(0, 400).includes('==UserScript==');
    } else { try { await r.arrayBuffer(); } catch (e) {} }
    console.log(`${name.padEnd(12)} status=${r.status} ranged=${r.status === 206} total=${total} head=${ok} ${Date.now() - t}ms`);
  } catch (e) {
    console.log(`${name.padEnd(12)} 失败 ${Date.now() - t}ms ${e.name}: ${e.message}`);
  }
}
