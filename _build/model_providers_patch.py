# -*- coding: utf-8 -*-
"""v1.3.0：把接口层从「只认 DeepSeek」扩成「多平台预设 + 手填模型」。

改动点（全部定点替换，命中次数不对就报错退出，不硬插）：
  1. DEFAULTS 增加 provider / jsonMode 两个配置项；
  2. 插入 PROVIDERS 平台表 + 选平台自动填地址/模型/校验模型 + temperature、JSON 模式的适配；
  3. callDeepSeek：错误提示按平台走；o 系 / gpt-5 不带 temperature、改用 max_completion_tokens；
     Kimi K2 固定 temperature；response_format 按平台与模型判断；
  4. 设置面板：新增「API 平台」下拉、模型改成可手填 + 候选下拉；
  5. 版本号 1.2.8 → 1.3.0。

apply(text) -> text，幂等：已是 1.3.0 就原样返回。
"""

PROVIDERS_BLOCK = """  /* ======================================================================
   * v1.3.0 多平台预设
   * 这些平台都提供 OpenAI 兼容的 /chat/completions 接口，所以换平台只是换
   * 接口地址 + 模型名。选平台会自动填地址和候选模型，填完仍可手改（中转站、
   * 自建代理都走「自定义」）。apiKey 不跟着平台存：换平台要重新贴该平台的 Key。
   * ==================================================================== */
  const PROVIDERS = [
    { id: 'deepseek', label: 'DeepSeek 官方',
      base: 'https://api.deepseek.com/v1',
      models: ['deepseek-chat', 'deepseek-reasoner'],
      verify: 'deepseek-reasoner',
      note: '官方直连，默认配置就是它；chat 快、reasoner 慢但推理稳。' },

    { id: 'bailian', label: '阿里云百炼（通义千问）',
      base: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      models: ['qwen-plus', 'qwen-max', 'qwen-turbo', 'qwen3-max', 'qwen-long', 'qwq-plus'],
      verify: 'qwen-max',
      note: '百炼的 OpenAI 兼容入口，Key 用 DashScope 的 sk- 开头 Key。' },

    { id: 'moonshot', label: 'Kimi 月之暗面',
      base: 'https://api.moonshot.cn/v1',
      models: ['kimi-latest', 'kimi-k2-0905-preview', 'moonshot-v1-32k', 'moonshot-v1-8k'],
      verify: 'moonshot-v1-32k',
      note: 'K2 系列对 temperature 有固定要求，脚本已自动按模型改写。' },

    { id: 'zhipu', label: '智谱 GLM',
      base: 'https://open.bigmodel.cn/api/paas/v4',
      models: ['glm-4.6', 'glm-4.5', 'glm-4-plus', 'glm-4-flash'],
      verify: 'glm-4.5',
      note: '地址是 v4 版本；glm-4-flash 便宜，适合先试通链路。' },

    { id: 'siliconflow', label: '硅基流动 SiliconFlow（多模型聚合）',
      base: 'https://api.siliconflow.cn/v1',
      models: ['deepseek-ai/DeepSeek-V3', 'Qwen/Qwen2.5-72B-Instruct', 'Qwen/Qwen3-235B-A22B',
               'moonshotai/Kimi-K2-Instruct', 'THUDM/GLM-4-9B-Chat'],
      verify: 'Qwen/Qwen2.5-72B-Instruct',
      note: '一个 Key 调多家开源模型，模型名要带厂商前缀（如 deepseek-ai/…）。' },

    { id: 'ark', label: '火山方舟（豆包）',
      base: 'https://ark.cn-beijing.volces.com/api/v3',
      models: ['doubao-seed-1-6-250615', 'doubao-1-5-pro-32k-250115', 'deepseek-v3-250324'],
      verify: 'doubao-1-5-pro-32k-250115',
      note: '模型建议填自己的推理接入点 ID（ep- 开头），地址保持 /api/v3。' },

    { id: 'hunyuan', label: '腾讯混元',
      base: 'https://api.hunyuan.cloud.tencent.com/v1',
      models: ['hunyuan-turbos-latest', 'hunyuan-t1-latest', 'hunyuan-large'],
      verify: 'hunyuan-turbos-latest',
      note: '混元的 OpenAI 兼容入口，Key 在腾讯云控制台创建。' },

    { id: 'qianfan', label: '百度千帆',
      base: 'https://qianfan.baidubce.com/v2',
      models: ['ernie-4.5-turbo-128k', 'ernie-4.5-8k-preview', 'ernie-speed-128k', 'ernie-x1-turbo-32k'],
      verify: 'ernie-speed-128k',
      note: '千帆 v2 兼容入口；老版 v1 地址不是这个，别混用。' },

    { id: 'minimax', label: 'MiniMax',
      base: 'https://api.minimaxi.com/v1',
      models: ['MiniMax-Text-01', 'MiniMax-M2', 'abab6.5s-chat'],
      verify: 'abab6.5s-chat',
      noJson: true,
      note: '官方接口不吃 response_format，JSON 模式已默认按平台关掉。' },

    { id: 'stepfun', label: '阶跃星辰 StepFun',
      base: 'https://api.stepfun.com/v1',
      models: ['step-3', 'step-2-16k', 'step-1-8k'],
      verify: 'step-2-16k',
      note: '阶跃的 OpenAI 兼容入口。' },

    { id: 'openai', label: 'OpenAI 官方',
      base: 'https://api.openai.com/v1',
      models: ['gpt-4o-mini', 'gpt-4.1-mini', 'gpt-4o', 'o4-mini'],
      verify: 'gpt-4.1-mini',
      note: '国内直连不稳，一般要靠中转或代理；o 系不支持自定义 temperature，脚本会自动省略。' },

    { id: 'openrouter', label: 'OpenRouter（聚合，含免费模型）',
      base: 'https://openrouter.ai/api/v1',
      models: ['deepseek/deepseek-chat', 'google/gemini-2.5-flash', 'openai/gpt-4.1-mini',
               'qwen/qwen3-235b-a22b'],
      verify: 'google/gemini-2.5-flash',
      note: '部分免费模型不支持 JSON 模式，报 400 就把「JSON 模式」改成 off。' },

    { id: 'groq', label: 'Groq（速度型）',
      base: 'https://api.groq.com/openai/v1',
      models: ['llama-3.3-70b-versatile', 'qwen/qwen3-32b', 'openai/gpt-oss-120b'],
      verify: 'llama-3.3-70b-versatile',
      note: '速度很快；上下文小的模型把「每次请求题目数」调小一点更稳。' },

    { id: 'custom', label: '自定义 / 中转站（自己填地址和模型）',
      base: '',
      models: [],
      verify: '',
      note: '地址填到 /v1 这一层（脚本会自动接 /chat/completions），模型名照中转站文档写。' }
  ];

  const PROVIDER_BY_ID = {};
  PROVIDERS.forEach((p) => { PROVIDER_BY_ID[p.id] = p; });

  function providerOf() {
    return PROVIDER_BY_ID[CFG.provider] || PROVIDER_BY_ID.deepseek;
  }
  function providerLabel(id) {
    const p = PROVIDER_BY_ID[id] || providerOf();
    return p ? p.label : '自定义';
  }
  function modelSuggestions(id) {
    const p = PROVIDER_BY_ID[id] || providerOf();
    return (p && p.models) ? p.models.slice() : [];
  }
  /* 有的模型不许自带 temperature（o 系 / gpt-5 只能默认值，传了就 400），
     有的要求固定值（Kimi K2）。返回 null 表示「这一项不要发给接口」。 */
  function adaptTemperature(model, temp) {
    const m = String(model || '');
    if (/^(o\\d|gpt-5)/i.test(m)) return null;
    if (/kimi-?k2.*thinking|kimi-thinking/i.test(m)) return 1;
    if (/kimi-?k2/i.test(m)) return 0.6;
    return temp;
  }
  /* JSON 模式（response_format: json_object）不是每家都支持：
     auto = 推理类模型与标了 noJson 的平台不发，其余发。 */
  function allowJsonMode(model) {
    if (CFG.jsonMode === 'off') return false;
    if (CFG.jsonMode === 'on') return true;
    const p = providerOf();
    if (p && p.noJson) return false;
    return !/reasoner|thinking|^(o\\d|gpt-5)|glm-z1|qwq/i.test(String(model || ''));
  }
  /* 切平台：地址跟着平台走；当前模型不在新平台候选里就换成该平台首选 */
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

CALL_OLD = """    if (!CFG.apiKey) throw new Error('未配置 DeepSeek API Key（设置页填写）');
    const base = String(CFG.baseUrl || DEFAULTS.baseUrl).replace(/\\/+$/, '');
    const model = o.modelOverride || CFG.model || 'deepseek-chat';
    const body = {
      model: model,
      messages: messages,
      temperature: typeof o.temperature === 'number'
        ? o.temperature
        : (typeof CFG.temperature === 'number' ? CFG.temperature : 0),
      max_tokens: o.maxTokens || 2048,
      stream: false,
    };
    if (o.json && !/reasoner/i.test(model)) {
      body.response_format = { type: 'json_object' };
    }
