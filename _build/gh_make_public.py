# -*- coding: utf-8 -*-
"""把 yyjNautilus/chaoxing-ai-answer 从 private 改成 public（或改回来）。

用法：
  python _build/gh_make_public.py            # 改成公开
  python _build/gh_make_public.py --private  # 改回私有
  python _build/gh_make_public.py --check    # 只查当前可见性

令牌沿用 PythonTools/gitpush.py 的取法（环境变量 GITHUB_TOKEN → Windows 凭据管理器）。
"""

import io
import json
import os
import sys
import urllib.request

sys.path.insert(0, r"D:\my own special applications\PythonTools")
from gitpush import get_token  # noqa: E402

OWNER = "yyjNautilus"
REPO = "chaoxing-ai-answer"
API = "https://api.github.com"


def _req(url, tok, method="GET", payload=None):
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, method=method, data=data, headers={
        "Authorization": "Bearer " + tok,
        "User-Agent": "gh-visibility",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    tok, src = get_token()
    if not tok:
        raise SystemExit("没拿到 GitHub 令牌：" + str(src))
    print("令牌来源：", src)

    url = "%s/repos/%s/%s" % (API, OWNER, REPO)
    info = _req(url, tok)
    print("当前：private=%s  html_url=%s" % (info.get("private"), info.get("html_url")))

    if "--check" in sys.argv:
        return

    want_private = "--private" in sys.argv
    if bool(info.get("private")) == want_private:
        print("已经是目标状态，不用改。")
        return

    info = _req(url, tok, method="PATCH", payload={"private": want_private})
    print("已更新：private=%s  html_url=%s  默认分支=%s"
          % (info.get("private"), info.get("html_url"), info.get("default_branch")))
    raw = "https://raw.githubusercontent.com/%s/%s/main/%%E5%%AD%%A6%%E4%%B9%%A0%%E9%%80%%9A%%E7%%AD%%94%%E9%%A2%%98-%%E7%%AE%%80%%E7%%AE%%80%%E7%%89%%88.user.js" % (OWNER, REPO)
    print("raw 下载地址（公开后免登录）：\n  " + raw)


if __name__ == "__main__":
    main()
