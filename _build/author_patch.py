# -*- coding: utf-8 -*-
"""v1.4.6：把署名改成仓库主人（yyjNautilus），并补 homepage/support 地址。

注意：@namespace 故意不改 —— 篡改猴用 @name+@namespace 识别「是不是同一个脚本」，
改掉它会把新版当成另一个脚本装进来，和已装的旧版并存，出现两份面板同时答题。

用法：python _build/author_patch.py
"""
import os
import shutil
import sys
import time

TARGET = r"D:\my own special applications\超星刷课\学习通答题-精简版.user.js"
BAK_DIR = r"D:\my own special applications\超星刷课\老版"
OLD_VER = "1.4.5"
NEW_VER = "1.4.6"

OLD_AUTHOR = "// @author       Little Code Sauce\n// @license      MIT"
NEW_AUTHOR = ("// @author       yyjNautilus\n"
              "// @copyright    2026 yyjNautilus\n"
              "// @license      MIT\n"
              "// @homepageURL  https://github.com/yyjNautilus/chaoxing-ai-answer\n"
              "// @supportURL   https://github.com/yyjNautilus/chaoxing-ai-answer/issues")


def need(text, anchor, label):
    n = text.count(anchor)
    if n != 1:
        raise SystemExit("[锚点异常] %s 出现 %d 次（应为 1），中止" % (label, n))


def main():
    with open(TARGET, "r", encoding="utf-8-sig") as f:
        src = f.read()

    if "// @author       yyjNautilus" in src:
        print("署名已经是 yyjNautilus，跳过")
        return 0

    need(src, OLD_AUTHOR, "author/license 两行")
    need(src, "// @version      " + OLD_VER, "@version 头")
    need(src, "const FALLBACK_VERSION = '" + OLD_VER + "'", "FALLBACK_VERSION")

    os.makedirs(BAK_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    bak = os.path.join(BAK_DIR, "%s_改前备份%s_%s" % (stamp, OLD_VER, os.path.basename(TARGET)))
    shutil.copy2(TARGET, bak)
    print("备份:", bak)

    out = src.replace(OLD_AUTHOR, NEW_AUTHOR, 1)
    out = out.replace("// @version      " + OLD_VER, "// @version      " + NEW_VER, 1)
    out = out.replace("const FALLBACK_VERSION = '" + OLD_VER + "'", "const FALLBACK_VERSION = '" + NEW_VER + "'", 1)

    if out == src:
        raise SystemExit("没有发生替换，中止")
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(out)
    print("已写入:", TARGET, os.path.getsize(TARGET), "字节；版本", NEW_VER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
