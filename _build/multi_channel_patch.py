# -*- coding: utf-8 -*-
"""v1.3.1：多通道答题（A 主 + B/C 并行投票）+ 本地模型平台（Ollama / LM Studio）。

前提：先有 v1.3.0 的多平台补丁（model_providers_patch.apply），本补丁在其上继续改。
所有替换都是定点、唯一命中，命中次数不对就报错退出。

改动点：
  1. PROVIDERS 末尾补两个本地平台（Ollama 11434 / LM Studio 1234），走 127.0.0.1；
  2. DEFAULTS 增加 multiChannel 与 B/C 两路通道的平台/地址/Key/模型；
  3. applyProviderPreset 支持前缀，B/C 也能一键带地址与候选模型；
  4. callDeepSeek 支持 baseUrl / apiKey 覆盖，B/C 各用自己的 Key；
  5. askBatch：多通道开启时 A + B/C 并行答题，按多数取答案（平票按「冲突时按主模型」设置）；
  6. 面板：多通道开关 + B/C 四个字段；平台下拉与模型候选都是通用的。
版本 1.3.0 → 1.3.1。apply(text) 幂等。
"""

LOCAL_PROVIDERS = """    { id: 'ollama', label: '本地 · Ollama（127.0.0.1:11434）',
      base: 'http://127.0.0.1:11434/v1',
      models: ['qwen3:8b', 'deepseek-r1:8b', 'qwen2.5:7b', 'llama3.1:8b'],
      verify: '',
      note: '本机跑 Ollama 就能用，Key 随便填（如 ollama）。要在浏览器里能连上，先在 Ollama 设置里允许跨域（OLLAMA_ORIGINS=*）。模型名照 ollama list 里显示的原样写。' },

    { id: 'lmstudio', label: '本地 · LM Studio（127.0.0.1:1234）',
      base: 'http://127.0.0.1:1234/v1',
      models: ['local-model'],
      verify: '',
      note: 'LM Studio 开「Local Server」即可，Key 随便填；模型名用 LM Studio 里加载的那个 id。' },

"""

PRESET_OLD = """  /* 切平台：地址跟着平台走；当前模型不在新平台候选里就换成该平台首选 */
  function applyProviderPreset(id) {
    const p = PROVIDER_BY_ID[id];
    if (!p) return;
    CFG.provider = id;
    if (p.base) CFG.baseUrl = p.base;
    const list = p.models || [];
    if (list.length) {
      if (list.indexOf(CFG.model) === -1) CFG.model = list[0];
      if (p.verify && list.indexOf(CFG.verifyModel) === -1) CFG.verifyModel = p.verify;
    }
    saveCfg();
  }
"""

PRESET_NEW = """  /* 切平台：地址跟着平台走；当前模型不在新平台候选里就换成该平台首选。
     prefix 为空 = 通道 A（主）；'b' / 'c' = 多通道的 B / C 路。 */
  function applyProviderPreset(id, prefix) {
    const pre = prefix || '';
    const kProvider = pre ? pre + 'Provider' : 'provider';
    const kBase = pre ? pre + 'BaseUrl' : 'baseUrl';
    const kModel = pre ? pre + 'Model' : 'model';
    const p = PROVIDER_BY_ID[id];
    if (!p) {
      if (id === '') CFG[kProvider] = '';
      saveCfg();
      return;
    }
    CFG[kProvider] = id;
    if (p.base) CFG[kBase] = p.base;
    const list = p.models || [];
    if (list.length && list.indexOf(CFG[kModel]) === -1) CFG[kModel] = list[0];
    if (!pre && p.verify && list.indexOf(CFG.verifyModel) === -1) CFG.verifyModel = p.verify;
    saveCfg();
  }
  /* 多通道的 B / C 路：模型和地址都填了才算启用（Key 允许为空，本地服务不要 Key） */
  function extraChannel(prefix) {
    const model = String(CFG[prefix + 'Model'] || '').trim();
    if (!model) return null;
    const pid = CFG[prefix + 'Provider'];
    const p = PROVIDER_BY_ID[pid];
    const base = String(CFG[prefix + 'BaseUrl'] || (p && p.base) || '').trim();
    if (!base) return null;
    return {
      tag: prefix.toUpperCase(),
      label: p ? p.label : '自定义',
      base: base,
      key: String(CFG[prefix + 'ApiKey'] || '').trim(),
      model: model,
    };
  }
  function extraChannels() {
    return [extraChannel('b'), extraChannel('c')].filter(Boolean);
  }
"""

