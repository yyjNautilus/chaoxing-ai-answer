# -*- coding: utf-8 -*-
"""v1.4.0：第二页（设置）界面重构 —— 只动 UI / 状态存取 / Key 测试。

需求对应：
  1. 通道简化为 单/双/三 分段选择器，未启用通道卡片隐藏，b*/c* 数据保留；
  2. Key 按平台存进 CFG.keyVault（同平台只填一次），模型/地址按 A 通道平台记忆
     CFG.modelVault；已保存 Key 不放进输入框，只用掩码提示，切平台不串显；
  3. 每张通道卡片有独立「测试」，只打当前通道的 base/model/key，并把错误分成
     Key 无效 / 模型或地址错误 / 余额不足 / 限流 / 网络异常 等简短类型；
  4. 折叠分组（答案校验 / 自动答题 / 字体识别 / 高级 / 更新），高级默认收起；
  5. 答题、翻页、视频弹题、多通道投票逻辑不动；只给 extraChannels() 加了
     channelMode 门控（单通道=0 路额外通道，双通道=只 B，三通道=B+C）。

实现方式：整体替换 buildSettings()（旧的 SCHEMA 平铺渲染器），SCHEMA 数组保留
作为字段元数据，按分组取用；事件改成在 sec-cfg 上只绑定一次的委托，避免每次
切平台重渲染都叠加监听器。apply(text) 幂等。
"""

import re

MARK = "v1.4.0 设置页重构"

# ---- DEFAULTS：新增三个存储位（插在 dsThink 那行后面）----
DEFAULTS_RE = r"(    dsThink: 'off',[^\n]*\n)"
DEFAULTS_ADD = """    // ---- v1.4.0 通道模式 + 按平台 Key/模型保险库 ----
    channelMode: '1',         // 1=单通道 2=A+B 双通道 3=A+B+C 三通道；隐藏通道的 b*/c* 配置保留不删
    keyVault: {},             // {平台id: 该平台 Key}，同一平台 A/B/C 只填一次
    modelVault: {},           // {平台id: {model, baseUrl}}，A 通道按平台记住上次模型/地址
"""

# ---- 多通道门控：模式决定额外启用 B/C 哪几路 ----
EXTRA_OLD = """  function extraChannels() {
    return [extraChannel('b'), extraChannel('c')].filter(Boolean);
  }
"""

EXTRA_NEW = """  function extraChannels() {
    // v1.4.0：channelMode 门控。1=单通道（无额外路）；2=A+B；3=A+B+C。
    // 被模式隐藏的通道只是不参与答题，其配置仍保留在 CFG 里。
    let mode = String(CFG.channelMode || '');
    if (mode !== '1' && mode !== '2' && mode !== '3') mode = CFG.multiChannel ? '3' : '1';
    if (mode === '1') return [];
    const list = [extraChannel('b')];
    if (mode === '3') list.push(extraChannel('c'));
    return list.filter(Boolean);
  }
"""

