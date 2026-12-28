
  /* ======================================================================
   * 10. UI（运行 / 设置 / 日志）
   *   面板放左下角，避开 OCS 网课助手右下角的主窗口。
   * ==================================================================== */
  const UI = { root: null, host: null, tab: 'status' };

  const CSS = `
:host { all: initial; }
* { box-sizing: border-box; }
.wrap { position: fixed; left: 18px; bottom: 96px; z-index: 2147483647;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, "Microsoft YaHei", sans-serif; }
.fab { width: 52px; height: 52px; border-radius: 16px; cursor: pointer; user-select: none;
  background: linear-gradient(145deg, #22c1a5 0%, #0e9ec2 100%); color: #fff; font-size: 16px;
  display: flex; align-items: center; justify-content: center; font-weight: 800;
  box-shadow: 0 12px 28px rgba(8,145,178,.36), 0 0 0 1px rgba(255,255,255,.16) inset; }
.fab:hover { transform: translateY(-2px) scale(1.03); }
.panel { position: absolute; left: 0; bottom: 64px; width: min(340px, calc(100vw - 24px));
  max-height: min(76vh, 700px); background: linear-gradient(160deg, #111d2b 0%, #0c1520 70%);
  color: #dbe6f0; border: 1px solid rgba(148,233,224,.18); border-radius: 18px; overflow: hidden;
  display: flex; flex-direction: column; font-size: 13px; box-shadow: 0 24px 70px rgba(0,0,0,.58); }
.panel.hidden { display: none; }
.head { display: flex; align-items: center; gap: 8px; padding: 12px 14px; cursor: move; user-select: none;
  background: linear-gradient(120deg, #0f766e, #0e7490 58%, #11779a); }
.head .title { font-weight: 750; font-size: 14px; flex: 1; }
.head .ver { font-size: 10px; opacity: .75; padding: 1px 6px; border-radius: 20px; background: rgba(255,255,255,.14); }
.head button { background: none; border: 0; color: #e6f6f5; font-size: 18px; cursor: pointer; padding: 0 2px; opacity: .8; }
.tabs { display: flex; gap: 4px; padding: 8px 12px 0; background: #0b131c; }
.tabs button { flex: 1; padding: 7px 0; border: 0; background: transparent; color: #7f95a8;
  font-size: 12px; cursor: pointer; border-radius: 8px 8px 0 0; }
.tabs button.on { color: #5eead4; background: rgba(94,234,212,.08); font-weight: 600; }
.body { padding: 12px; overflow: auto; }
.sec { display: none; }
.sec.on { display: block; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 0; border-bottom: 1px dashed rgba(255,255,255,.07); }
.row .k { color: #9fb2c4; font-size: 12px; }
.row .v { color: #e8f6f4; font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums; }
.btn { width: 100%; padding: 10px; margin-top: 8px; border: 1px solid rgba(94,234,212,.35);
  background: rgba(94,234,212,.1); color: #5eead4; border-radius: 10px; cursor: pointer;
  font-size: 12px; font-weight: 600; }
.btn:hover { background: rgba(94,234,212,.2); }
.btn.ghost { border-color: rgba(255,255,255,.12); background: rgba(255,255,255,.04); color: #c6d4e0; }
.btn.danger { border-color: rgba(248,113,113,.35); background: rgba(248,113,113,.1); color: #fca5a5; }
.field { margin-bottom: 10px; }
.field label { display: block; font-size: 11px; color: #8fa4b8; margin-bottom: 4px; }
.field input[type=text], .field input[type=password], .field input[type=number], .field select {
  width: 100%; padding: 7px 9px; border-radius: 8px; border: 1px solid rgba(255,255,255,.1);
  background: #0a1017; color: #dbe6f0; font-size: 12px; outline: none; }
.field input:focus, .field select:focus { border-color: rgba(94,234,212,.5); }
.field input[type=range] { width: 100%; accent-color: #2dd4bf; }
.switch { position: relative; width: 38px; height: 21px; flex: 0 0 auto; }
.switch input { opacity: 0; width: 0; height: 0; }
.switch span { position: absolute; inset: 0; background: #24313f; border-radius: 20px; cursor: pointer; }
.switch span:before { content: ""; position: absolute; width: 15px; height: 15px; left: 3px; top: 3px;
  background: #8ba0b4; border-radius: 50%; transition: .18s; }
.switch input:checked + span { background: rgba(45,212,191,.35); }
.switch input:checked + span:before { transform: translateX(17px); background: #2dd4bf; }
.logbox { height: 210px; overflow: auto; font-size: 11px; line-height: 1.7;
  background: #080d13; border-radius: 8px; padding: 8px; border: 1px solid rgba(255,255,255,.06); }
.logbox div { word-break: break-all; }
.logbox .t { color: #56697a; margin-right: 6px; }
.logbox .info { color: #a9bccd; }
.logbox .ok { color: #4ade80; }
.logbox .warn { color: #fbbf24; }
.logbox .error { color: #f87171; }
.qlist { display: grid; gap: 6px; }
.qitem { padding: 7px 9px; border-radius: 8px; background: rgba(255,255,255,.03);
  border: 1px solid rgba(255,255,255,.05); font-size: 11px; line-height: 1.6; }
.qitem .qs { color: #a9bccd; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.qitem .qa { color: #5eead4; margin-top: 3px; }
.qitem .qa.ok { color: #7dd3a0; }
.qitem .qa.bad { color: #f0a45c; }
.tip { font-size: 11px; color: #6f8398; line-height: 1.7; margin-top: 8px; }
.badge { display: inline-block; padding: 0 6px; border-radius: 20px; font-size: 10px;
  background: rgba(94,234,212,.14); color: #5eead4; margin-left: 6px; }
@media (max-width: 480px) { .wrap { left: 12px; bottom: 76px; } }
`;

  function fmtTime(ts) {
    const d = new Date(ts);
    return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2) + ':' + ('0' + d.getSeconds()).slice(-2);
  }

  // 把指令广播给子 iframe（题目常被塞在 iframe 里）
  /* 把指令发给所有层级的子 frame。
   * 超星的测验页经常套两层以上 iframe，只发给「直接子窗口」会在中间夹一层
   * 没装脚本的空 frame 时断链，表现就是「点了按钮没反应」。这里递归遍历
   * DOM 里所有 iframe 的 contentWindow（跨域也能 postMessage），返回发出的条数。 */
  function cxaSend(kind, extra) {
    const msg = Object.assign({ __cxa: 1, kind: kind }, extra || {});
    let sent = 0;
    const walk = (doc, depth) => {
      if (!doc || depth > 4) return;
      let frames = [];
      try { frames = Array.from(doc.querySelectorAll('iframe')); } catch (e) { return; }
      frames.forEach((f) => {
        let w = null;
        try { w = f.contentWindow; } catch (e) { w = null; }
        if (!w) return;
        try { w.postMessage(msg, '*'); sent++; } catch (e) { /* ignore */ }
        try { walk(w.document, depth + 1); } catch (e) { /* 跨域：拿不到 document，交给对方自己转发 */ }
      });
    };
    walk(document, 0);
    return sent;
  }

  function buildUI() {
    if (!IS_TOP || UI.host) return;
    $$('#cxa-host').forEach((oldHost) => oldHost.remove());
    const host = document.createElement('div');
    host.id = 'cxa-host';
    (document.body || document.documentElement).appendChild(host);
    const root = host.attachShadow({ mode: 'open' });
    UI.host = host;
    UI.root = root;

    root.innerHTML = `
<style>${CSS}</style>
<div class="wrap">
  <div class="panel" id="panel">
    <div class="head" id="head">
      <span class="title">学习通 AI 答题</span>
      <span class="ver">v${VERSION}</span>
      <button id="btn-min" title="收起">–</button>
    </div>
    <div class="tabs">
      <button data-tab="status" class="on">运行</button>
      <button data-tab="cfg">设置</button>
      <button data-tab="log">日志</button>
    </div>
    <div class="body">
      <div class="sec on" id="sec-status">
        <div class="row"><span class="k">页面</span><span class="v" id="st-page">-</span></div>
        <div class="row"><span class="k">本页题目</span><span class="v" id="st-q">0</span></div>
        <div class="row"><span class="k">已填入 / 未答</span><span class="v" id="st-fill">0 / 0</span></div>
        <div class="row"><span class="k">AI 调用 / 缓存命中</span><span class="v" id="st-ai">0 / 0</span></div>
        <div class="row"><span class="k">下一页</span><span class="v" id="st-next">-</span></div>
        <button class="btn" id="btn-answer">AI 回答本页题目</button>
        <button class="btn ghost" id="btn-submit">手动提交</button>
        <button class="btn danger" id="btn-pause">⏸ 全部暂停</button>
        <div class="tip" id="q-head" style="display:none">本页题目</div>
        <div class="qlist" id="qlist"></div>
      </div>
      <div class="sec" id="sec-cfg"></div>
      <div class="sec" id="sec-log"><div class="logbox" id="logbox"></div></div>
    </div>
  </div>
  <div class="fab" id="fab">答</div>
</div>`;

    /* 绑定监听器全部包在 try/catch 里：一旦某处抛错，就在标题上直接显示原因，
     * 而不是"面板画出来了但点哪儿都没反应"这种静默失败。 */
    try {
    const panel = root.getElementById('panel');
    const fab = root.getElementById('fab');
    // 拖动过之后紧跟着的那次 click 要吞掉，否则「拖一下」会顺手把面板最小化 / 切走
    let justDragged = false;
    let dragTimer = 0;
    root.getElementById('btn-min').addEventListener('click', () => {
      if (justDragged) return;
      panel.classList.add('hidden');
      log('面板已最小化（点悬浮球「答」可恢复）', 'info');
    });
    fab.addEventListener('click', () => {
      if (justDragged) return;
      panel.classList.toggle('hidden');
    });

    root.querySelectorAll('.tabs button').forEach((b) => {
      b.addEventListener('click', () => {
        UI.tab = b.dataset.tab;
        root.querySelectorAll('.tabs button').forEach((x) => x.classList.toggle('on', x === b));
        root.querySelectorAll('.sec').forEach((s) => s.classList.toggle('on', s.id === 'sec-' + UI.tab));
      });
    });

    const btnAnswer = root.getElementById('btn-answer');
    const btnSubmit = root.getElementById('btn-submit');

    btnAnswer.addEventListener('click', () => {
      if (justDragged) return;
      const n = document.querySelectorAll('.TiMu, .questionLi, [qid]').length;
      log('手动答题指令已收到：本页识别到 ' + n + ' 题', 'info');
      const sent = cxaSend('answer');
      if (n === 0) {
        log(sent
          ? ('本页顶层没有题目，已把答题指令转给 ' + sent + ' 个子页面，由那边扫描并作答（日志会汇总到这里）')
          : '本页顶层没有题目，也没找到可下达指令的子页面；如果题目确实在子页面，请刷新一次页面再试', 'warn');
      }
      runAnswerFlow(true);
    });

    btnSubmit.addEventListener('click', () => {
      if (justDragged) return;
      /* 提交前的安全检查：本层必须有题、且每道题在页面上都已有答案。
       * 否则一律拒绝——包括"题目其实在子页面、本层 0 题"的情况，
       * 绝不把一页空白直接交上去（v1.2.1 的教训）。 */
      let qs = [];
      try { qs = collectQuestions(document); } catch (e) { qs = []; }
      if (!qs.length) {
        const sent = cxaSend('submit');
        log(sent
          ? ('本层没有题目，拒绝在本层提交（题目应在子页面）；已把提交指令转给 ' + sent + ' 个子页面，由它们各自检查后再提交')
          : '本层没有题目，也没找到子页面，拒绝提交', 'warn');
        return;
      }
      const un = qs.filter((q) => !qHasAnswerInDom(q));
      if (un.length) {
        log('本层还有 ' + un.length + '/' + qs.length + ' 题没有答案，拒绝提交（避免交白卷）', 'warn');
        return;
      }
      if (submitWork()) {
        log('已触发提交（本页提交按钮）', 'ok');
        void confirmSubmitDialog();
        cxaSend('submit');
      } else {
        log('本层题目已全部作答，但没找到提交按钮（可能在子页面）', 'warn');
      }
    });
    const pauseBtnInPanel = root.getElementById('btn-pause');
    if (pauseBtnInPanel) pauseBtnInPanel.addEventListener('click', () => setPaused(!SCRIPT_PAUSED));

    // 悬浮组件可拖动：标题栏 + 悬浮球都能拖；点在按钮/输入框上不触发拖动
    (function drag() {
      const wrap = root.querySelector('.wrap');
      const handles = [root.getElementById('head'), fab].filter(Boolean);
      handles.forEach((handle) => {
        let sx = 0, sy = 0, ox = 0, oy = 0, moving = false, moved = false;
        handle.addEventListener('pointerdown', (e) => {
          if (e.pointerType === 'mouse' && e.button !== 0) return;
          if (e.target && e.target.closest && e.target.closest('button, a, input, select, textarea, label')) return;
          const r = wrap.getBoundingClientRect();
          wrap.style.left = r.left + 'px';
          wrap.style.bottom = 'auto';
          wrap.style.top = r.top + 'px';
          sx = e.clientX; sy = e.clientY; ox = r.left; oy = r.top;
          moving = true; moved = false;
          try { handle.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
        });
        handle.addEventListener('pointermove', (e) => {
          if (!moving) return;
          const dx = e.clientX - sx;
          const dy = e.clientY - sy;
          if (!moved && Math.abs(dx) + Math.abs(dy) < 4) return; // 4px 死区，防手抖误拖
          moved = true;
          wrap.style.left = clamp(ox + dx, 4, innerWidth - 80) + 'px';
          wrap.style.top = clamp(oy + dy, 4, innerHeight - 60) + 'px';
        });
        const end = () => {
          moving = false;
          if (moved) {
            justDragged = true;
            clearTimeout(dragTimer);
            dragTimer = setTimeout(() => { justDragged = false; }, 350);
          }
        };
        handle.addEventListener('pointerup', end);
        handle.addEventListener('pointercancel', end);
      });
    })();

    buildSettings(root);
    } catch (e) {
      const t = root.querySelector('.title');
      if (t) t.textContent = 'UI错误: ' + String(e && e.message || e).slice(0, 36);
      try { log('界面初始化失败（按钮点不动的原因）：' + (e && e.message || e), 'error'); } catch (e2) { /* ignore */ }
    }


    logSinks.push((entry) => appendLogLine(root, entry));
    state.logs.forEach((entry) => appendLogLine(root, entry));
  }

  function appendLogLine(root, entry) {
    const box = root.getElementById('logbox');
    if (!box) return;
    const div = document.createElement('div');
    div.className = entry.type || 'info';
    div.innerHTML = '<span class="t">' + fmtTime(entry.t) + '</span>' + esc(entry.msg);
    box.appendChild(div);
    while (box.childNodes.length > LOG_MAX) box.removeChild(box.firstChild);
    box.scrollTop = box.scrollHeight;
  }

  const SCHEMA = [
    { k: 'apiKey', label: 'DeepSeek API Key', type: 'password', ph: 'sk-xxxxxxxx' },
    { k: 'baseUrl', label: '接口地址', type: 'text', ph: 'https://api.deepseek.com/v1' },
    { k: 'model', label: '主模型', type: 'select', options: ['deepseek-chat', 'deepseek-reasoner'] },
    { k: 'dualCheck', label: '双模型校验（只留空冲突题）', type: 'switch' },
    { k: 'dualConflictFill', label: '冲突时按主模型答案填入（关掉=冲突留空）', type: 'switch' },
    { k: 'verifyModel', label: '校验模型', type: 'select', options: ['deepseek-reasoner', 'deepseek-chat'] },
    { k: 'confThreshold', label: '最低置信度（低于则最多重答 5 次取众数）', type: 'range', min: 0.3, max: 0.9, step: 0.05 },
    { k: 'batchSize', label: '每次请求题目数', type: 'number', min: 1, max: 8 },
    { k: 'autoAnswer', label: '看到题目就自动作答', type: 'switch' },
    { k: 'skipAnswered', label: '跳过已作答的题', type: 'switch' },
    { k: 'blockSubmitOnUnknown', label: '有题识别失败时禁止自动提交', type: 'switch' },
    { k: 'decryptFont', label: '尝试解密切题干字体', type: 'switch' },
    { k: 'autoNextPage', label: '题目页有「下一页」就先翻页', type: 'switch' },
    { k: 'autoSubmitWork', label: '作业 / 章节测验自动提交', type: 'switch' },
    { k: 'autoSubmitExam', label: '考试自动提交（慎用）', type: 'switch' },
    { k: 'humanPacing', label: '拟人节奏（随机停顿）', type: 'switch' },
    { k: 'showPills', label: '显示浮动按钮（面板 / 暂停）', type: 'switch' },
  ];

  function buildSettings(root) {
    const box = root.getElementById('sec-cfg');
    box.innerHTML = SCHEMA.map((f) => {
      if (f.type === 'switch') {
        return `<div class="row"><span class="k">${esc(f.label)}</span>
          <label class="switch"><input type="checkbox" data-k="${f.k}" ${CFG[f.k] ? 'checked' : ''}><span></span></label></div>`;
      }
      if (f.type === 'select') {
        return `<div class="field"><label>${esc(f.label)}</label>
          <select data-k="${f.k}">${f.options.map((o) => `<option value="${o}" ${CFG[f.k] === o ? 'selected' : ''}>${o}</option>`).join('')}</select></div>`;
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
        <input type="${f.type}" data-k="${f.k}" value="${esc(CFG[f.k])}" placeholder="${esc(f.ph || '')}"></div>`;
    }).join('') + `<button class="btn" id="btn-test" style="margin-top:10px">测试 API 连接</button>
      <div class="tip">API Key 只存在本机的油猴存储里。双模型校验用同一个 Key 分别请求主模型和校验模型：校验模型漏答不会作废主模型结果，只有两边答案冲突、或置信度低于阈值时才留空。本脚本只答题，不会去动视频和章节翻页。</div>`;

    const tester = box.querySelector('#btn-test');
    if (tester) {
      tester.addEventListener('click', async () => {
        if (!CFG.apiKey) { log('请先填写 API Key', 'warn'); return; }
        tester.textContent = '测试中…';
        try {
          const r = await callDeepSeek([{ role: 'user', content: '只回复两个字：可用' }], { maxTokens: 16, temperature: 0 });
          log('API 连接正常：' + String(r).replace(/\s+/g, ' ').slice(0, 40), 'ok');
          tester.textContent = '连接正常';
        } catch (e) {
          log('API 连接失败：' + e.message, 'error');
          tester.textContent = '连接失败（见日志）';
        }
        setTimeout(() => { tester.textContent = '测试 API 连接'; }, 3500);
      });
    }

    const handler = (e) => {
      const el = e.target.closest('[data-k]');
      if (!el) return;
      const k = el.dataset.k;
      let v;
      if (el.type === 'checkbox') v = el.checked;
      else if (el.type === 'range' || el.type === 'number') v = Number(el.value);
      else v = el.value;
      CFG[k] = v;
      saveCfg();
      if (k === 'showPills') { try { mountPauseBtn(); } catch (err) { /* ignore */ } }
      if (el.type === 'range') {
        const lab = root.getElementById('rv-' + k);
        if (lab) lab.textContent = v;
      }
      updateStatus();
    };
    box.addEventListener('input', handler);
    box.addEventListener('change', handler);
  }

  function renderQuestions() {
    if (!UI.root) return;
    const list = UI.root.getElementById('qlist');
    const head = UI.root.getElementById('q-head');
    if (!list) return;
    const qs = state.questions;
    head.style.display = qs.length ? 'block' : 'none';
    head.textContent = '本页题目（' + qs.length + '）';
    list.innerHTML = qs.map((q) => {
      // 答案优先看内存；内存没答上但页面里确实已勾选/已填，就按页面实际状态显示，
      // 避免「明明填好了却显示待作答」
      let ans;
      let cls = 'qa';
      if (q.answer && q.answer.length) {
        ans = q.answer.join(' / ');
      } else if (qHasAnswerInDom(q)) {
        ans = '已作答（页面已确认）';
        cls = 'qa ok';
      } else if (q.type === 'unknown') {
        ans = '识别失败：选项/题干解析不到，需人工处理';
        cls = 'qa bad';
      } else {
        ans = q.ok ? '已作答' : '待作答';
      }
      return `<div class="qitem">
        <div class="qs">${esc((q.stem || '(无题干)').slice(0, 90))}<span class="badge">${q.type === 'unknown' ? '识别失败' : (TYPE_LABEL[q.type] || q.type)}</span></div>
        <div class="${cls}">${esc(String(ans).slice(0, 120))}</div>
      </div>`;
    }).join('');
  }

  function updateStatus() {
    if (!UI.root) return;
    const set = (id, v) => { const el = UI.root.getElementById(id); if (el) el.textContent = v; };
    let page = '其他页面';
    if (/work\/view|workDetail|examDetail|selectWorkQuestionYiPiYue/.test(location.href)) page = '已提交（详情页）';
    else if (isExamPage()) page = '考试';
    else if (document.querySelector('.questionLi')) page = '作业';
    else if (document.querySelector('.TiMu')) page = '章节测验';
    else if (document.querySelector('[qid]')) page = '测验';
    set('st-page', page);
    const total = state.questions.length;
    const answered = state.questions.filter((q) => qHasAnswerInDom(q)).length;
    const unknown = state.questions.filter((q) => q.type === 'unknown').length;
    set('st-q', total + ' 题' + (unknown ? '（识别失败 ' + unknown + '）' : ''));
    set('st-fill', answered + ' / ' + (total - answered));
    set('st-ai', state.stats.asked + ' / ' + state.stats.cacheHit);
    const nb = findNextPageBtn();
    set('st-next', nb ? '有（答完自动翻）' : '无（答完提交）');
    // 本页 0 题但页面里有子页面时，明确提示题目不在这一层
    if (!total) {
      let frames = 0;
      try { frames = document.querySelectorAll('iframe').length; } catch (e) { frames = 0; }
      if (frames) {
        let childQ = 0;
        try {
          Array.from(document.querySelectorAll('iframe')).forEach((f) => {
            try {
              const d = f.contentDocument;
              if (d) childQ += d.querySelectorAll('.TiMu, .questionLi, [qid]').length;
            } catch (e) { /* 跨域 */ }
          });
        } catch (e) { /* ignore */ }
        set('st-page', page + ' · 本层 ' + frames + ' 个子页面' + (childQ ? ('（其中 ' + childQ + ' 题）') : ''));
      }
    }
  }