CALL_HEAD_OLD = """    if (!CFG.apiKey) throw new Error('未配置 API Key（设置页填写，当前平台：' + providerLabel(CFG.provider) + '）');
    const base = String(CFG.baseUrl || DEFAULTS.baseUrl).replace(/\\/+$/, '');
    const model = o.modelOverride || CFG.model || 'deepseek-chat';
"""

CALL_HEAD_NEW = """    // v1.3.1：B/C 通道各自带自己的 Key 与地址，覆盖全局配置
    const key0 = String(o.apiKeyOverride || CFG.apiKey || '').trim();
    if (!key0) throw new Error('未配置 API Key（设置页填写，当前平台：' + providerLabel(CFG.provider) + '）');
    const base = String(o.baseUrlOverride || CFG.baseUrl || DEFAULTS.baseUrl).replace(/\\/+$/, '');
    const model = o.modelOverride || CFG.model || 'deepseek-chat';
"""

AUTH_OLD = "        'Authorization': 'Bearer ' + CFG.apiKey,"
AUTH_NEW = "        'Authorization': 'Bearer ' + key0,"

MERGE_ANCHOR_OLD = """    if (CFG.dualCheck) {
      const vm = String(CFG.verifyModel || '').trim();
"""

MERGE_ANCHOR_NEW = """    // === v1.3.1 多通道：A（上面已经拿到）＋ B / C 并行，按多数取答案 ===
    if (CFG.multiChannel) {
      const extra = extraChannels();
      if (!extra.length) {
        log('多通道已开启，但 B/C 两路都没填全（要模型 + 接口地址，Key 可空），本批按单通道处理', 'warn');
      } else {
        log('多通道作答：A(' + (CFG.model || '?') + ') + ' + extra.map((c) => c.tag + '(' + c.model + ')').join('、'), 'info');
        const others = await Promise.all(extra.map((c) => callDeepSeek(messages, {
          json: true, maxTokens: 2600, temperature: 0,
          modelOverride: c.model, baseUrlOverride: c.base, apiKeyOverride: c.key,
        }).then((txt) => {
          const o2 = extractJson(txt);
          const m2 = new Map();
          if (o2 && Array.isArray(o2.answers)) absorb(o2.answers, m2);
          return { tag: c.tag, m: m2 };
        }).catch((e) => {
          log('通道 ' + c.tag + ' 调用失败，本批只按其余通道投票：' + e.message, 'warn');
          return { tag: c.tag, m: null };
        })));
        let sameAll = 0;
        let byMost = 0;
        let noMost = 0;
        batch.forEach((q, idx) => {
          const votes = [];
          const pa = primary.get(idx);
          if (pa && pa.answer && pa.answer.length) votes.push({ tag: 'A', answer: pa.answer });
          others.forEach((r) => {
            const it = r.m && r.m.get(idx);
            if (it && it.answer && it.answer.length) votes.push({ tag: r.tag, answer: it.answer });
          });
          if (!votes.length) {
            primary.delete(idx);
            conflicts.add(idx);
            return;
          }
          const tally = new Map();
          votes.forEach((v) => {
            const kk = normalizeAnswerArr(v.answer);
            const cur = tally.get(kk);
            if (cur) cur.n += 1;
            else tally.set(kk, { n: 1, answer: v.answer });
          });
          let best = null;
          tally.forEach((v) => { if (!best || v.n > best.n) best = v; });
          let topN = 0;
          tally.forEach((v) => { if (v.n === best.n) topN += 1; });
          if (best && best.n >= 2 && topN === 1) {
            const conf = pa && Number.isFinite(pa.confidence) ? pa.confidence : 0.9;
            primary.set(idx, { answer: best.answer, confidence: conf });
            if (best.n === votes.length) sameAll += 1;
            else byMost += 1;
            if (pa && normalizeAnswerArr(pa.answer) !== normalizeAnswerArr(best.answer)) {
              log('第 ' + (idx + 1) + ' 题主模型与多数通道不一致，按多数答案填入（建议复核）', 'warn');
            }
          } else if (pa && pa.answer && pa.answer.length && CFG.dualConflictFill) {
            noMost += 1;
            primary.set(idx, pa);
            log('第 ' + (idx + 1) + ' 题多通道平票，按主模型答案填入（建议复核）', 'warn');
          } else {
            noMost += 1;
            primary.delete(idx);
            conflicts.add(idx);
            log('第 ' + (idx + 1) + ' 题多通道平票，已留空待人工确认', 'warn');
          }
        });
        log('多通道结果：全票一致 ' + sameAll + ' 题，多数采纳 ' + byMost + ' 题，平票/留空 ' + noMost +
          ' 题（本次 ' + (1 + others.filter((r) => r.m).length) + ' 路有效）', noMost ? 'warn' : 'ok');
      }
    } else if (CFG.dualCheck) {
      const vm = String(CFG.verifyModel || '').trim();
"""