"""

CALL_NEW = """    if (!CFG.apiKey) throw new Error('未配置 API Key（设置页填写，当前平台：' + providerLabel(CFG.provider) + '）');
    const base = String(CFG.baseUrl || DEFAULTS.baseUrl).replace(/\\/+$/, '');
    const model = o.modelOverride || CFG.model || 'deepseek-chat';
    const body = {
      model: model,
      messages: messages,
      stream: false,
    };
    // v1.3.0：按模型适配 temperature（null = 这一项不发）
    const temp = typeof o.temperature === 'number'
      ? o.temperature
      : (typeof CFG.temperature === 'number' ? CFG.temperature : 0);
    const useTemp = adaptTemperature(model, temp);
    if (useTemp !== null && useTemp !== undefined) body.temperature = useTemp;
    // v1.3.0：o 系 / gpt-5 只认 max_completion_tokens，其他平台用 max_tokens
    const isNewReasoner = /^(o\\d|gpt-5)/i.test(model);
    body[isNewReasoner ? 'max_completion_tokens' : 'max_tokens'] = o.maxTokens || 2048;
    // v1.3.0：JSON 模式按平台与模型判断，不再只靠 /reasoner/ 一条正则
    if (o.json && allowJsonMode(model)) {
      body.response_format = { type: 'json_object' };
    }
