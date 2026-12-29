// 离线冒烟测试：用 jsdom 伪造超星作业页面，验证精简版脚本的主路径
// 用法：node _build/smoke_test.js
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const SCRIPT = fs.readFileSync(path.join(__dirname, '..', '学习通答题-精简版.user.js'), 'utf-8');

const ANSWERS = [
  { id: 0, answer: ['B'], confidence: 0.99 },
  { id: 1, answer: ['A', 'C'], confidence: 0.97 },
];

const Q1 = `<div class="TiMu"><div class="fontLabel">1.（单选题）下列哪个是质数？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 4</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 7</span></label></div>
  </div>`;
const Q2 = `<div class="TiMu"><div class="fontLabel">2.（多选题）下列哪些是偶数？</div>
    <div class="before-after"><label><input type="checkbox" name="a2"><span class="fl after">A. 2</span></label></div>
    <div class="before-after"><label><input type="checkbox" name="a2"><span class="fl after">B. 3</span></label></div>
    <div class="before-after"><label><input type="checkbox" name="a2"><span class="fl after">C. 4</span></label></div>
  </div>`;

function buildDom(bodyHtml, href, cfg) {
  const dom = new JSDOM(`<!DOCTYPE html><html><body>${bodyHtml}</body></html>`, {
    url: href, runScripts: 'outside-only', pretendToBeVisual: true,
  });
  const w = dom.window;

  // jsdom 没有布局：伪造尺寸，让脚本里的 visible() 判定为可见
  Object.defineProperty(w.HTMLElement.prototype, 'offsetParent', {
    get() { return this.parentNode || w.document.body; },
  });
  w.HTMLElement.prototype.getBoundingClientRect = () => ({ width: 120, height: 24, top: 0, left: 0, right: 120, bottom: 24 });

  const conf = Object.assign({ apiKey: 'sk-test', humanPacing: false }, cfg || {});
  const store = { lcs_cx_cfg_v1: JSON.stringify(conf) };
  w.GM_getValue = (k, d) => (k in store ? store[k] : d);
  w.GM_setValue = (k, v) => { store[k] = v; };
  w.GM_info = { script: { version: '1.1.0' } };
  w.GM_registerMenuCommand = () => {};
  w.GM_xmlhttpRequest = (o) => {
    const content = JSON.stringify({ answers: ANSWERS });
    setTimeout(() => o.onload({
      status: 200,
      responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 40);
  };
  w.unsafeWindow = w;
  return { dom, w };
}

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

function watch(w, sel, key) {
  const el = w.document.querySelector(sel);
  w[key] = 0;
  if (el) el.addEventListener('click', () => { w[key]++; });
  return el;
}

async function caseSubmit() {
  const { w } = buildDom(Q1 + Q2 + `<button id="submitBtn">提交</button>`,
    'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  w.eval(SCRIPT);
  watch(w, '#submitBtn', '__nSubmit');
  await wait(9000);
  const a1 = w.document.querySelectorAll('input[name="a1"]');
  const a2 = w.document.querySelectorAll('input[name="a2"]');
  return {
    single: a1[1].checked, multi: a2[0].checked && a2[2].checked, submits: w.__nSubmit,
    state: w.__CXA_STATE, booted: w.__CX_ANS_ONLY_BOOTED__, bootAttr: w.document.documentElement.getAttribute('data-cxa-booted'),
  };
}

async function caseNextPage() {
  const { w } = buildDom(Q1 + Q2 + `<a id="nextPage">下一页</a><button id="submitBtn">提交</button>`,
    'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  w.eval(SCRIPT);
  watch(w, '#nextPage', '__nNext');
  watch(w, '#submitBtn', '__nSubmit');
  await wait(12000);
  // 翻页期间状态必须仍是 answering —— 协调方（OCS）看到 answered 就会抢着翻页/把提交打断
  return { nextClicks: w.__nNext, submits: w.__nSubmit, state: w.__CXA_STATE };
}

// 用例3：双模型冲突 → v1.2.5 起默认按主模型答案填入；关掉开关则仍留空不提交
async function caseConflict() {
  const Q = `<div class="TiMu"><div class="fontLabel">1.（单选题）1+1=？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 1</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 2</span></label></div>
  </div><button id="submitBtn">提交</button>`;
  const URL_ = 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1';
  const mkXhr = (w) => (o) => {
    const model = JSON.parse(o.data).model;
    const pick = /reasoner|v4-pro/.test(model) ? 'A' : 'B';
    const content = JSON.stringify({ answers: [{ id: 0, answer: [pick], confidence: 0.95 }] });
    setTimeout(() => o.onload({
      status: 200, responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 30);
  };

  // ① 默认（dualConflictFill=true）：主模型答 B、校验模型答 A → 冲突后按主模型填 B
  //    v1.3.4 起 DEFAULTS.verifyModel 为空，这里显式给一个不同的模型名，才测得到"冲突"
  const { w } = buildDom(Q, URL_, { verifyModel: 'deepseek-v4-pro' });
  w.GM_xmlhttpRequest = mkXhr(w);
  w.eval(SCRIPT);
  await wait(9000);
  const inputs = Array.from(w.document.querySelectorAll('input[name="a1"]'));
  const filledB = !!inputs[1] && inputs[1].checked;

  // ② 关掉开关：冲突一律留空，且不提交（旧行为，保留给想严格留空的人）
  const { w: w2 } = buildDom(Q, URL_, { dualConflictFill: false, verifyModel: 'deepseek-v4-pro' });
  w2.GM_xmlhttpRequest = mkXhr(w2);
  w2.eval(SCRIPT);
  watch(w2, '#submitBtn', '__nSubmit');
  await wait(9000);
  const anyChecked = Array.from(w2.document.querySelectorAll('input[name="a1"]')).some((i) => i.checked);

  return { filledB, blankWhenOff: anyChecked === false, submitsOff: w2.__nSubmit };
}

// 用例8：答不出的题不能无限重问（v1.2.5 失败退避）
async function caseBackoff() {
  const Q = `<div class="TiMu"><div class="fontLabel">1.（单选题）??</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. &#x5BF9;</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. &#x9519;</span></label></div>
  </div><button id="submitBtn">提交</button>`;
  // 显式给个校验模型：本用例要测的就是"主+校两路都没答出来"时的退避节奏
  const { w } = buildDom(Q, 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1',
    { verifyModel: 'deepseek-v4-pro' });
  let calls = 0;
  // 模型永远答不出来（空 answers）→ 每题每轮都是「主模型没答」
  w.GM_xmlhttpRequest = (o) => {
    calls++;
    const content = JSON.stringify({ answers: [] });
    setTimeout(() => o.onload({
      status: 200, responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 20);
  };
  w.eval(SCRIPT);
  await wait(18000);
  return { calls };
}

// 用例4：填空题按答案填入 input，答完提交
// 用例5：加密题干页面 —— 内嵌字体表要能加载（不再联网），字体解析失败要能优雅降级
async function caseEncryptedStem() {
  const html = `<style>.font-cxsecret{font-family:cx}@font-face{font-family:cx;src:url(data:font/ttf;base64,AAAA)}</style>
  <div class="TiMu"><div class="fontLabel font-cxsecret">1.（单选题）&#23433;&#24515;?</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. &#x5BF9;</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. &#x9519;</span></label></div>
  </div><button id="submitBtn">提交</button>`;
  const { w } = buildDom(html, 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  let tableCalls = 0;
  // 记录是否还有对外网络请求（内嵌后应当为 0）
  const realXhr = w.GM_xmlhttpRequest;
  w.GM_xmlhttpRequest = (o) => {
    if (/forestpolice/.test(o.url)) tableCalls++;
    return realXhr(o);
  };
  w.eval(SCRIPT);
  watch(w, '#submitBtn', '__nSubmit');
  await wait(9000);
  const checked = Array.from(w.document.querySelectorAll('input[name="a1"]')).some((i) => i.checked);
  return { checked, submits: w.__nSubmit, externalTableCalls: tableCalls };
}

// 用例4：填空题按答案填入 input，答完提交
// 用例6：回顾/成绩页（/work/view，本次成绩 100 分）——必须落到终态 answered，且不提交
async function caseReview() {
  const html = `<div class="TiMu"><div class="fontLabel">1.（单选题）1+1=？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 1</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 2</span></label></div>
  </div><button id="submitBtn">提交</button><div>本次成绩 100 分</div>`;
  const { w } = buildDom(html, 'https://mooc1.chaoxing.com/work/view?courseId=1');
  w.eval(SCRIPT);
  watch(w, '#submitBtn', '__nSubmit');
  await wait(9000);
  return { state: w.__CXA_STATE, submits: w.__nSubmit };
}

async function caseBlank() {
  const Q = `<div class="TiMu"><div class="fontLabel">3.（填空题）水的化学式是____</div>
    <input type="text" name="b1"><button id="submitBtn">提交</button></div>`;
  const { w } = buildDom(Q, 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  w.GM_xmlhttpRequest = (o) => {
    const content = JSON.stringify({ answers: [{ id: 0, answer: ['H2O'], confidence: 0.9 }] });
    setTimeout(() => o.onload({
      status: 200, responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 30);
  };
  w.eval(SCRIPT);
  watch(w, '#submitBtn', '__nSubmit');
  await wait(9000);
  return { value: w.document.querySelector('input[name="b1"]').value, submits: w.__nSubmit };
}

async function caseBootRace() {
  // ① 题目已在 DOM：boot 后状态绝不能是 idle（老版 OCS 5.6.7 把 idle 当已完成会跳节）
  const { w } = buildDom(Q1 + Q2, 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  w.eval(SCRIPT);
  await wait(60); // 等 DOMContentLoaded/boot，但早于 400ms 的首次轮询
  const bootState = String(w.__CXA_STATE || '');
  // ② 题目 ajax 后渲染：出现后应立即被观察器抬到 answering，不等轮询
  const { w: w2 } = buildDom('<div id="late"></div>', 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=2');
  w2.eval(SCRIPT);
  await wait(60);
  const emptyState = String(w2.__CXA_STATE || '');
  w2.document.getElementById('late').innerHTML = Q1 + Q2;
  await wait(120); // < 400ms，状态变化只能来自 MutationObserver
  const lateState = String(w2.__CXA_STATE || '');
  return { bootState, emptyState, lateState };
}

// 用例9（v1.2.6）：视频内弹题 —— 必须识别 .ans-videoquiz、走 AI 作答、点提交 + 继续，且不交卷
async function caseVideoQuiz() {
  const html = `<div id="video"><video></video>
    <div class="ans-videoquiz">
      <div class="ans-videoquiz-title">1.（单选题）视频里提到的质数是？</div>
      <div class="ans-videoquiz-opt"><label><input type="radio" name="ans-videoquiz-opt" value="A">A. 4</label></div>
      <div class="ans-videoquiz-opt"><label><input type="radio" name="ans-videoquiz-opt" value="B">B. 7</label></div>
      <a id="videoquiz-submit">提交</a>
    </div>
    <a id="videoquiz-continue" style="display:block">继续播放</a>
  </div>`;
  const { w } = buildDom(html, 'https://mooc1.chaoxing.com/ananas/modules/video/index.html?courseId=1');
  w.eval(SCRIPT);
  watch(w, '#videoquiz-submit', '__nSubmit');
  watch(w, '#videoquiz-continue', '__nContinue');
  await wait(9000);
  const inputs = Array.from(w.document.querySelectorAll('input[name="ans-videoquiz-opt"]'));
  return {
    pickedB: !!(inputs[1] && inputs[1].checked),
    quizSubmits: w.__nSubmit,
    continues: w.__nContinue,
    state: w.__CXA_STATE,
  };
}

// 用例10（v1.2.7）：字体解密 — 换字体后必须重新解密；解不出用 □ 占位且不硬答
async function caseFontRefresh() {
  const TTF_A = fs.readFileSync(path.join(__dirname, 'test_font_a.b64'), 'utf8').trim();
  const TTF_B = fs.readFileSync(path.join(__dirname, 'test_font_b.b64'), 'utf8').trim();
  const qHtml = (stem) => `<div class="TiMu"><div class="fontLabel font-cxsecret">${stem}</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 甲</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 乙</span></label></div>
  </div>`;
  const styleOf = (b64) => `<style>@font-face{font-family:cxsecret;src:url(data:font/ttf;base64,${b64})}.font-cxsecret{font-family:cxsecret}</style>`;

  const { w } = buildDom(styleOf(TTF_A) + qHtml('单选题：安全') + '<button id="submitBtn">提交</button>',
    'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1');
  w.eval(SCRIPT);
  watch(w, '#submitBtn', '__nSubmit');
  await wait(9000);
  const box1 = w.document.querySelector('.TiMu');
  const txt1 = box1 ? box1.textContent : '';
  const leg1 = box1 && box1.getAttribute('data-cxa-leg');
  const state1 = w.__CXA_STATE;

  // 超星每章/每页都会重新下发字体文件：换成 B 字体 + 新增一题，脚本必须重新解密
  w.document.querySelector('style').textContent = styleOf(TTF_B).replace(/<\/?style>/g, '');
  const holder = w.document.createElement('div');
  holder.innerHTML = qHtml('判断题：正确');
  w.document.body.insertBefore(holder, w.document.querySelector('#submitBtn'));
  await wait(12000);

  const box2 = holder.querySelector('.TiMu');
  const txt2 = box2 ? box2.textContent : '';
  const leg2 = box2 && box2.getAttribute('data-cxa-leg');
  return {
    leg1, placeholder1: txt1.indexOf('□') >= 0,
    submits: w.__nSubmit, state1,
    leg2, placeholder2: txt2.indexOf('□') >= 0,
  };
}

// 用例11（v1.2.8）：题目在子 iframe 里 → 顶层面板必须显示出来（旧版显示 0 题 / 不显示）
async function caseChildQuestions() {
  const { w } = buildDom('<div id="wrap"></div>', 'https://mooc1.chaoxing.com/mycourse/studentstudy?courseId=1');
  w.eval(SCRIPT);
  await wait(300);
  // 伪造一个子页面回报（真实运行时由子 iframe 里的脚本 postMessage 过来）
  w.dispatchEvent(new w.MessageEvent('message', {
    data: {
      __lcsQ: 1,
      frame: 'https://mooc1.chaoxing.com/mooc-ans/work/selectWorkQuestionYiPiYue',
      qs: [
        { index: 0, type: 'single', stem: '子页面第 1 题', answer: ['B'], filled: true },
        { index: 1, type: 'multi', stem: '子页面第 2 题', answer: [], filled: false },
      ],
    },
  }));
  await wait(200);
  const host = w.document.getElementById('cxa-host');
  const root = host && host.shadowRoot;
  const head = root && root.getElementById('q-head');
  const list = root && root.getElementById('qlist');
  return {
    headText: head ? head.textContent : '',
    headShown: head ? head.style.display : '',
    items: list ? list.querySelectorAll('.qitem').length : -1,
    body: list ? list.textContent.replace(/\s+/g, ' ').slice(0, 80) : '',
    stQ: root && root.getElementById('st-q') ? root.getElementById('st-q').textContent : '',
  };
}

// 用例12：多通道（v1.3.1）—— A 答 A、B/C 两路都答 B，按多数应填 B；关掉开关只认主模型 A
async function caseMultiChannel() {
  const Q = `<div class="TiMu"><div class="fontLabel">1.（单选题）2+2=？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 3</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 4</span></label></div>
  </div><button id="submitBtn">提交</button>`;
  const URL_ = 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1';
  const mkXhr = (w) => (o) => {
    const model = JSON.parse(o.data).model;
    const pick = model === 'deepseek-flash' ? 'A' : 'B';
    const content = JSON.stringify({ answers: [{ id: 0, answer: [pick], confidence: 0.95 }] });
    setTimeout(() => o.onload({
      status: 200, responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 25);
  };
  const MC = {
    multiChannel: true,
    bProvider: 'custom', bBaseUrl: 'http://127.0.0.1:1234/v1', bApiKey: 'lm', bModel: 'local-b',
    cProvider: 'custom', cBaseUrl: 'http://127.0.0.1:11434/v1', cApiKey: '', cModel: 'local-c',
  };

  const { w } = buildDom(Q, URL_, MC);
  w.GM_xmlhttpRequest = mkXhr(w);
  w.eval(SCRIPT);
  await wait(9000);
  const inputs = Array.from(w.document.querySelectorAll('input[name="a1"]'));
  const byMajority = !!inputs[1] && inputs[1].checked && !inputs[0].checked;

  const { w: w2 } = buildDom(Q, URL_, Object.assign({}, MC, { multiChannel: false, verifyModel: '' }));
  w2.GM_xmlhttpRequest = mkXhr(w2);
  w2.eval(SCRIPT);
  await wait(9000);
  const i2 = Array.from(w2.document.querySelectorAll('input[name="a1"]'));
  const singleOnly = !!i2[0] && i2[0].checked;

  return { byMajority, singleOnly };
}

// 用例13：DeepSeek 思考模式（v1.3.4）—— 默认 off 要发 thinking:disabled；default 时一个字段都不发
async function caseDeepSeekThinking() {
  const Q = `<div class="TiMu"><div class="fontLabel">1.（单选题）2+2=？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 3</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 4</span></label></div>
  </div><button id="submitBtn">提交</button>`;
  const URL_ = 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1';
  // 只记第一个请求体，然后立刻回一份正常答案，免得进重试
  const mkXhr = (bag) => (o) => {
    if (!bag.body) bag.body = JSON.parse(o.data);
    const content = JSON.stringify({ answers: [{ id: 0, answer: ['B'], confidence: 0.95 }] });
    setTimeout(() => o.onload({
      status: 200, responseText: JSON.stringify({ choices: [{ message: { content } }] }),
    }), 25);
  };

  const bagA = {};
  const { w } = buildDom(Q, URL_, {}); // 默认配置：provider=deepseek、model=deepseek-flash、dsThink=off
  w.GM_xmlhttpRequest = mkXhr(bagA);
  w.eval(SCRIPT);
  await wait(9000);

  const bagB = {};
  const { w: w2 } = buildDom(Q, URL_, { dsThink: 'default' });
  w2.GM_xmlhttpRequest = mkXhr(bagB);
  w2.eval(SCRIPT);
  await wait(9000);

  return {
    model: bagA.body ? bagA.body.model : null,
    offType: bagA.body && bagA.body.thinking ? bagA.body.thinking.type : null,
    defaultHasField: !!(bagB.body && ('thinking' in bagB.body)),
  };
}

// 用例14：v1.4.0 设置页 —— 通道模式按需展开、Key 按平台保险库切换/掩码、测试隔离
async function caseSettingsUI() {
  const Q = `<div class="TiMu"><div class="fontLabel">1.（单选题）2+2=？</div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">A. 3</span></label></div>
    <div class="before-after"><label><input type="radio" name="a1"><span class="fl after">B. 4</span></label></div>
  </div>`;
  const URL_ = 'https://mooc1.chaoxing.com/work/doHomeWorkNew?courseId=1';
  const { w } = buildDom(Q, URL_, {
    channelMode: '1',
    provider: 'deepseek', model: 'deepseek-flash', apiKey: 'sk-deepseek-abcdef123456',
    bProvider: 'moonshot', bModel: 'kimi-latest', bBaseUrl: 'https://api.moonshot.cn/v1',
    bApiKey: 'sk-moonshot-bbbb1234567890',
  });
  w.eval(SCRIPT);
  await wait(3500);

  const host = w.document.getElementById('cxa-host');
  if (!host || !host.shadowRoot) return { boot: 'NO_SHADOW' };
  const sr = host.shadowRoot;
  const $ = (s) => sr.querySelector(s);
  const $$ = (s) => Array.from(sr.querySelectorAll(s));
  $('[data-tab="cfg"]').click();
  await wait(100);

  // ① 默认单通道：B/C 卡片隐藏，A 显示
  const hidden1 = { b: $('[data-chcard="b"]').hidden, c: $('[data-chcard="c"]').hidden, a: !$('[data-chcard="a"]').hidden };

  // ② 切到双通道：B 显示、C 仍隐藏；再切三通道：全显示
  $('[data-act="mode"][data-mode="2"]').click();
  const mode2 = { b: !$('[data-chcard="b"]').hidden, c: $('[data-chcard="c"]').hidden };
  $('[data-act="mode"][data-mode="3"]').click();
  const mode3 = { a: !$('[data-chcard="a"]').hidden, b: !$('[data-chcard="b"]').hidden, c: !$('[data-chcard="c"]').hidden };

  // ③ A 的 Key 已迁移进保险库且以掩码显示，真实 Key 不进 HTML
  const aCardText = $('[data-chcard="a"]').textContent;
  const maskedA = /sk-\*+3456/.test(aCardText) && !sr.innerHTML.includes('sk-deepseek-abcdef123456');

  // ④ 切到百炼：输入框为空、没有 deepseek 的掩码；切回 deepseek：掩码还在（按平台独立保存）
  const prov = $('select[data-k="provider"]');
  prov.value = 'bailian';
  prov.dispatchEvent(new w.Event('change', { bubbles: true }));
  await wait(50);
  const bailianEmpty = $('[data-keyinput="a"]').value === '' &&
    !/sk-\*+3456/.test($('[data-chcard="a"]').textContent);

  const prov2 = $('select[data-k="provider"]');
  prov2.value = 'deepseek';
  prov2.dispatchEvent(new w.Event('change', { bubbles: true }));
  await wait(50);
  const backMask = /sk-\*+3456/.test($('[data-chcard="a"]').textContent) &&
    $('[data-keyinput="a"]').value === '';

  const stored = JSON.parse(w.GM_getValue('lcs_cx_cfg_v1', '{}'));
  const vault = stored.keyVault || {};
  const vaultOk = vault.deepseek === 'sk-deepseek-abcdef123456' &&
    vault.moonshot === 'sk-moonshot-bbbb1234567890' &&
    stored.channelMode === '3' && stored.multiChannel === true;

  // ⑤ 测试隔离：所有请求回 401；只点 A 的测试，A 报错，B 结果区保持空白，B 的 Key 不变
  w.GM_xmlhttpRequest = (o) => {
    setTimeout(() => o.onload({ status: 401, responseText: JSON.stringify({ error: { message: 'bad key' } }) }), 20);
  };
  $('[data-act="test"][data-ch="a"]').click();
  await wait(900);
  const aErr = /Key 无效|401/.test($('[data-testres="a"]').textContent);
  const bUntouched = $('[data-testres="b"]').textContent === '';
  const stored2 = JSON.parse(w.GM_getValue('lcs_cx_cfg_v1', '{}'));
  const bKeyKept = (stored2.keyVault || {}).moonshot === 'sk-moonshot-bbbb1234567890';

  return { hidden1, mode2, mode3, maskedA, bailianEmpty, backMask, vaultOk, aErr, bUntouched, bKeyKept };
}

(async () => {
  const a = await caseSubmit();
  const b = await caseNextPage();
  const c = await caseConflict();
  const d = await caseBlank();
  const e = await caseEncryptedStem();
  const f = await caseReview();
  const g = await caseBootRace();
  const h = await caseBackoff();
  const i = await caseVideoQuiz();
  const j = await caseFontRefresh();
  const k = await caseChildQuestions();
  const l = await caseMultiChannel();
  const m = await caseDeepSeekThinking();
  const n = await caseSettingsUI();
  console.log('用例1（无下一页）：', JSON.stringify(a));
  console.log('用例2（有下一页）：', JSON.stringify(b));
  console.log('用例3（双模型冲突）：', JSON.stringify(c));
  console.log('用例4（填空题）：', JSON.stringify(d));
  console.log('用例5（加密题干·内嵌表）：', JSON.stringify(e));
  console.log('用例6（回顾/成绩页）：', JSON.stringify(f));
  console.log('用例7（boot竞态/迟渲染）：', JSON.stringify(g));
  console.log('用例8（答不出·退避）：', JSON.stringify(h));
  console.log('用例9（视频弹题）：', JSON.stringify(i));
  console.log('用例10（字体换新/占位）：', JSON.stringify(j));
  console.log('用例11（子页面题目上屏）：', JSON.stringify(k));
  console.log('用例12（多通道投票）：', JSON.stringify(l));
  console.log('用例13（DeepSeek 思考模式）：', JSON.stringify(m));
  console.log('用例14（设置页通道/Key保险库/测试隔离）：', JSON.stringify(n));
  const ok1 = a.single && a.multi && a.submits >= 1 && a.state === 'submitted'
    // 握手标记必须三项都到位：页面 window 变量、DOM 属性（跨沙箱也能读到）
    && a.booted === true && a.bootAttr === '1';
  // 有下一页时：只翻页不提交，且状态保持 answering（不给协调方"已答完"的错觉）
  const ok2 = b.nextClicks === 1 && b.submits === 0 && b.state === 'answering';
  const ok3 = c.filledB === true && c.blankWhenOff === true && c.submitsOff === 0;
  const ok4 = d.value === 'H2O' && d.submits >= 1;
  // 加密题干页：答案照填、照提交，且不再向 forestpolice 发起任何请求
  const ok5 = e.checked && e.submits >= 1 && e.externalTableCalls === 0;
  // 回顾/成绩页：状态必须落到 answered，且绝不提交
  const ok6 = f.state === 'answered' && f.submits === 0;
  // boot 竞态：有题 boot 即 answering；空页 idle；题目迟渲染出现后立刻 answering
  const ok7 = g.bootState === 'answering' && g.emptyState === 'idle' && g.lateState === 'answering';
  // 退避：18 秒内最多 3 轮（每轮主+校 2 次调用）≈6 次；没有退避会到 20 次以上
  const ok8 = h.calls <= 10;
  // 视频弹题：选中 B、点过提交与继续、状态 answered（不交卷）
  const ok9 = i.pickedB === true && i.quizSubmits >= 1 && i.continues >= 1 && i.state === 'answered';
  // 字体：解不出 → □ 占位 + 0/2 可读率 + 不提交；换字体后新题同样被解密（0/2）
  const ok10 = j.placeholder1 === true && j.leg1 === '0/2' && j.submits === 0 && j.state1 === 'blocked'
    && j.placeholder2 === true && j.leg2 === '0/2';
  // 子页面题目必须出现在顶层面板里（2 题，标题写明来自子页面）
  const ok11 = k.items === 2 && k.headShown === 'block' && /子页面题目（2）/.test(k.headText)
    && k.body.indexOf('子页面第 1 题') >= 0 && /2 题/.test(k.stQ);
  // 多通道：A 答 A、B/C 都答 B → 按多数填 B；关掉开关只认主模型 A
  const ok12 = l.byMajority === true && l.singleOnly === true;
  // 思考模式：默认发 thinking:disabled（省时省钱）；dsThink=default 时不带这个字段，走官方默认
  const ok13 = m.model === 'deepseek-flash' && m.offType === 'disabled' && m.defaultHasField === false;
  // 设置页：默认只显 A；2=A+B；3=全显；掩码/切平台隔离/保险库落盘；A 测试 401 不影响 B
  const ok14 = n.hidden1 && n.hidden1.a === true && n.hidden1.b === true && n.hidden1.c === true
    && n.mode2.b === true && n.mode2.c === true
    && n.mode3.a === true && n.mode3.b === true && n.mode3.c === true
    && n.maskedA === true && n.bailianEmpty === true && n.backMask === true && n.vaultOk === true
    && n.aErr === true && n.bUntouched === true && n.bKeyKept === true;
  const all = [ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8, ok9, ok10, ok11, ok12, ok13, ok14];
  console.log(all.map((x, i) => `用例${i + 1} ` + (x ? 'PASS' : 'FAIL')).join(' | '));
  process.exit(all.every(Boolean) ? 0 : 1);
})();