SCHEMA_OLD = """    { k: 'verifyModel', label: '校验模型（清空=只问主模型一次，不再双模型校验）', type: 'model', ph: 'deepseek-reasoner' },
"""

SCHEMA_NEW = """    { k: 'verifyModel', label: '校验模型（清空=只问主模型一次，不再双模型校验）', type: 'model', ph: 'deepseek-reasoner' },
    { k: 'multiChannel', label: '多通道答题（A 主 + B/C 并行，按多数取答案）', type: 'switch' },
    { k: 'bProvider', label: '通道 B 平台', type: 'provider', allowEmpty: true },
    { k: 'bBaseUrl', label: '通道 B 接口地址', type: 'text', ph: 'https://api.moonshot.cn/v1' },
    { k: 'bApiKey', label: '通道 B Key（本地服务可留空）', type: 'password', ph: 'sk-xxxxxxxx' },
    { k: 'bModel', label: '通道 B 模型', type: 'model', ph: 'kimi-latest', providerKey: 'bProvider' },
    { k: 'cProvider', label: '通道 C 平台', type: 'provider', allowEmpty: true },
    { k: 'cBaseUrl', label: '通道 C 接口地址', type: 'text', ph: 'http://127.0.0.1:11434/v1' },
    { k: 'cApiKey', label: '通道 C Key（本地服务可留空）', type: 'password', ph: 'ollama' },
    { k: 'cModel', label: '通道 C 模型', type: 'model', ph: 'qwen3:8b', providerKey: 'cProvider' },
"""

RENDER_OLD = """      if (f.type === 'provider') {
        const p = providerOf();
        return `<div class="field"><label>${esc(f.label)}</label>
          <select data-k="provider">${PROVIDERS.map((x) => `<option value="${x.id}" ${CFG.provider === x.id ? 'selected' : ''}>${esc(x.label)}</option>`).join('')}</select>
          ${p && p.note ? `<div class="tip" style="margin:4px 0 0">${esc(p.note)}</div>` : ''}</div>`;
      }
      if (f.type === 'model') {
        const cands = modelSuggestions(CFG.provider);
        const dl = 'dl-' + f.k;
        return `<div class="field"><label>${esc(f.label)}</label>
          <input type="text" data-k="${f.k}" list="${dl}" value="${esc(CFG[f.k] || '')}" placeholder="${esc(f.ph || '')}" autocomplete="off">
          <datalist id="${dl}">${cands.map((m) => `<option value="${esc(m)}"></option>`).join('')}</datalist></div>`;
      }
"""

