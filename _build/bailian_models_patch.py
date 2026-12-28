# -*- coding: utf-8 -*-
"""v1.3.3：按账号实际开通的模型更新「阿里云百炼（通义千问）」预设的候选列表。

用户 2026-12-28 贴出的百炼模型清单里，大语言模型（能答题的）有：
  qwen3.8-max / qwen3.8-27b / qwen4-max / qwen4-35b-a3b / qwen3.8-flash /
  qwen3.8-2.4t-a95b / qwen3-vl-plus / qwen3.5-ocr / qwen-flash-character /
  qwen-mt-plus / qwen-mt-flash / qwen-mt-lite / gui-plus / decision-model /
  tongyi-xiaomi-analysis-pro / tongyi-xiaomi-analysis-flash /
  deepseek-v4-pro-0813 / deepseek-v4.1-flash / deepseek-v4.1-flash-1214 /
  kimi-k3.1-pro / glm-5.4
视觉 / 语音 / 向量类（qwen-image-*、wanx-*、qwen-audio-*、cosyvoice-*、*-embedding、
*-rerank、omni 系列）不参与答题，不列进候选。

排序原则：通用主力在前 → 第三方（deepseek / kimi / glm）→ 专用（OCR / 图文 / 翻译 / 分析）。
校验模型默认给 deepseek-v4.1-flash：同一个 Key，但换了一家模型，双模型校验更有意义。

版本 1.3.2 → 1.3.3；apply(text) 幂等。
"""

OLD = """    { id: 'bailian', label: '阿里云百炼（通义千问）',
      base: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      models: ['qwen-plus', 'qwen-max', 'qwen-turbo', 'qwen3-max', 'qwen-long', 'qwq-plus'],
      verify: 'qwen-max',
      note: '百炼的 OpenAI 兼容入口，Key 用 DashScope 的 sk- 开头 Key。' },
"""

NEW = """    { id: 'bailian', label: '阿里云百炼（通义千问 / 含 deepseek·kimi·glm）',
      base: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      models: ['qwen3.8-max', 'qwen3.8-27b', 'qwen4-max', 'qwen4-35b-a3b', 'qwen3.8-flash',
               'qwen3.8-2.4t-a95b',
               'deepseek-v4-pro-0813', 'deepseek-v4.1-flash', 'deepseek-v4.1-flash-1214',
               'kimi-k3.1-pro', 'glm-5.4',
               'qwen3-vl-plus', 'qwen3.5-ocr', 'decision-model', 'gui-plus',
               'tongyi-xiaomi-analysis-pro', 'tongyi-xiaomi-analysis-flash', 'qwen-flash-character',
               'qwen-mt-plus', 'qwen-mt-flash', 'qwen-mt-lite'],
      verify: 'deepseek-v4.1-flash',
      note: '百炼一个 Key 就能调 qwen / deepseek / kimi / glm 四家，跨模型查重最省事。带 -mt- 的是翻译专用、qwen3.5-ocr 是 OCR、qwen3-vl-plus 是图文模型，答题通常用不上；候选可手改。' },
"""

VER_OLD = "// @version      1.3.2"
VER_NEW = "// @version      1.3.3"
FB_OLD = "const FALLBACK_VERSION = '1.3.2';"
FB_NEW = "const FALLBACK_VERSION = '1.3.3';"


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "qwen3.8-max" in text and "// @version      1.3.3" in text:
        return text
    text = rep(text, OLD, NEW, "bailian")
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
        print("nothing to do（已是 v1.3.3）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
