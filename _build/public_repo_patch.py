# -*- coding: utf-8 -*-
"""仓库转公开后的收尾改动（随 v1.3.4 一起发）。

1. 头部加 @updateURL / @downloadURL 指向 GitHub raw：
   仓库已经 public，raw 不再需要登录，篡改猴「检查更新」可以直接用
   （脚本内的 API 检测仍然保留，raw 被墙时它是备胎；两者互不影响）。
2. 「GitHub 只读令牌」字段的说明改成「公开库留空即可」，免得别人以为必须配令牌。
apply(text) 幂等。
"""

RAW = ("https://raw.githubusercontent.com/yyjNautilus/chaoxing-ai-answer/main/"
       "%E5%AD%A6%E4%B9%A0%E9%80%9A%E7%AD%94%E9%A2%98-%E7%AE%80%E7%AE%80%E7%89%88.user.js")

HEADER_OLD = """// @run-at       document-start
// ==/UserScript=="""

HEADER_NEW = """// @updateURL    %s
// @downloadURL  %s
// @run-at       document-start
// ==/UserScript==""" % (RAW, RAW)

TOKEN_OLD = """{ k: 'ghToken', label: 'GitHub 只读令牌（私有库才要，contents:read 即可）', type: 'password', ph: 'github_pat_xxxxxxxx' },"""

TOKEN_NEW = """{ k: 'ghToken', label: 'GitHub 只读令牌（仓库已公开，留空即可；私有库才需要 contents:read）', type: 'password', ph: '公开库留空' },"""


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "@updateURL" in text and "留空即可" in text:
        return text
    text = rep(text, HEADER_OLD, HEADER_NEW, "header-update-url")
    text = rep(text, TOKEN_OLD, TOKEN_NEW, "gh-token-label")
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
        print("nothing to do")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
