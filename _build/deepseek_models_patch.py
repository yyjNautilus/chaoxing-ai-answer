# -*- coding: utf-8 -*-
"""v1.3.4：DeepSeek 官方预设改用官方现行模型名（deepseek-flash / deepseek-v4-pro）。

依据 api-docs.deepseek.com（2026-12 核对）：
  * 官方现行模型只有两个：deepseek-flash（= DeepSeek-V4.1-Flash-1214，支持思考/非思考，
    base_url 用 https://api.deepseek.com，1M 上下文、384K 输出）
    和 deepseek-v4-pro（= V4-Pro-0813，2026-09-14 起请求全部路由到 V4.1-Flash 计费）；
  * 旧名 deepseek-chat / deepseek-reasoner 于 2026-07-24 弃用；
  * deepseek-v4-flash / deepseek-v4-flash-vision-exp 仍可调用但已下线，路由到 V4.1-Flash。

改动：
  1. deepseek 预设：label / base / models / verify / note 全部换新，verify 置空
     （两个官方模型的底层已是同一个 V4.1-Flash，同源「查重」无意义，跨家查重要用多通道）；
  2. DEFAULTS：model → deepseek-flash，baseUrl → https://api.deepseek.com，verifyModel → ''；
  3. normalizeCfg：老配置里遗留的 deepseek-chat / deepseek-reasoner 自动迁移，避免 400；
  4. 新增「DeepSeek 思考模式」开关（dsThink: off/on/default）：V4.x 官方默认走思考模式，
     答题用非思考更省更快；只对 api.deepseek.com 上的 deepseek-* 模型发送，别的平台不受影响；
  5. 版本 1.3.3 → 1.3.4。
apply(text) 幂等。
"""

PRESET_OLD = """    { id: 'deepseek', label: 'DeepSeek 官方',
      base: 'https://api.deepseek.com/v1',
      models: ['deepseek-chat', 'deepseek-reasoner'],
      verify: 'deepseek-reasoner',
      note: '官方直连，默认配置就是它；chat 快、reasoner 慢但推理稳。' },
"""

PRESET_NEW = """    { id: 'deepseek', label: 'DeepSeek 官方（deepseek-flash / v4-pro）',
      base: 'https://api.deepseek.com',
      models: ['deepseek-flash', 'deepseek-v4-pro', 'deepseek-v4-flash'],
      verify: '',
      note: '官方现行名：deepseek-flash（V4.1-Flash-1214，快且便宜）与 deepseek-v4-pro（V4-Pro-0813，现已路由到 V4.1-Flash）。老名 deepseek-chat / deepseek-reasoner 已弃用，别再填；想要跨家查重用「多通道」配百炼的 deepseek / kimi / glm。' },
"""

DEFAULTS_OLD = """    baseUrl: 'https://api.deepseek.com/v1',
    model: 'deepseek-chat',
"""

DEFAULTS_NEW = """    baseUrl: 'https://api.deepseek.com',
    model: 'deepseek-flash',
"""

VERIFY_DEFAULT_OLD = """    verifyModel: 'deepseek-reasoner',
"""

VERIFY_DEFAULT_NEW = """    verifyModel: '',         // v1.3.4：官方两个模型底层已是同一个 V4.1-Flash，同源查重没意义
"""

MIGRATE_OLD = """    cfg.model = String(cfg.model || DEFAULTS.model).trim();
    cfg.verifyModel = String(cfg.verifyModel == null ? '' : cfg.verifyModel).trim();
"""

MIGRATE_NEW = """    // v1.3.4：把已弃用的老模型名迁移掉（deepseek-chat / deepseek-reasoner 于 2026-07-24 停用）
    const legacyDs = { 'deepseek-chat': 'deepseek-flash', 'deepseek-reasoner': 'deepseek-v4-pro' };
    cfg.model = String(cfg.model || DEFAULTS.model).trim();
    if (legacyDs[cfg.model]) cfg.model = legacyDs[cfg.model];
    cfg.verifyModel = String(cfg.verifyModel == null ? '' : cfg.verifyModel).trim();
    if (legacyDs[cfg.verifyModel]) cfg.verifyModel = '';   // 校验模型是老名字：清掉，别每批都报 400
"""

