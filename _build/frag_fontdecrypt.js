  /* ---------- v1.2.7 字体解密核心 ----------
   * 老版这里是 decryptDocument 里一个全局布尔 decryptTried：整个页面生命周期
   * 只解一次字体。超星每个章节/每个题目 iframe 都会重新下发字体子集文件，
   * 换页后字体变了却不再解密 → 后面所有题干都是乱码，模型只能瞎猜，
   * 这是"准确率低"的主因。下面按字体文件指纹缓存、按元素实际 font-family 匹配。
   */
  const fontJobs = new Map();   // 字体 base64 指纹 -> { key, font, family, cache }
  const fontStats = { hit: 0, total: 0, occHit: 0, occTotal: 0, miss: [], all: [], fonts: 0, ratio: -1 };
  let fontSigApplied = '';

  function collectFontFaces(styleText) {
    const faces = [];
    const txt = String(styleText || '');
    const blocks = txt.match(/@font-face\s*\{[^}]*\}/gi) || [];
    blocks.forEach((b) => {
      const fam = (b.match(/font-family\s*:\s*['"]?([^;'"}\s]+)/i) || [])[1] || '';
      const b64 = (b.match(/base64,([A-Za-z0-9+/=\s]+)/i) || [])[1] || '';
      const clean = b64.replace(/\s/g, '');
      if (clean.length > 200) faces.push({ family: fam, b64: clean });
    });
    if (!faces.length) {
      const b64 = (txt.match(/base64,([A-Za-z0-9+/=\s]+)/i) || [])[1] || '';
      const clean = b64.replace(/\s/g, '');
      if (clean.length > 200) faces.push({ family: '', b64: clean });
    }
    return faces;
  }

  function getFontJob(face) {
    const key = md5Hex(face.b64).slice(0, 16);
    const old = fontJobs.get(key);
    if (old) {
      if (!old.family && face.family) old.family = face.family;
      return old;
    }
    try {
      const font = ttfParse(base64ToBuf(face.b64));
      const job = { key, font, family: face.family || '', cache: new Map() };
      fontJobs.set(key, job);
      return job;
    } catch (e) {
      log('加密字体解析失败（' + e.message + '），该字体按未识别处理', 'warn');
      return null;
    }
  }

  function glyphToChar(job, table, ch) {
    const cp = ch.codePointAt(0);
    if (cp < 0x20) return null;
    if (job.cache.has(cp)) return job.cache.get(cp);
    let full = '';
    let out = null;
    try {
      const gid = job.font.codeToGlyph(cp);
      if (gid) {
        const path = ttfGlyphPath(job.font, gid, 0);
        if (path.cmds.length) {
          full = md5Hex(JSON.stringify(path));
          let v = table[full];                       // 完整 32 位：表里有一半条目是这个键
          if (v === undefined) v = table[full.slice(24)];  // 退回后 8 位（老键）
          if (v !== undefined) out = String.fromCodePoint(Number(v));
        }
      }
    } catch (e) { out = null; }
    job.cache.set(cp, out ? { ch: out, md5: full } : null);
    return out ? { ch: out, md5: full } : null;
  }

  function pickFontJob(el, jobs) {
    if (!jobs.length) return null;
    if (jobs.length === 1 && el.classList && el.classList.contains('font-cxsecret')) return jobs[0];
    let fam = '';
    try { fam = String(getComputedStyle(el).fontFamily || ''); } catch (e) { fam = ''; }
    if (!fam) return null;
    for (let i = 0; i < jobs.length; i++) {
      if (jobs[i].family && fam.indexOf(jobs[i].family) >= 0) return jobs[i];
    }
    return null;
  }

  function legibilityOf(el) {
    let n = el;
    for (let i = 0; i < 8 && n; i++) {
      const v = n.getAttribute && n.getAttribute('data-cxa-leg');
      if (v) {
        const p = String(v).split('/');
        const h = Number(p[0]);
        const t = Number(p[1]);
        if (t > 0) return h / t;
      }
      n = n.parentElement;
    }
    return null;
  }

  function cxaStamp() {
    const d = new Date();
    const p = (x) => String(x).padStart(2, '0');
    return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '_' + p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
  }

  function cxaDownload(blobOrText, name, mime) {
    try {
      const blob = blobOrText instanceof Blob ? blobOrText : new Blob([blobOrText], { type: mime || 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = name;
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      setTimeout(() => { try { a.remove(); URL.revokeObjectURL(url); } catch (e) { /* ignore */ } }, 8000);
      return true;
    } catch (e) {
      log('文件下载失败：' + e.message, 'error');
      return false;
    }
  }

  /* 导出当前页所有加密字形的对照图 + JSON。
   * 图里用页面自己的字体绘制每个码位（显示的就是真实字形），人工或视觉模型
   * 一眼就能读出"这个字形其实是哪个字"，再回填进指纹表即可。 */
  function exportFontAtlas() {
    const items = fontStats.all || [];
    if (!items.length) {
      log('还没有可导出的字形：先在当前题目页跑一次答题（或点「AI 回答本页题目」），再点这个按钮', 'warn');
      return;
    }
    const cols = 8;
    const cw = 128;
    const ch = 156;
    const rows = Math.ceil(items.length / cols);
    const cv = document.createElement('canvas');
    cv.width = cols * cw;
    cv.height = rows * ch + 64;
    const ctx = cv.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = '#111';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    ctx.font = 'bold 20px "Microsoft YaHei", sans-serif';
    ctx.fillText('学习通加密字形对照表  共 ' + items.length + ' 个字形  ' + new Date().toLocaleString(), 16, 30);
    ctx.font = '15px "Microsoft YaHei", sans-serif';
    ctx.fillStyle = '#666';
    ctx.fillText('大号=页面字体渲染的真实字形；下方：编号 / 码位 / 脚本解出的结果（红色=未命中）', 16, 52);

    items.forEach((it, i) => {
      const x = (i % cols) * cw;
      const y = Math.floor(i / cols) * ch + 64;
      ctx.strokeStyle = '#e2e2e2';
      ctx.strokeRect(x + 2, y + 2, cw - 4, ch - 4);
      const fam = it.family ? '"' + it.family.replace(/"/g, '') + '", sans-serif' : 'sans-serif';
      ctx.fillStyle = '#111';
      ctx.font = '72px ' + fam;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      try { ctx.fillText(String.fromCodePoint(it.cp), x + cw / 2, y + 66); } catch (e) { /* ignore */ }
      ctx.textAlign = 'left';
      ctx.textBaseline = 'alphabetic';
      ctx.font = '14px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#777';
      ctx.fillText('#' + (i + 1) + '  U+' + it.cp.toString(16).toUpperCase().padStart(4, '0'), x + 8, y + 118);
      ctx.fillStyle = it.result ? '#0a8f5b' : '#d0312d';
      ctx.fillText(it.result ? ('解出：' + it.result) : '未命中', x + 8, y + 140);
    });

    const stamp = cxaStamp();
    const done = cv.toBlob((blob) => {
      if (!blob) { log('对照图生成失败（canvas 导出异常）', 'error'); return; }
      cxaDownload(blob, '学习通字形对照_' + stamp + '.png', 'image/png');
      log('已导出字形对照图（' + items.length + ' 个字形）。把它连同同名 json 发给 AI 助手，可生成补充指纹表', 'ok');
    }, 'image/png');
    if (done === false) log('对照图导出异常', 'warn');

    const data = {
      url: location.href,
      at: new Date().toISOString(),
      fonts: fontStats.fonts,
      ratio: fontStats.ratio,
      items: items.map((it) => ({
        ch: it.ch,
        cp: it.cp,
        md5: it.md5,
        md5tail: it.md5 ? it.md5.slice(24) : '',
        result: it.result || '',
      })),
    };
    cxaDownload(JSON.stringify(data, null, 2), '学习通字形对照_' + stamp + '.json', 'application/json');
  }

  async function decryptDocument(doc, force) {
    const root = doc || document;
    if (!CFG.decryptFont) return;
    decryptFailed = false;

    const secretEls = $$('.font-cxsecret', root);
    const boxes = $$('.TiMu, .questionLi, .qtDetail, .ans-videoquiz, .answerCon, .mark_item', root);
    if (!secretEls.length && !boxes.length) return;

    const faces = [];
    $$('style', root).forEach((s) => {
      const txt = s.textContent || '';
      if (!/base64,/.test(txt)) return;
      if (!/font-cxsecret/.test(txt) && !secretEls.length) return;
      collectFontFaces(txt).forEach((f) => faces.push(f));
    });
    if (!faces.length) return;

    const jobs = faces.map(getFontJob).filter(Boolean);
    if (!jobs.length) { decryptFailed = true; return; }

    const table = await loadFontTable();
    if (!table) {
      decryptFailed = true;
      log('内嵌字体表加载失败：题目会按「识别失败」处理，不会拿乱码硬答', 'warn');
      return;
    }

    const sig = jobs.map((j) => j.key).join('|') + '#' + secretEls.length + '/' + boxes.length;
    if (!force && sig === fontSigApplied) return;
    fontSigApplied = sig;

    fontStats.fonts = jobs.length;
    fontStats.hit = 0;
    fontStats.total = 0;
    fontStats.occHit = 0;
    fontStats.occTotal = 0;
    fontStats.miss = [];
    fontStats.all = [];

    const seenStat = new Set();
    let changed = 0;

    const handleLeaf = (el) => {
      let job = null;
      if (el.classList && el.classList.contains('font-cxsecret')) job = jobs[0];
      if (!job) job = pickFontJob(el, jobs);
      if (!job) return;
      const doneKey = el.getAttribute && el.getAttribute('data-cxa-dec');
      if (doneKey === job.key) return;

      let occTotal = 0;
      let occHit = 0;
      let touched = false;

      const walk = (node) => {
        if (node.nodeType === 3) {
          const raw = node.nodeValue || '';
          if (!raw) return;
          let out = '';
          for (const ch of Array.from(raw)) {
            const cp = ch.codePointAt(0);
            if (cp < 0x20) { out += ch; continue; }
            let gid = 0;
            let res = null;
            let full = '';
            try { gid = job.font.codeToGlyph(cp); } catch (e) { gid = 0; }
            if (!gid) { out += ch; continue; }   // 字体里没有这个码位：这字不是该字体渲染的，保持原样
            occTotal++;
            try {
              const path = ttfGlyphPath(job.font, gid, 0);
              if (path.cmds.length) {
                full = md5Hex(JSON.stringify(path));
                let v = table[full];
                if (v === undefined) v = table[full.slice(24)];
                if (v !== undefined) res = String.fromCodePoint(Number(v));
              }
            } catch (e) { res = null; }
            if (res) {
              occHit++;
              if (res !== ch) { out += res; touched = true; } else out += ch;
            } else {
              out += CFG.fontPlaceholder ? '□' : ch;
              if (CFG.fontPlaceholder && ch !== '□') touched = true;
            }
            const sk = job.key + ':' + cp;
            if (!seenStat.has(sk)) {
              seenStat.add(sk);
              fontStats.total++;
              if (res) fontStats.hit++;
              const item = {
                ch, cp, gid, md5: full, family: job.family, key: job.key, result: res || '',
              };
              fontStats.all.push(item);
              if (!res) fontStats.miss.push(item);
            }
          }
          if (out !== raw && out !== node.nodeValue) { node.nodeValue = out; }
        } else if (node.nodeType === 1 && node.tagName !== 'SCRIPT' && node.tagName !== 'STYLE') {
          Array.from(node.childNodes).forEach(walk);
        }
      };

      walk(el);
      try { el.setAttribute('data-cxa-dec', job.key); } catch (e) { /* ignore */ }
      if (occTotal > 0) {
        fontStats.occTotal += occTotal;
        fontStats.occHit += occHit;
        try { el.setAttribute('data-cxa-leg', occHit + '/' + occTotal); } catch (e) { /* ignore */ }
        if (touched) changed++;
        if (el.classList) el.classList.remove('font-cxsecret');
      }
    };

    // 只取"叶子文本元素"：自身直接含文本、且没有子元素含文本，
    // 保证每个文本节点只被处理一次，不会父元素解密后子元素再解一遍变错字。
    const targetSet = new Set();
    const pushLeaf = (el) => {
      if (!el || !el.children) {
        if (el && el.nodeType === 1) targetSet.add(el);
        return;
      }
      let hasChildText = false;
      for (const c of Array.from(el.children)) {
        if (String(c.textContent || '').trim()) { hasChildText = true; break; }
      }
      if (hasChildText) return;
      let hasOwnText = false;
      for (const n of Array.from(el.childNodes)) {
        if (n.nodeType === 3 && String(n.nodeValue || '').trim()) { hasOwnText = true; break; }
      }
      if (hasOwnText) targetSet.add(el);
    };

    secretEls.forEach(pushLeaf);
    if (CFG.decryptScope !== 'class') {
      boxes.forEach((box) => {
        pushLeaf(box);
        $$('*', box).forEach(pushLeaf);
      });
    }

    targetSet.forEach(handleLeaf);

    // 把叶子的可读率汇总到题目容器上，供 runAnswerFlow 判断
    boxes.forEach((box) => {
      let h = 0;
      let t = 0;
      $$('[data-cxa-leg]', box).forEach((n) => {
        const p = String(n.getAttribute('data-cxa-leg') || '0/0').split('/');
        h += Number(p[0]) || 0;
        t += Number(p[1]) || 0;
      });
      if (t > 0) {
        try { box.setAttribute('data-cxa-leg', h + '/' + t); } catch (e) { /* ignore */ }
      }
    });

    fontStats.ratio = fontStats.occTotal ? fontStats.occHit / fontStats.occTotal : -1;
    const pct = fontStats.ratio >= 0 ? Math.round(fontStats.ratio * 100) : 0;
    if (fontStats.total > 0) {
      if (fontStats.ratio >= 0.9) {
        log('字体解密：' + fontStats.hit + '/' + fontStats.total + ' 个字形、' +
          fontStats.occHit + '/' + fontStats.occTotal + ' 次出现（' + pct + '%）' +
          (fontStats.fonts > 1 ? '，' + fontStats.fonts + ' 个字体' : ''), 'ok');
      } else {
        log('字体解密不完整：' + fontStats.hit + '/' + fontStats.total + ' 个字形、' +
          fontStats.occHit + '/' + fontStats.occTotal + ' 次出现（' + pct + '%）；' +
          '少 ' + fontStats.miss.length + ' 个字形。设置页点「导出字形对照图」发给 AI 助手可补表', 'warn');
      }
      if (fontStats.ratio < 0.5) decryptFailed = true;
    }
  }