# ---- 新的设置页：保险库 + 错误分类 + 通道卡片 + 折叠分组 + 一次性事件委托 ----
NEW_JS = r"""  /* ======================================================================
   * v1.4.0 设置页重构（通道模式 / 平台 Key 保险库 / 每通道独立测试 / 折叠分组）
   * 注意：本区块只负责界面、CFG 存取与连通性测试；答题、翻页、视频弹题、
   *       多通道投票仍走原来的 askBatch / answerAll 逻辑。
   * ==================================================================== */
  const UI_OPEN_GROUPS = { conn: true, check: true, answer: true, font: false, adv: false, update: false };
  const CHAN_DEFS = [
    { pre: 'a', name: '通道 A · 主通道', allowEmpty: false },
    { pre: 'b', name: '通道 B · 并行投票', allowEmpty: true },
    { pre: 'c', name: '通道 C · 并行投票', allowEmpty: true },
  ];

  function maskKey(k) {
    const s = String(k || '');
    if (!s) return '';
    if (s.length <= 8) return '*'.repeat(s.length);
    return s.slice(0, 3) + '*'.repeat(Math.min(20, s.length - 7)) + s.slice(-4);
  }
  function keyVault() {
    if (!CFG.keyVault || typeof CFG.keyVault !== 'object') CFG.keyVault = {};
    return CFG.keyVault;
  }
  function modelVault() {
    if (!CFG.modelVault || typeof CFG.modelVault !== 'object') CFG.modelVault = {};
    return CFG.modelVault;
  }
  function vaultKey(pid) { return pid ? String(keyVault()[pid] || '') : ''; }
  function syncChannelKeys() {
    // 答题层仍读 CFG.apiKey / bApiKey / cApiKey，这里按「通道当前平台」把保险库的 Key 同步过去。
    // 平台为空（B/C 选了「不启用」）时不动旧字段，避免把历史自定义 Key 抹掉。
    if (CFG.provider) CFG.apiKey = vaultKey(CFG.provider);
    if (CFG.bProvider) CFG.bApiKey = vaultKey(CFG.bProvider);
    if (CFG.cProvider) CFG.cApiKey = vaultKey(CFG.cProvider);
  }
  function setVaultKey(pid, k) {
    if (!pid) return;
    const v = keyVault();
    const s = String(k == null ? '' : k).trim();
    if (s) v[pid] = s; else delete v[pid];
    syncChannelKeys();
    saveCfg();
  }
  function migrateKeyVault() {
    keyVault(); modelVault();
    // 老版本 Key 是按通道平铺存的：第一次打开新面板时，按各通道平台收进保险库。
    const seed = (pid, k) => {
      const s = String(k || '').trim();
      if (pid && s && !keyVault()[pid]) keyVault()[pid] = s;
    };
    seed(CFG.provider, CFG.apiKey);
    seed(CFG.bProvider, CFG.bApiKey);
    seed(CFG.cProvider, CFG.cApiKey);
    // channelMode 有默认值 '1'，旧版迁移必须用一次性标记，否则 multiChannel=true 的老用户会被默认值盖住
    if (!CFG.uiV140Migrated) {
      CFG.channelMode = CFG.multiChannel === true ? '3' : '1';
      CFG.uiV140Migrated = true;
    } else if (CFG.channelMode !== '1' && CFG.channelMode !== '2' && CFG.channelMode !== '3') {
      CFG.channelMode = '1';
    }
    CFG.multiChannel = CFG.channelMode !== '1'; // 兼容旧答题逻辑里的总开关判断
    syncChannelKeys();
    saveCfg(); // 落盘迁移标记/模式/回填的通道 Key
  }
  function saveModelProfileA() {
    if (!CFG.provider) return;
    const p = PROVIDER_BY_ID[CFG.provider];
    modelVault()[CFG.provider] = {
      model: CFG.model || '',
      baseUrl: CFG.baseUrl || (p && p.base) || '', // 空地址时把预设地址记进档案，避免切走再切回丢失
    };
  }
  function restoreModelProfileA(pid) {
    const p = PROVIDER_BY_ID[pid];
    const prof = modelVault()[pid];
    if (prof && prof.model) {
      CFG.model = prof.model;
      CFG.baseUrl = prof.baseUrl || (p && p.base) || CFG.baseUrl || '';
      return;
    }
    if (p) {
      if (p.base) CFG.baseUrl = p.base;
      const list = p.models || [];
      if (list.length && list.indexOf(CFG.model) === -1) CFG.model = list[0];
    }
  }
  function chanCtx(pre) {
    const pKey = pre ? pre + 'Provider' : 'provider';
    const bKey = pre ? pre + 'BaseUrl' : 'baseUrl';
    const mKey = pre ? pre + 'Model' : 'model';
    const kKey = pre ? pre + 'ApiKey' : 'apiKey';
    const pid = CFG[pKey] || '';
    const p = pid ? PROVIDER_BY_ID[pid] : null;
    const base = String(CFG[bKey] || (p && p.base) || '').trim();
    const model = String(CFG[mKey] || '').trim();
    const savedKey = pid ? vaultKey(pid) : String(CFG[kKey] || '').trim();
    const localNoKey = !!(p && (p.id === 'ollama' || p.id === 'lmstudio')) || /127\.0\.0\.1|localhost/.test(base);
    const ready = !!(base && model && (savedKey || localNoKey));
    return { pKey, bKey, mKey, kKey, pid, p, base, model, savedKey, localNoKey, ready };
  }
  function sanitizeErr(s) {
    return String(s == null ? '' : s)
      .replace(/sk-[A-Za-z0-9_\-]{6,}/g, 'sk-***')
      .replace(/Bearer\s+[A-Za-z0-9._\-]{8,}/gi, 'Bearer ***')
      .replace(/\s+/g, ' ')
      .slice(0, 160);
  }
  function classifyTestError(status, text, netErr) {
    if (netErr) {
      const msg = String((netErr && netErr.message) || netErr || '');
      if (/超时|timeout/i.test(msg)) return { cls: 'err', text: '请求超时：地址不通或模型响应太慢，可换更快的模型/地址再试' };
      return { cls: 'err', text: '网络异常：连不上接口（检查地址、本机网络；本地模型还要允许跨域）' };
    }
    let data = null;
    try { data = JSON.parse(text || '{}'); } catch (e) { data = null; }
    const rawMsg = data && data.error && (data.error.message || data.error.type || data.error.code);
    const msg = sanitizeErr(rawMsg);
    const low = (msg + ' ' + ((data && data.error && data.error.code) || '')).toLowerCase();
    if (status === 401 || status === 403) return { cls: 'err', text: 'API Key 无效或无权限（HTTP ' + status + '），请检查该平台 Key' };
    if (status === 402 || /balance|insufficient|quota|arrears|欠费|余额|额度|billing|payment/.test(low))
      return { cls: 'err', text: '账户余额或额度不足（HTTP ' + status + '）' + (msg ? '：' + msg : '') };
    if (status === 404 || (status === 400 && /model|deployment|模型|not[ _-]?exist|not found|不存在|invalid.*model/.test(low)))
      return { cls: 'err', text: '模型名称或接口地址错误（HTTP ' + status + '）' + (msg ? '：' + msg : '') };
    if (status === 429) return { cls: 'err', text: '请求过于频繁或被限流（429），稍后再试' };
    if (status >= 500) return { cls: 'err', text: '平台服务端异常（HTTP ' + status + '），稍后再试' };
    return { cls: 'err', text: '测试失败（HTTP ' + status + '）' + (msg ? '：' + msg : '') };
  }
  // 只测指定通道：draftKey 是输入框里刚敲、还没来得及落库的新 Key（优先于已保存 Key）。
  async function testChannel(pre, draftKey) {
    const ctx = chanCtx(pre);
    const key = String(draftKey || '').trim() || ctx.savedKey;
    if (!ctx.base) return { cls: 'err', text: '请先填写接口地址' };
    if (!ctx.model) return { cls: 'err', text: '请先填写模型名称' };
    if (!key && !ctx.localNoKey) return { cls: 'err', text: '请先填写该平台的 API Key' };
    const headers = { 'Content-Type': 'application/json' };
    if (key) headers.Authorization = 'Bearer ' + key;
    let res;
    try {
      res = await gmRequest({
        method: 'POST',
        url: ctx.base.replace(/\/+$/, '') + '/chat/completions',
        headers: headers,
        data: JSON.stringify({
          model: ctx.model,
          messages: [{ role: 'user', content: 'ping' }],
          max_tokens: 8,
          stream: false,
        }),
        timeout: 30000,
      });
    } catch (e) {
      return classifyTestError(0, '', e);
    }
    if (res.status >= 200 && res.status < 300) {
      let shaped = false;
      try {
        const d = JSON.parse(res.responseText || '{}');
        shaped = !!(d && d.choices && d.choices[0]);
      } catch (e) { shaped = false; }
      return shaped
        ? { cls: 'ok', text: '连接成功：' + (ctx.p ? ctx.p.label : '当前平台') + ' / ' + ctx.model + ' 应答正常' }
        : { cls: 'err', text: '已连通，但返回格式不像 OpenAI 兼容接口（缺少 choices）' };
    }
    return classifyTestError(res.status, res.responseText, null);
  }

  const UI_CSS = `
.seg { display:flex; gap:4px; padding:3px; background:#0a1017; border:1px solid rgba(255,255,255,.09); border-radius:10px; }
.seg button { flex:1; border:0; background:transparent; color:#8fa4b8; padding:7px 0; border-radius:8px; cursor:pointer; font-size:12px; }
.seg button.on { background:rgba(94,234,212,.16); color:#5eead4; font-weight:700; }
.chcard { border:1px solid rgba(255,255,255,.09); border-radius:12px; padding:10px; margin:10px 0; background:rgba(255,255,255,.025); }
.chcard[hidden] { display:none; }
.chhead { display:flex; align-items:center; gap:8px; font-weight:700; font-size:12px; margin-bottom:8px; color:#d7e6ef; }
.dot { width:8px; height:8px; border-radius:50%; background:#64748b; flex:0 0 auto; }
.dot.ok { background:#34d399; box-shadow:0 0 6px rgba(52,211,153,.7); }
.dot.warn { background:#fbbf24; }
.keyrow { display:flex; gap:6px; align-items:center; }
.keyrow input { flex:1; min-width:0; }
.keyrow .btn { width:auto; margin:0; padding:7px 10px; white-space:nowrap; }
.masktip { font-size:10.5px; color:#7dd3a0; margin:4px 0 0; word-break:break-all; }
.tres { font-size:11px; line-height:1.55; margin-top:6px; min-height:14px; word-break:break-all; }
.tres.ok { color:#4ade80; } .tres.err { color:#f87171; } .tres.wait { color:#9fb2c4; }
details.grp { border:1px solid rgba(255,255,255,.08); border-radius:12px; margin:10px 0; background:rgba(255,255,255,.02); }
details.grp > summary { cursor:pointer; padding:10px 12px; font-weight:700; font-size:12px; color:#cfe3dd; list-style:none; user-select:none; }
details.grp > summary::-webkit-details-marker { display:none; }
details.grp > summary:after { content:'▸'; float:right; color:#6f8398; }
details.grp[open] > summary:after { content:'▾'; }
.grpbody { padding:2px 12px 12px; }
.modehint { font-size:11px; color:#6f8398; line-height:1.6; margin:6px 0 0; }
`;

  function fieldHTML(f) {
    if (!f) return '';
    if (f.type === 'switch') {
      return `<div class="row"><span class="k">${esc(f.label)}</span>
        <label class="switch"><input type="checkbox" data-k="${f.k}" ${CFG[f.k] ? 'checked' : ''}><span></span></label></div>`;
    }
    if (f.type === 'select') {
      return `<div class="field"><label>${esc(f.label)}</label>
        <select data-k="${f.k}">${f.options.map((o) => `<option value="${esc(o)}" ${String(CFG[f.k]) === String(o) ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select></div>`;
    }
    if (f.type === 'provider') {
      const cur = CFG[f.k];
      const p = cur ? PROVIDER_BY_ID[cur] : null;
      return `<div class="field"><label>${esc(f.label)}</label>
        <select data-k="${f.k}">${f.allowEmpty ? '<option value="">（不启用）</option>' : ''}${PROVIDERS.map((x) => `<option value="${x.id}" ${cur === x.id ? 'selected' : ''}>${esc(x.label)}</option>`).join('')}</select>
        ${p && p.note ? `<div class="tip" style="margin:4px 0 0">${esc(p.note)}</div>` : ''}</div>`;
    }
    if (f.type === 'model') {
      const provId = f.providerKey ? CFG[f.providerKey] : CFG.provider;
      const cands = modelSuggestions(provId);
      const dl = 'dl-' + f.k;
      return `<div class="field"><label>${esc(f.label)}</label>
        <input type="text" data-k="${f.k}" list="${dl}" value="${esc(CFG[f.k] || '')}" placeholder="${esc(f.ph || '')}" autocomplete="off">
        <datalist id="${dl}">${cands.map((m) => `<option value="${esc(m)}"></option>`).join('')}</datalist></div>`;
    }
    if (f.type === 'range') {
      return `<div class="field"><label>${esc(f.label)} <b id="rv-${f.k}" style="color:#5eead4">${CFG[f.k]}</b></label>
        <input type="range" data-k="${f.k}" min="${f.min}" max="${f.max}" step="${f.step}" value="${CFG[f.k]}"></div>`;
    }
    if (f.type === 'number') {
      return `<div class="field"><label>${esc(f.label)}</label>
        <input type="number" data-k="${f.k}" min="${f.min}" max="${f.max}" value="${CFG[f.k]}"></div>`;
    }
    return `<div class="field"><label>${esc(f.label)}</label>
      <input type="${f.type}" data-k="${f.k}" value="${esc(CFG[f.k] == null ? '' : CFG[f.k])}" placeholder="${esc(f.ph || '')}" autocomplete="off"></div>`;
  }

  function channelCardHTML(d) {
    const pre = d.pre === 'a' ? '' : d.pre; // 存储前缀：A 是 ''（provider/model/...），B/C 是 b/c
    const ctx = chanCtx(pre);
    const mode = String(CFG.channelMode || '1');
    const visible = d.pre === 'a' ? true : (d.pre === 'b' ? mode !== '1' : mode === '3');
    const dl = 'dl-model-' + d.pre;
    const opts = (d.allowEmpty ? '<option value="">（不启用）</option>' : '') +
      PROVIDERS.map((x) => `<option value="${x.id}" ${ctx.pid === x.id ? 'selected' : ''}>${esc(x.label)}</option>`).join('');
    const cands = modelSuggestions(ctx.pid);
    const keyPh = ctx.savedKey
      ? '已保存 ' + maskKey(ctx.savedKey) + '（留空=不修改，输入新值=覆盖）'
      : (ctx.localNoKey ? '本地服务可留空' : 'sk-xxxxxxxx');
    return `<div class="chcard" data-chcard="${d.pre}"${visible ? '' : ' hidden'}>
      <div class="chhead"><span class="dot ${ctx.ready ? 'ok' : 'warn'}"></span>${esc(d.name)}
        <span class="badge">${ctx.ready ? '已填全' : '待配置'}</span></div>
      <div class="field"><label>平台</label><select data-k="${ctx.pKey}">${opts}</select></div>
      <div class="field"><label>API Key${ctx.pid ? '（该平台只填一次，各通道共用）' : ''}</label>
        <div class="keyrow">
          <input type="password" data-keyinput="${d.pre}" autocomplete="off" placeholder="${esc(keyPh)}">
          ${ctx.savedKey ? `<button type="button" class="btn ghost" data-act="clear-key" data-ch="${d.pre}">清除</button>` : ''}
        </div>
        ${ctx.savedKey ? `<div class="masktip">已保存：${esc(maskKey(ctx.savedKey))}（输入新值即覆盖，留空保存不变）</div>` : ''}
      </div>
      <div class="field"><label>接口地址</label>
        <input type="text" data-k="${ctx.bKey}" value="${esc(ctx.base)}" placeholder="https://api.example.com/v1" autocomplete="off"></div>
      <div class="field"><label>模型名称</label>
        <input type="text" data-k="${ctx.mKey}" list="${dl}" value="${esc(ctx.model)}" placeholder="模型名（可手填/选候选）" autocomplete="off">
        <datalist id="${dl}">${cands.map((m) => `<option value="${esc(m)}"></option>`).join('')}</datalist></div>
      <button type="button" class="btn" data-act="test" data-ch="${d.pre}">测试该通道</button>
      <div class="tres" data-testres="${d.pre}"></div>
    </div>`;
  }

  function buildSettings(root) {
    migrateKeyVault();
    const box = root.getElementById('sec-cfg');
    const fmap = {};
    SCHEMA.forEach((f) => { fmap[f.k] = f; });
    const field = (k) => (fmap[k] ? fieldHTML(fmap[k]) : '');
    const GROUPS = [
      { id: 'check', title: '答案校验 / 置信度', keys: ['dualCheck', 'dualConflictFill', 'verifyModel', 'confThreshold'] },
      { id: 'answer', title: '自动答题 / 翻页 / 提交', keys: ['autoAnswer', 'skipAnswered', 'autoNextPage', 'autoSubmitWork', 'autoSubmitExam', 'blockSubmitOnUnknown', 'videoQuiz', 'humanPacing'] },
      { id: 'font', title: '字体解密与题干识别', keys: ['decryptFont', 'decryptScope', 'fontPlaceholder', 'skipIllegible'] },
      { id: 'adv', title: '高级参数（JSON / 思考模式 / 批量 / 界面）', keys: ['jsonMode', 'dsThink', 'batchSize', 'showPills'] },
      { id: 'update', title: '更新与维护', keys: ['autoUpdate', 'updateRepo', 'ghToken'] },
    ];
    const managed = new Set([
      'provider', 'apiKey', 'baseUrl', 'model', 'jsonMode', 'dsThink', 'multiChannel',
      'bProvider', 'bBaseUrl', 'bApiKey', 'bModel',
      'cProvider', 'cBaseUrl', 'cApiKey', 'cModel',
    ]);
    const used = new Set();
    GROUPS.forEach((g) => g.keys.forEach((k) => used.add(k)));
    const leftover = SCHEMA.map((f) => f.k).filter((k) => !used.has(k) && !managed.has(k));
    if (leftover.length) {
      GROUPS.push({ id: 'other', title: '其他设置', keys: leftover });
      UI_OPEN_GROUPS.other = false;
    }
    const mode = String(CFG.channelMode || '1');
    const modeName = mode === '1' ? '单通道' : (mode === '2' ? '双通道 A+B' : '三通道 A+B+C');
    const groupHTML = (g) => `<details class="grp" data-grp="${g.id}"${UI_OPEN_GROUPS[g.id] ? ' open' : ''}>
      <summary>${esc(g.title)}</summary><div class="grpbody">${g.keys.map(field).join('')}</div></details>`;

    box.innerHTML = `<style>${UI_CSS}</style>
      <details class="grp" data-grp="conn" open>
        <summary>答题通道 · 当前 ${esc(modeName)}</summary>
        <div class="grpbody">
          <div class="field"><label>通道模式（切换不会删除已填的 B/C 配置）</label>
            <div class="seg">
              ${[['1', '单通道'], ['2', '双通道'], ['3', '三通道']].map(([v, t]) =>
                `<button type="button" data-act="mode" data-mode="${v}" class="${mode === v ? 'on' : ''}">${t}</button>`).join('')}
            </div>
            <div class="modehint">单通道只用 A；双通道为 A+B 并行投票；三通道为 A+B+C，多数采纳、平票按主模型答案。未启用通道的配置自动隐藏但保留。</div>
          </div>
          ${CHAN_DEFS.map(channelCardHTML).join('')}
        </div>
      </details>
      ${GROUPS.map(groupHTML).join('')}
      <div class="grpbody" style="padding-top:0">
        <button type="button" class="btn ghost" data-act="check-update">检查脚本更新</button>
        <button type="button" class="btn ghost" data-act="font-atlas" style="margin-top:8px">导出字形对照图（补字体表用）</button>
      </div>
      <div class="tip">Key、模型与配置只存在本机篡改猴存储；同一平台的 Key 只需填写一次，A/B/C 与校验都从保险库读取。测试请求只发一句 ping，不会改动任何答题配置。</div>`;

    // 事件只在容器上委托一次（容器 sec-cfg 不随重渲染重建），避免监听器叠加。
    if (box.__cxaV140Bound) return;
    box.__cxaV140Bound = true;

    const flushKeyDrafts = () => {
      CHAN_DEFS.forEach((d) => {
        const inp = box.querySelector('[data-keyinput="' + d.pre + '"]');
        if (inp && inp.value.trim()) {
          const ctx = chanCtx(d.pre === 'a' ? '' : d.pre);
          if (ctx.pid) setVaultKey(ctx.pid, inp.value);
        }
      });
    };
    const setTestRes = (ch, cls, text) => {
      const el = box.querySelector('[data-testres="' + ch + '"]');
      if (!el) return;
      el.className = 'tres ' + (cls || '');
      el.textContent = text || '';
    };

    box.addEventListener('click', async (e) => {
      const sum = e.target.closest && e.target.closest('details.grp > summary');
      if (sum) {
        const det = sum.parentElement;
        setTimeout(() => { UI_OPEN_GROUPS[det.dataset.grp] = det.open; }, 0);
        return;
      }
      const btn = e.target.closest && e.target.closest('[data-act]');
      if (!btn || !box.contains(btn)) return;
      const act = btn.dataset.act;

      if (act === 'mode') {
        flushKeyDrafts();
        const m = btn.dataset.mode;
        CFG.channelMode = m;
        CFG.multiChannel = m !== '1';
        saveCfg();
        box.querySelectorAll('[data-act="mode"]').forEach((x) => x.classList.toggle('on', x === btn));
        box.querySelectorAll('[data-chcard]').forEach((card) => {
          const ch = card.dataset.chcard;
          card.hidden = !(ch === 'a' || (ch === 'b' && m !== '1') || (ch === 'c' && m === '3'));
        });
        log('通道模式切换为：' + (m === '1' ? '单通道' : m === '2' ? '双通道 A+B' : '三通道 A+B+C') +
          '（隐藏通道配置已保留）', 'info');
        updateStatus();
        return;
      }

      if (act === 'clear-key') {
        const ch = btn.dataset.ch;
        const ctx = chanCtx(ch === 'a' ? '' : ch);
        if (ctx.pid) {
          setVaultKey(ctx.pid, '');
          log('已清除平台 ' + providerLabel(ctx.pid) + ' 的已保存 Key', 'info');
        }
        buildSettings(UI.root);
        return;
      }

      if (act === 'test') {
        const ch = btn.dataset.ch;
        const inp = box.querySelector('[data-keyinput="' + ch + '"]');
        const draft = inp ? inp.value : '';
        btn.disabled = true;
        const oldText = btn.textContent;
        btn.textContent = '测试中…';
        setTestRes(ch, 'wait', '正在请求该通道当前平台 / 模型…');
        try {
          const r = await testChannel(ch === 'a' ? '' : ch, draft);
          setTestRes(ch, r.cls, r.text);
          if (r.cls === 'ok') {
            log('通道 ' + ch.toUpperCase() + ' 测试成功：' + r.text, 'ok');
            if (draft.trim()) {
              const ctx = chanCtx(ch === 'a' ? '' : ch);
              if (ctx.pid) setVaultKey(ctx.pid, draft);
              setTimeout(() => buildSettings(UI.root), 1200); // 落库后刷新成掩码态
            }
          } else {
            log('通道 ' + ch.toUpperCase() + ' 测试失败：' + r.text, 'error');
          }
        } catch (err) {
          setTestRes(ch, 'err', '测试异常：' + sanitizeErr(err && err.message || err));
        } finally {
          btn.disabled = false;
          btn.textContent = oldText;
        }
        return;
      }

      if (act === 'check-update') {
        btn.textContent = '检查中…';
        try { await checkUpdate(true); } catch (err) { log('更新检查异常：' + (err && err.message || err), 'warn'); }
        setTimeout(() => { btn.textContent = '检查脚本更新'; }, 2200);
        return;
      }

      if (act === 'font-atlas') {
        btn.textContent = '正在扫描当前页字形…';
        try { await decryptDocument(document, true); } catch (err) { /* ignore */ }
        try { exportFontAtlas(); } catch (err) { /* ignore */ }
        setTimeout(() => { btn.textContent = '导出字形对照图（补字体表用）'; }, 1500);
      }
    });

    box.addEventListener('input', (e) => {
      const keyInp = e.target.closest && e.target.closest('[data-keyinput]');
      if (keyInp) {
        // 输入过程中不落库、不改保险库：未保存的草稿直接留在输入框 DOM 里，
        // 切换平台/模式前由 flushKeyDrafts() 读取，失焦或测试成功时才保存。
        const ch = keyInp.dataset.keyinput;
        const res = box.querySelector('[data-testres="' + ch + '"]');
        if (res) { res.className = 'tres'; res.textContent = ''; }
        return;
      }
      const el = e.target.closest && e.target.closest('[data-k]');
      if (!el) return;
      // 文本/下拉/勾选统一交给 change，避免 input 先改了 CFG.provider，
      // 导致 change 里「记住旧平台模型」时把旧配置存到新平台 id 下。
      if (el.type === 'range' || el.type === 'number') {
        CFG[el.dataset.k] = Number(el.value);
        const lab = UI.root.getElementById('rv-' + el.dataset.k);
        if (lab) lab.textContent = el.value;
      }
    });

    box.addEventListener('change', (e) => {
      const keyInp = e.target.closest && e.target.closest('[data-keyinput]');
      if (keyInp) {
        const ch = keyInp.dataset.keyinput;
        const ctx = chanCtx(ch === 'a' ? '' : ch);
        // 留空 = 不修改已保存 Key；要删除请点「清除」。
        if (ctx.pid && keyInp.value.trim()) setVaultKey(ctx.pid, keyInp.value);
        buildSettings(UI.root); // 失焦后回到掩码态
        return;
      }
      const el = e.target.closest && e.target.closest('[data-k]');
      if (!el) return;
      const k = el.dataset.k;
      let v;
      if (el.type === 'checkbox') v = el.checked;
      else if (el.type === 'range' || el.type === 'number') v = Number(el.value);
      else v = el.value;

      if (k === 'provider' || k === 'bProvider' || k === 'cProvider') {
        flushKeyDrafts();
        const pref = k === 'provider' ? '' : k.slice(0, 1);
        if (k === 'provider') {
          saveModelProfileA();
          CFG.provider = String(v);
          restoreModelProfileA(String(v));
          syncChannelKeys();
          saveCfg();
        } else {
          applyProviderPreset(String(v), pref); // B/C：地址与首选模型跟随平台
          syncChannelKeys();
          saveCfg();
        }
        buildSettings(UI.root);
        updateStatus();
        const baseK = pref ? pref + 'BaseUrl' : 'baseUrl';
        const modelK = pref ? pref + 'Model' : 'model';
        log((pref ? '通道 ' + pref.toUpperCase() : '主通道') + ' 切换平台：' + providerLabel(String(v)) +
          '，地址 ' + (CFG[baseK] || '（空）') + '，模型 ' + (CFG[modelK] || '（空）') +
          (v ? '，Key ' + (vaultKey(String(v)) ? '已按保险库带出' : '未保存（需填写）') : ''), 'info');
        return;
      }

      CFG[k] = v;
      saveCfg();
      if (k === 'showPills') { try { mountPauseBtn(); } catch (err) { /* ignore */ } }
      if (el.type === 'range') {
        const lab = UI.root.getElementById('rv-' + k);
        if (lab) lab.textContent = v;
      }
      updateStatus();
    });
  }

"""