FALLBACK_OLD = """    const model = o.modelOverride || CFG.model || 'deepseek-chat';
"""

FALLBACK_NEW = """    const model = o.modelOverride || CFG.model || 'deepseek-flash';
"""

THINK_ANCHOR = """    // v1.3.0：JSON 模式按平台与模型判断，不再只靠 /reasoner/ 一条正则
    if (o.json && allowJsonMode(model)) {
      body.response_format = { type: 'json_object' };
    }
"""

THINK_NEW = """    // v1.3.0：JSON 模式按平台与模型判断，不再只靠 /reasoner/ 一条正则
    if (o.json && allowJsonMode(model)) {
      body.response_format = { type: 'json_object' };
    }
    // v1.3.4：DeepSeek 官方 V4.x 默认开思考模式，答题用非思考更省更快（只对官方地址生效）
    try {
      const baseNow = String(o.baseUrlOverride || CFG.baseUrl || '');
      const dsOfficial = /(^|\\.)api\\.deepseek\\.com/.test(baseNow) || CFG.provider === 'deepseek';
      if (dsOfficial && /^deepseek-/i.test(model) && CFG.dsThink !== 'default') {
        body.thinking = { type: CFG.dsThink === 'on' ? 'enabled' : 'disabled' };
      }
    } catch (e) { /* ignore */ }
"""

DS_DEFAULT_OLD = """    jsonMode: 'auto',       // v1.3.0：auto=按平台/模型判断是否发 response_format，on=强制，off=不发
"""

DS_DEFAULT_NEW = """    jsonMode: 'auto',       // v1.3.0：auto=按平台/模型判断是否发 response_format，on=强制，off=不发
    dsThink: 'off',         // v1.3.4：DeepSeek 官方思考模式 off=非思考（省时省钱）/ on / default=官方默认
"""

DS_SCHEMA_OLD = """    { k: 'jsonMode', label: 'JSON 模式（auto=按平台判断）', type: 'select', options: ['auto', 'on', 'off'] },
"""

DS_SCHEMA_NEW = """    { k: 'jsonMode', label: 'JSON 模式（auto=按平台判断）', type: 'select', options: ['auto', 'on', 'off'] },
    { k: 'dsThink', label: 'DeepSeek 思考模式（off=非思考，答题更省更快）', type: 'select', options: ['off', 'on', 'default'] },
"""

PRIMARY_OLD = """      const primaryModel = CFG.model || 'deepseek-chat';
"""

PRIMARY_NEW = """      const primaryModel = CFG.model || 'deepseek-flash';
"""

VER_OLD = "// @version      1.3.3"
VER_NEW = "// @version      1.3.4"
FB_OLD = "const FALLBACK_VERSION = '1.3.3';"
FB_NEW = "const FALLBACK_VERSION = '1.3.4';"


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "// @version      1.3.4" in text and "deepseek-flash" in text:
        return text
    text = rep(text, PRESET_OLD, PRESET_NEW, "deepseek-preset")
    text = rep(text, DEFAULTS_OLD, DEFAULTS_NEW, "defaults")
    text = rep(text, VERIFY_DEFAULT_OLD, VERIFY_DEFAULT_NEW, "defaults-verify")
    text = rep(text, MIGRATE_OLD, MIGRATE_NEW, "migrate")
    text = rep(text, FALLBACK_OLD, FALLBACK_NEW, "fallback-model")
    text = rep(text, THINK_ANCHOR, THINK_NEW, "thinking")
    text = rep(text, DS_DEFAULT_OLD, DS_DEFAULT_NEW, "ds-default")
    text = rep(text, DS_SCHEMA_OLD, DS_SCHEMA_NEW, "ds-schema")
    text = rep(text, PRIMARY_OLD, PRIMARY_NEW, "primary-model")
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
        print("nothing to do（已是 v1.3.4）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