"""

SCHEMA_OLD = """    { k: 'apiKey', label: 'DeepSeek API Key', type: 'password', ph: 'sk-xxxxxxxx' },
    { k: 'baseUrl', label: '接口地址', type: 'text', ph: 'https://api.deepseek.com/v1' },
    { k: 'model', label: '主模型', type: 'select', options: ['deepseek-chat', 'deepseek-reasoner'] },
"""

SCHEMA_NEW = """    { k: 'provider', label: 'API 平台（选完自动填地址与模型）', type: 'provider' },
    { k: 'apiKey', label: 'API Key', type: 'password', ph: 'sk-xxxxxxxx' },
    { k: 'baseUrl', label: '接口地址（可手改，中转站填自己的）', type: 'text', ph: 'https://api.deepseek.com/v1' },
    { k: 'model', label: '主模型（可手填，点输入框看候选）', type: 'model', ph: 'deepseek-chat' },
    { k: 'jsonMode', label: 'JSON 模式（auto=按平台判断）', type: 'select', options: ['auto', 'on', 'off'] },
"""

VERIFY_OLD = """    { k: 'verifyModel', label: '校验模型', type: 'select', options: ['deepseek-reasoner', 'deepseek-chat'] },
"""

VERIFY_NEW = """    { k: 'verifyModel', label: '校验模型（清空=只问主模型一次，不再双模型校验）', type: 'model', ph: 'deepseek-reasoner' },
"""

RENDER_OLD = """      if (f.type === 'select') {
        return `<div class="field"><label>${esc(f.label)}</label>
          <select data-k="${f.k}">${f.options.map((o) => `<option value="${o}" ${CFG[f.k] === o ? 'selected' : ''}>${o}</option>`).join('')}</select></div>`;
      }