RENDER_NEW = """      if (f.type === 'provider') {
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
"""

HANDLER_OLD = """      if (k === 'provider') {
        // v1.3.0：换平台就把地址 / 模型 / 校验模型带过去，并重画面板刷新候选与说明
        applyProviderPreset(String(v));
        buildSettings(root);
        updateStatus();
        log('已切换到平台：' + providerLabel(CFG.provider) + '，接口地址 ' + (CFG.baseUrl || '（空）') + '，主模型 ' + (CFG.model || '（空）'), 'info');
        return;
      }
"""

HANDLER_NEW = """      if (k === 'provider' || k === 'bProvider' || k === 'cProvider') {
        // v1.3.1：换平台就把地址 / 模型带过去，并重画面板刷新候选与说明
        const pref = k === 'provider' ? '' : k.slice(0, 1);
        applyProviderPreset(String(v), pref);
        buildSettings(root);
        updateStatus();
        const name = pref ? ('通道 ' + pref.toUpperCase()) : '主通道';
        log(name + ' 已切换平台：' + providerLabel(String(v)) + '，接口地址 ' +
          (CFG[pref ? pref + 'BaseUrl' : 'baseUrl'] || '（空）') + '，模型 ' +
          (CFG[pref ? pref + 'Model' : 'model'] || '（空）'), 'info');
        return;
      }
"""

DEFAULTS_OLD = """    jsonMode: 'auto',       // v1.3.0：auto=按平台/模型判断是否发 response_format，on=强制，off=不发
"""

DEFAULTS_NEW = """    jsonMode: 'auto',       // v1.3.0：auto=按平台/模型判断是否发 response_format，on=强制，off=不发
    // ---- v1.3.1 多通道（A 主 + B/C 并行投票）----
    multiChannel: false,     // 打开后 B/C 各用各的平台/Key/模型，答案取多数
    bProvider: '', bBaseUrl: '', bApiKey: '', bModel: '',
    cProvider: '', cBaseUrl: '', cApiKey: '', cModel: '',
"""

VER_OLD = "// @version      1.3.0"
VER_NEW = "// @version      1.3.1"
FB_OLD = "const FALLBACK_VERSION = '1.3.0';"
FB_NEW = "const FALLBACK_VERSION = '1.3.1';"


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "// @version      1.3.1" in text and "multiChannel" in text:
        return text

    # 1. 本地模型平台
    text = rep(text,
               "    { id: 'custom', label: '自定义 / 中转站（自己填地址和模型）',",
               LOCAL_PROVIDERS + "    { id: 'custom', label: '自定义 / 中转站（自己填地址和模型）',",
               "local-providers")

    # 2. 平台预设支持前缀 + 通道解析
    text = rep(text, PRESET_OLD, PRESET_NEW, "preset")

    # 3. 接口层支持覆盖 Key / 地址
    text = rep(text, CALL_HEAD_OLD, CALL_HEAD_NEW, "call-head")
    text = rep(text, AUTH_OLD, AUTH_NEW, "call-auth")

    # 4. 多通道投票
    text = rep(text, MERGE_ANCHOR_OLD, MERGE_ANCHOR_NEW, "merge")

    # 5. 默认值 / 字段 / 渲染 / 事件
    text = rep(text, DEFAULTS_OLD, DEFAULTS_NEW, "defaults")
    text = rep(text, SCHEMA_OLD, SCHEMA_NEW, "schema")
    text = rep(text, RENDER_OLD, RENDER_NEW, "render")
    text = rep(text, HANDLER_OLD, HANDLER_NEW, "handler")

    # 6. 版本号
    text = rep(text, VER_OLD, VER_NEW, "version")
    text = rep(text, FB_OLD, FB_NEW, "fallback-version")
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
        print("nothing to do（已是 v1.3.1）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
