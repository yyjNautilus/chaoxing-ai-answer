# -*- coding: utf-8 -*-
"""把人工/视觉模型识别出来的补充字形指纹合并进 table.json。

用法：
  1. 在题目页点「导出字形对照图（补字体表用）」，会下载 .png + .json；
  2. 把图发给 AI 助手，得到 { "md5": "字", ... } 形式的映射（键用 json 里的 md5 全值）；
  3. 保存为 _build/font_extra.json，运行本脚本（或直接跑 assemble.py，会先合并再构建）。

font_extra.json 支持两种键：
  { "md5full": "字" }          完整 32 位 md5（推荐，无碰撞）
  { "md5tail": "字" }          只给后 8 位时也能用，但可能与旧条目冲突
"""
import io
import json
import os
import shutil
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(BASE, "_build")
TABLE = os.path.join(BUILD, "table.json")
EXTRA = os.path.join(BUILD, "font_extra.json")
ARCHIVE = os.path.join(BASE, "老版")


def merge():
    if not os.path.exists(EXTRA):
        print("没有 font_extra.json，跳过")
        return 0
    with io.open(EXTRA, "r", encoding="utf-8") as f:
        extra = json.load(f)
    if not isinstance(extra, dict) or not extra:
        print("font_extra.json 为空或格式不对")
        return 0

    with io.open(TABLE, "r", encoding="utf-8") as f:
        table = json.load(f)

    ts = time.strftime("%Y%m%d_%H%M%S")
    if not os.path.exists(ARCHIVE):
        os.makedirs(ARCHIVE)
    shutil.copyfile(TABLE, os.path.join(ARCHIVE, ts + "_备份指纹表_table.json"))

    added = 0
    conflicts = 0
    for k, v in extra.items():
        if not isinstance(k, str) or len(k) < 6:
            continue
        ch = str(v)
        cp = ord(ch[0])
        keys = []
        if len(k) == 32:
            keys = [k, k[24:]]
        elif len(k) == 8:
            keys = [k]
        else:
            continue
        for kk in keys:
            if kk in table:
                if int(table[kk]) != cp:
                    conflicts += 1
                    print("冲突：%s 已有 %r，跳过 %r" % (kk, table[kk], ch))
                continue
            table[kk] = cp
            added += 1

    with io.open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(table, f, ensure_ascii=False, separators=(",", ":"))
    print("合并完成：新增 %d 个键，冲突 %d 个；表共 %d 条" % (added, conflicts, len(table)))
    print("下一步：python _build\\assemble.py 重新生成脚本，再在篡改猴里覆盖安装")
    return added


if __name__ == "__main__":
    merge()
