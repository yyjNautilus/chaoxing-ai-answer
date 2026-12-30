# -*- coding: utf-8 -*-
"""v1.4.5 补丁：让「别人也能装上、也能更新」

1. 安装/更新地址不再只押 GitHub raw：镜像清单按本机实测排序
   raw 直连 → ghproxy.net（支持 Range 分段）→ gh-proxy.com → jsDelivr CDN。
2. 版本探测不再只问 api.github.com（国内常被 RST）：先按镜像读文件头 4KB 取 @version，
   拿不到才回退 GitHub API。
3. 下载器同步用这套清单，jsDelivr 用 gh/<repo>@main/<file> 形式。

用法：python _build/public_channel_patch.py
"""
import os
import re
import shutil
import sys
import time

TARGET = r"D:\my own special applications\超星刷课\学习通答题-精简版.user.js"
BAK_DIR = r"D:\my own special applications\超星刷课\老版"
OLD_VER = "1.4.4"
NEW_VER = "1.4.5"

NEW_MIRRORS = """  const UPDATE_MIRRORS = ['', 'https://ghproxy.net/', 'https://gh-proxy.com/'];
  const UPDATE_JSDELIVR = 'https://cdn.jsdelivr.net/gh/';
  const UPDATE_SEGMENTS = 8;"""

OLD_MIRRORS = """  const UPDATE_MIRRORS = ['', 'https://gh-proxy.com/', 'https://ghproxy.net/'];
  const UPDATE_SEGMENTS = 8;"""

OLD_MIRROR_FN = """  function updateMirrorUrls(url) {
    const out = [];
    UPDATE_MIRRORS.forEach((p) => out.push(p ? p.replace(/\\/+$/, '') + '/' + url : url));
    return out.filter((u, i) => out.indexOf(u) === i);
  }"""

NEW_MIRROR_FN = """  function updateMirrorUrls(repo) {
    const r = String(repo || '').trim();
    const f = encodeURIComponent(UPDATE_FILE);
    const raw = 'https://raw.githubusercontent.com/' + r + '/main/' + f;
    const list = [];
    UPDATE_MIRRORS.forEach((p) => list.push({
      label: p ? (String(p).split('/')[2] || '镜像') : 'GitHub 直连',
      url: p ? String(p).replace(/\\/+$/, '') + '/' + raw : raw,
    }));
    list.push({ label: 'jsDelivr', url: UPDATE_JSDELIVR + r + '@main/' + f });
    return list;
  }

  /* v1.4.5：按镜像读文件头 4KB 拿远端 @version（不依赖 api.github.com，国内更稳） */
  async function probeRemoteVersion(repo) {
    const list = updateMirrorUrls(repo);
    for (let i = 0; i < list.length; i++) {
      try {
        const res = await gmBinary(list[i].url, { 'Range': 'bytes=0-4000' }, 20000);
        if (res.status !== 200 && res.status !== 206) continue;
        const txt = new TextDecoder('utf-8').decode(toU8(res.response));
        const m = /@version\\s+([\\d.]+)/.exec(txt);
        if (m) return { ver: m[1], from: list[i].label, url: list[i].url };
      } catch (e) { /* 试下一个镜像 */ }
    }
    return null;
  }"""

OLD_DL_HEAD = """    const base = 'https://raw.githubusercontent.com/' + repo + '/main/' + encodeURIComponent(UPDATE_FILE);
    const urls = updateMirrorUrls(base);"""

NEW_DL_HEAD = """    const urls = updateMirrorUrls(repo);"""

OLD_DL_LOOP = """      for (const u of urls) {
        const label = u === base ? 'GitHub 直连' : ((u.split('/')[2] || '镜像'));"""

NEW_DL_LOOP = """      for (const item of urls) {
        const u = item.url;
        const label = item.label;"""

OLD_CHECK_TRY = """    try {
      const res = await gmRequest({ method: 'GET', url: url, headers: headers, timeout: 30000 });"""

NEW_CHECK_TRY = """    try {
      // v1.4.5：先按镜像读文件头拿版本，拿不到再回退 GitHub API
      const head = await probeRemoteVersion(repo);
      if (head && head.ver) {
        const cur0 = FALLBACK_VERSION;
        if (cmpVer(head.ver, cur0) > 0) {
          log('发现新版本 v' + head.ver + '（当前 v' + cur0 + '，来源 ' + head.from +
            '）：点下面「下载并安装更新（直连+镜像+分段）」', 'warn');
        } else if (manual) {
          log('已是最新：当前 v' + cur0 + '，源上 v' + head.ver + '（来源 ' + head.from + '）', 'ok');
        }
        return;
      }
      const res = await gmRequest({ method: 'GET', url: url, headers: headers, timeout: 30000 });"""


def need(text, anchor, label):
    n = text.count(anchor)
    if n != 1:
        raise SystemExit("[锚点异常] %s 出现 %d 次（应为 1），中止，不写文件" % (label, n))


def main():
    with open(TARGET, "r", encoding="utf-8-sig") as f:
        src = f.read()

    if "v1.4.5：按镜像读文件头" in src:
        print("已经打过 v1.4.5 补丁，跳过")
        return 0

    head_anchor = "// @version      " + OLD_VER
    fb_anchor = "const FALLBACK_VERSION = '" + OLD_VER + "'"

    need(src, head_anchor, "@version 头")
    need(src, fb_anchor, "FALLBACK_VERSION")
    need(src, OLD_MIRRORS, "镜像常量")
    need(src, OLD_MIRROR_FN, "updateMirrorUrls")
    need(src, OLD_DL_HEAD, "下载器 url 构造")
    need(src, OLD_DL_LOOP, "下载器循环")
    need(src, OLD_CHECK_TRY, "checkUpdate 请求首行")

    os.makedirs(BAK_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    bak = os.path.join(BAK_DIR, "%s_改前备份%s_%s" % (stamp, OLD_VER, os.path.basename(TARGET)))
    shutil.copy2(TARGET, bak)
    print("备份:", bak)

    out = src
    out = out.replace(head_anchor, "// @version      " + NEW_VER, 1)
    out = out.replace(fb_anchor, "const FALLBACK_VERSION = '" + NEW_VER + "'", 1)
    out = out.replace(OLD_MIRRORS, NEW_MIRRORS, 1)
    out = out.replace(OLD_MIRROR_FN, NEW_MIRROR_FN, 1)
    out = out.replace(OLD_DL_HEAD, NEW_DL_HEAD, 1)
    out = out.replace(OLD_DL_LOOP, NEW_DL_LOOP, 1)
    out = out.replace(OLD_CHECK_TRY, NEW_CHECK_TRY, 1)

    # 下载器里 success 后的日志带上来源
    out = out.replace(
        "            log('更新下载：' + label + '（第 ' + attempt + ' 次）', 'info');",
        "            log('更新下载：' + label + '（第 ' + attempt + ' 次）', 'info');",
    )

    if out == src:
        raise SystemExit("没有发生替换，中止")
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(out)
    print("已写入:", TARGET, os.path.getsize(TARGET), "字节；版本", NEW_VER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