def _replace_between(text, start_marker, end_marker, replacement, tag):
    i = text.find(start_marker)
    if i < 0:
        raise SystemExit("[补丁失败] %s：找不到起始锚点" % tag)
    j = text.find(end_marker, i)
    if j < 0:
        raise SystemExit("[补丁失败] %s：找不到结束锚点" % tag)
    return text[:i] + replacement + text[j:]


def apply(text):
    if MARK in text:
        return text

    # 1. DEFAULTS
    new_text, n = re.subn(DEFAULTS_RE, lambda m: m.group(1) + DEFAULTS_ADD, text, count=1)
    if n != 1:
        raise SystemExit("[补丁失败] defaults 锚点命中 %d 次" % n)
    text = new_text

    # 2. extraChannels 门控
    if text.count(EXTRA_OLD) != 1:
        raise SystemExit("[补丁失败] extraChannels 锚点命中 %d 次" % text.count(EXTRA_OLD))
    text = text.replace(EXTRA_OLD, EXTRA_NEW, 1)

    # 3. 整体替换 buildSettings（到 renderQuestions 之前）
    text = _replace_between(
        text,
        "  function buildSettings(root) {",
        "  function renderQuestions() {",
        NEW_JS,
        "buildSettings",
    )

    # 4. 版本号
    if text.count("// @version      1.3.4") != 1:
        raise SystemExit("[补丁失败] 版本锚点异常")
    text = text.replace("// @version      1.3.4", "// @version      1.4.0", 1)
    if text.count("const FALLBACK_VERSION = '1.3.4';") != 1:
        raise SystemExit("[补丁失败] 兜底版本锚点异常")
    text = text.replace("const FALLBACK_VERSION = '1.3.4';",
                        "const FALLBACK_VERSION = '1.4.0';", 1)

    # 标记（放在 UI 区块注释里，幂等判断用）
    text = text.replace("v1.4.0 设置页重构（通道模式",
                        MARK + "：通道模式", 1)
    return text


if __name__ == "__main__":
    import io
    import os
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "学习通答题-精简版.user.js")
    with io.open(path, "r", encoding="utf-8") as f:
        src = f.read()
    out = apply(src)
    if out == src:
        print("nothing to do（已是 v1.4.0）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
