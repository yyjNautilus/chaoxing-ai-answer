# -*- coding: utf-8 -*-
"""扫一遍仓库全部历史提交，找真实密钥形态（不是占位符那种）。

用法：python _build/scan_secrets.py [仓库路径]
输出：命中的 提交:文件:行 与内容；只有占位符时会明确说「干净」。
"""

import io
import re
import subprocess
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\my own special applications\git\chaoxing-ai-answer"

PATTERNS = [
    ("OpenAI/DeepSeek/百炼 风格 sk-", re.compile(r"sk-[A-Za-z0-9_\-]{20,}")),
    ("GitHub 经典令牌", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}")),
    ("GitHub 细粒度令牌", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("AWS AK", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}")),
    ("Bearer 头里的长令牌", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}")),
    ("apiKey 赋值里的长串", re.compile(r"""apiKey['"]?\s*[:=]\s*['"]([^'"]{16,})['"]""")),
    ("token 赋值里的长串", re.compile(r"""(?:^|[^A-Za-z])token['"]?\s*[:=]\s*['"]([^'"]{20,})['"]""", re.I)),
]

# 已知的占位符 / 测试假值：命中它们不算泄露
ALLOW = {
    "sk-xxxxxxxx", "sk-test", "sk-xxxx", "sk-1234567890",
    "github_pat_xxxxxxxx", "ghp_xxxxxxxx",
}


def main():
    revs = subprocess.run(["git", "-C", REPO, "rev-list", "--all"],
                          capture_output=True, text=True, check=True).stdout.split()
    print("提交数：", len(revs))
    dirty = []
    for rev in revs:
        # 每个提交里所有文件的 diff（新增行以 + 开头）
        diff = subprocess.run(["git", "-C", REPO, "show", "--format=", "--unified=0", rev],
                              capture_output=True, text=True, errors="replace").stdout
        for line in diff.split("\n"):
            if not line.startswith("+"):
                continue
            body = line[1:]
            for name, pat in PATTERNS:
                for m in pat.finditer(body):
                    hit = m.group(0)
                    val = m.group(1) if m.groups() else hit
                    if val.strip() in ALLOW or re.fullmatch(r"[xs]+|x{6,}", val.strip() or "x"):
                        continue
                    dirty.append((rev[:7], name, hit.strip()))
    if not dirty:
        print("干净：没有任何真实密钥形态（只有 sk-xxxxxxxx / github_pat_xxxxxxxx / sk-test 这类占位符）")
        return
    print("发现可疑命中：")
    seen = set()
    for rev, name, hit in dirty:
        key = (name, hit)
        if key in seen:
            continue
        seen.add(key)
        print("  %s  [%s]  %s" % (rev, name, hit))


if __name__ == "__main__":
    main()