"""

RENDER_NEW = RENDER_OLD + """      if (f.type === 'provider') {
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

HANDLER_OLD = """      CFG[k] = v;
      saveCfg();
      if (k === 'showPills') { try { mountPauseBtn(); } catch (err) { /* ignore */ } }
"""

HANDLER_NEW = """      CFG[k] = v;
      saveCfg();
      if (k === 'provider') {
        // v1.3.0：换平台就把地址 / 模型 / 校验模型带过去，并重画面板刷新候选与说明
        applyProviderPreset(String(v));
        buildSettings(root);
        updateStatus();
        log('已切换到平台：' + providerLabel(CFG.provider) + '，接口地址 ' + (CFG.baseUrl || '（空）') + '，主模型 ' + (CFG.model || '（空）'), 'info');
        return;
      }
      if (k === 'showPills') { try { mountPauseBtn(); } catch (err) { /* ignore */ } }
"""

NORMALIZE_OLD = """    const bs = Number(cfg.batchSize);
    cfg.batchSize = Number.isFinite(bs) ? clamp(Math.round(bs), 1, 8) : DEFAULTS.batchSize;
    return cfg;
"""

NORMALIZE_NEW = """    const bs = Number(cfg.batchSize);
    cfg.batchSize = Number.isFinite(bs) ? clamp(Math.round(bs), 1, 8) : DEFAULTS.batchSize;
    // v1.3.0：老配置里没有 provider / jsonMode，补上默认值；地址空着就回默认
    if (!PROVIDER_BY_ID[cfg.provider]) cfg.provider = DEFAULTS.provider;
    if (cfg.jsonMode !== 'on' && cfg.jsonMode !== 'off' && cfg.jsonMode !== 'auto') cfg.jsonMode = DEFAULTS.jsonMode;
    if (typeof cfg.baseUrl !== 'string' || !cfg.baseUrl.trim()) cfg.baseUrl = DEFAULTS.baseUrl;
    cfg.model = String(cfg.model || DEFAULTS.model).trim();
    cfg.verifyModel = String(cfg.verifyModel == null ? '' : cfg.verifyModel).trim();
    return cfg;
"""

TEST_OLD = """          log('API 连接正常：' + String(r).replace(/\\s+/g, ' ').slice(0, 40), 'ok');"""

TEST_NEW = """          log('API 连接正常（' + providerLabel(CFG.provider) + ' / ' + (CFG.model || '?') + '）：' + String(r).replace(/\\s+/g, ' ').slice(0, 40), 'ok');"""

DESC_OLD = "// @description  只保留答题：看到题目就答"
DESC_NEW = ("// @description  支持多家 OpenAI 兼容平台：DeepSeek / 通义千问（百炼）/ Kimi / 智谱 GLM / 豆包方舟 / "
            "混元 / 千帆 / MiniMax / 硅基流动 / OpenAI / OpenRouter / Groq / 自定义中转，模型名可手填。只保留答题：看到题目就答")


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "// @version      1.3.0" in text and "const PROVIDERS = [" in text:
        return text

    # 1. DEFAULTS 加两个配置项
    text = rep(text,
               "    apiKey: '',\n    baseUrl: 'https://api.deepseek.com/v1',",
               "    apiKey: '',\n"
               "    provider: 'deepseek',   // v1.3.0：平台预设 id，切平台自动填地址 / 模型候选\n"
               "    baseUrl: 'https://api.deepseek.com/v1',",
               "defaults-provider")
    text = rep(text,
               "    model: 'deepseek-chat',\n    temperature: 0,",
               "    model: 'deepseek-chat',\n"
               "    temperature: 0,\n"
               "    jsonMode: 'auto',       // v1.3.0：auto=按平台/模型判断是否发 response_format，on=强制，off=不发",
               "defaults-jsonmode")

    # 2. 平台表与适配函数
    text = rep(text, "  function normalizeCfg(cfg) {", PROVIDERS_BLOCK + "  function normalizeCfg(cfg) {",
               "providers-block")

    # 3. normalizeCfg 兜底老配置
    text = rep(text, NORMALIZE_OLD, NORMALIZE_NEW, "normalize")

    # 4. 接口调用层
    text = rep(text, CALL_OLD, CALL_NEW, "call")

    # 5. 设置面板字段
    text = rep(text, SCHEMA_OLD, SCHEMA_NEW, "schema")
    text = rep(text, VERIFY_OLD, VERIFY_NEW, "schema-verify")
    text = rep(text, RENDER_OLD, RENDER_NEW, "render")
    text = rep(text, HANDLER_OLD, HANDLER_NEW, "handler")

    # 6. 测试按钮日志带上平台与模型
    text = rep(text, TEST_OLD, TEST_NEW, "test-log")

    # 7. 版本号 / 描述
    text = rep(text, "// @version      1.2.8", "// @version      1.3.0", "version")
    text = rep(text, "const FALLBACK_VERSION = '1.2.8';", "const FALLBACK_VERSION = '1.3.0';", "fallback-version")
    text = rep(text, DESC_OLD, DESC_NEW, "desc")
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
        print("nothing to do（已是 v1.3.0）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
