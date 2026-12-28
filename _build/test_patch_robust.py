# -*- coding: utf-8 -*-
"""验证补丁脚本的韧性：模拟"官方新版改了文案、加了配置项"，补丁仍能打上。"""
import os
import shutil
import subprocess
import sys

BASE = r"D:\my own special applications\超星刷课"
# 可用参数指定官方源（OCS 换版本后重打时传新版路径），默认 5.6.3
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "老版", "20261125_1816_源OCS5.6.3_学习通助手OCSr.js")
TMP = os.path.join(BASE, "_build", "_tmp_ocs_new.user.js")

text = open(SRC, encoding="utf-8").read()

# 模拟 1：官方改了那句提示文案
text = text.replace(
    "章节测试自动答题功能已被关闭（在上方菜单栏，超星学习通-课程学习中开启）。",
    "章节测验自动答题未开启（请在课程学习设置里打开）。",
)
# 模拟 2：官方在配置区加了一项新开关
text = text.replace(
    '''          enableHyperlink: {''',
    '''          someNewOption2027: {
            elementClassName: "config-details",
            showIf: "cx.new.study.enables",
            label: "某新增开关",
            attrs: { type: "checkbox", title: "新增" },
            defaultValue: true
          },
          enableHyperlink: {''',
    1,
)

open(TMP, "w", encoding="utf-8", newline="\n").write(text)

OUT_TMP = os.path.join(BASE, "_build", "_tmp_ocs_out.user.js")
r = subprocess.run(["python", os.path.join(BASE, "_build", "patch_ocs.py"), TMP, OUT_TMP],
                   capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
print("patch exit:", r.returncode)

out = OUT_TMP
c = subprocess.run(["node", "--check", out], capture_output=True, text=True)
print("node --check exit:", c.returncode, c.stderr.strip()[:300])

chk = open(out, encoding="utf-8").read()
print("外部答题开关写入:", "externalChapterTest:" in chk)
print("等待分支写入:", "答题协调" in chk)
print("题库屏蔽保险写入:", "题库已临时屏蔽" in chk)
print("原文案已被补丁保留:", "章节测验自动答题未开启" in chk)

os.remove(TMP)
os.remove(OUT_TMP)
