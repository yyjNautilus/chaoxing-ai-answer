# -*- coding: utf-8 -*-
"""v1.2.7 字体解密补丁：把旧版"只解一次字体"的实现换成多字体 / 按字体缓存 / 全 hash 优先 / 可导出对照表。

apply(text) -> text
"""
import io
import os

FRAG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frag_fontdecrypt.js")


def _frag():
    with io.open(FRAG, "r", encoding="utf-8") as f:
        return f.read().rstrip("\n")


def _once(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[字体补丁失败] %s 命中 %d 次（应为 1）" % (tag, n))
    return text.replace(old, new)


def replace_block(text, start, end, new):
    i = text.find(start)
    if i < 0:
        raise SystemExit("[字体补丁失败] 找不到块起点：%r" % start[:40])
    j = text.find(end, i + len(start))
    if j < 0:
        raise SystemExit("[字体补丁失败] 找不到块终点：%r" % end[:40])
    return text[:i] + new + text[j:]


def apply(text):
    if "v1.2.7 字体解密核心" in text:
        return text  # 已经打过

    # 1) 去掉全局 decryptTried，保留其余变量
    text = _once(text, """  let decryptTried = false;
  let decryptFailed = false;
  let FONT_TABLE = null;
  let fontTablePromise = null;""", """  let decryptFailed = false;
  let FONT_TABLE = null;
  let fontTablePromise = null;""", "vars")

    # 2) 整段替换 decryptDocument
    text = replace_block(
        text,
        "  async function decryptDocument(doc) {",
        "  /* ======================================================================\n   * 6. 选项选择",
        _frag() + "\n",
    )

    # 3) 调用处带上 force
    text = _once(text, "      await decryptDocument(document);",
                 "      await decryptDocument(document, !!force);", "call")

    # 4) 按可读率标记，而不是"字体解失败就整页标 encrypted"
    text = _once(text,
                 "      if (decryptFailed) qs.forEach((q) => { q.encrypted = true; });",
                 "      // v1.2.7：按每题密文可读率判断，读不出来的题不硬答（乱码硬猜正是答错的主要来源）\n"
                 "      qs.forEach((q) => {\n"
                 "        const rate = legibilityOf(q.el);\n"
                 "        q.legibility = rate;\n"
                 "        if (rate !== null && rate < 0.35) q.encrypted = true;\n"
                 "      });", "legibility")

    # 5) 配置项
    text = _once(text,
                 "    skipAnswered: true,      // 跳过已作答的题",
                 "    skipAnswered: true,      // 跳过已作答的题\n"
                 "    decryptScope: 'auto',    // v1.2.7：auto=有 .font-cxsecret 就只解它，没有就扫题目容器；class=只解带类名的\n"
                 "    fontPlaceholder: true,   // v1.2.7：解不出的加密字符替换成「□」，不再把乱码喂给模型\n"
                 "    skipIllegible: true,     // v1.2.7：题干密文可读率低于 35% 的题不硬答",
                 "cfg")

    text = _once(text,
                 "    { k: 'videoQuiz', label: '视频内弹题也交给 AI（需把 OCS「视频内题目」设为忽略）', type: 'switch' },",
                 "    { k: 'videoQuiz', label: '视频内弹题也交给 AI（需把 OCS「视频内题目」设为忽略）', type: 'switch' },\n"
                 "    { k: 'decryptScope', label: '解密范围', type: 'select', options: ['auto', 'class'] },\n"
                 "    { k: 'fontPlaceholder', label: '解不出的字用「□」占位（不再喂乱码）', type: 'switch' },\n"
                 "    { k: 'skipIllegible', label: '题干可读率过低时不硬答', type: 'switch' },",
                 "schema")

    # 6) 设置页加"导出字形对照图"按钮 + 事件
    text = _once(text,
                 '<button class="btn" id="btn-test" style="margin-top:10px">测试 API 连接</button>',
                 '<button class="btn" id="btn-test" style="margin-top:10px">测试 API 连接</button>\n'
                 '      <button class="btn ghost" id="btn-font-atlas" style="margin-top:8px">导出字形对照图（补字体表用）</button>',
                 "btn")

    text = _once(text,
                 "        setTimeout(() => { tester.textContent = '测试 API 连接'; }, 3500);\n      });\n    }\n",
                 "        setTimeout(() => { tester.textContent = '测试 API 连接'; }, 3500);\n      });\n    }\n\n"
                 "    const atlasBtn = box.querySelector('#btn-font-atlas');\n"
                 "    if (atlasBtn) {\n"
                 "      atlasBtn.addEventListener('click', async () => {\n"
                 "        atlasBtn.textContent = '正在扫描当前页字形…';\n"
                 "        try { await decryptDocument(document, true); } catch (e) { /* ignore */ }\n"
                 "        exportFontAtlas();\n"
                 "        setTimeout(() => { atlasBtn.textContent = '导出字形对照图（补字体表用）'; }, 1500);\n"
                 "      });\n"
                 "    }\n",
                 "btn-event")

    # 7) 答不出的题不硬答
    text = _once(text, """    const todo = questions.filter((q) => {
      if (!o.force && CFG.skipAnswered && qHasAnswerInDom(q)) return false;
      return true;
    });
    if (!todo.length) {""", """    let skippedIllegible = 0;
    const todo = questions.filter((q) => {
      if (!o.force && CFG.skipAnswered && qHasAnswerInDom(q)) return false;
      if (!o.force && CFG.skipIllegible && q.encrypted) { skippedIllegible++; return false; }
      return true;
    });
    if (skippedIllegible) {
      log('有 ' + skippedIllegible + ' 题密文可读率过低（<35%），本轮跳过不硬答；想强制重试点「AI 回答本页题目」', 'warn');
    }
    if (!todo.length) {""", "skip-illegible")

    # 8) 版本号
    text = text.replace("// @version      1.2.6", "// @version      1.2.7")
    text = text.replace("const FALLBACK_VERSION = '1.2.6';", "const FALLBACK_VERSION = '1.2.7';")

    return text


if __name__ == "__main__":
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "学习通答题-精简版.user.js")
    with io.open(path, "r", encoding="utf-8") as f:
        src = f.read()
    out = apply(src)
    if out == src:
        print("nothing to do（已是 v1.2.7）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path)
