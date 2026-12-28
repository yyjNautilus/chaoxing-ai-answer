# -*- coding: utf-8 -*-
"""核对远端 main 上成品脚本的关键头部（版本号 / raw 更新地址）。

用 GitHub contents API + Accept: raw 拿原文（中文文件名必须整名 quote），
只读前 4KB；>1MB 的文件也只有这种方式能拿到原文。
"""

import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, r"D:\my own special applications\PythonTools")
from gitpush import get_token  # noqa: E402

NAME = "学习通答题-精简版.user.js"
URL = ("https://api.github.com/repos/yyjNautilus/chaoxing-ai-answer/contents/"
       + urllib.parse.quote(NAME) + "?ref=main")


def main():
    tok, _ = get_token()
    headers = {"Accept": "application/vnd.github.raw", "User-Agent": "check-remote"}
    if tok:
        headers["Authorization"] = "Bearer " + tok
    # 只读前 4KB 就够看头部；Range 对 contents API 不保证生效，这里照常整取但只解码开头
    req = urllib.request.Request(URL, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        head = r.read(4096).decode("utf-8", "ignore")
    ver = re.search(r"//\s*@version\s+([\d.]+)", head)
    upd = re.search(r"//\s*@updateURL\s+(\S+)", head)
    print("远端 @version  :", ver.group(1) if ver else "未找到")
    print("远端 @updateURL:", upd.group(1) if upd else "未找到")
    if upd:
        print("编码是否正确  :", "OK（精简）" if "%E7%B2%BE%E7%AE%80" in upd.group(1) else "错（简简）")


if __name__ == "__main__":
    main()
