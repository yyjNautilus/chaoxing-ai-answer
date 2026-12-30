# -*- coding: utf-8 -*-
"""v1.4.4 补丁：把「校园网自动连接助手 CampusNet」的更新下载策略搬进答题脚本。

策略（与 CampusNet 1.4.0 一致）：
  1. 直连 GitHub → 失败按镜像兜底（gh-proxy.com / ghproxy.net），每个地址重试一次；
  2. 文件 ≥1MB 走 8 段 Range 并发，服务器不认 Range 就回退单连接；
  3. 下完校验字节数与脚本头（==UserScript== / @version），不符丢弃重下。

用法：python _build/update_downloader_patch.py
"""
import os
import re
import shutil
import sys
import time

TARGET = r"D:\my own special applications\超星刷课\学习通答题-精简版.user.js"
BAK_DIR = r"D:\my own special applications\超星刷课\老版"
OLD_VER = "1.4.3"
NEW_VER = "1.4.4"

# ---------------------------------------------------------------- 新代码块
NEW_CODE = r"""  /* ======================================================================
   * v1.4.4 内置更新下载器（策略照搬「校园网自动连接助手 CampusNet」）
   *   直连 GitHub → 镜像兜底（gh-proxy / ghproxy）→ 每个地址失败重试一次
   *   ≥1MB 走 8 段 Range 并发；服务器不认分段就回退单连接
   *   下完校验字节数与脚本头，不符丢弃重下
   * 浏览器不允许脚本静默替换已装的用户脚本，所以流程是：
   *   下载 + 校验 + 存成 .user.js → 篡改猴弹安装页（或把文件拖进浏览器）点安装
   * ==================================================================== */
  const UPDATE_MIRRORS = ['', 'https://gh-proxy.com/', 'https://ghproxy.net/'];
  const UPDATE_SEGMENTS = 8;
  const UPDATE_MIN_SEG_BYTES = 1024 * 1024;
  let updateDownloading = false;

  function updateMirrorUrls(url) {
    const out = [];
    UPDATE_MIRRORS.forEach((p) => out.push(p ? p.replace(/\/+$/, '') + '/' + url : url));
    return out.filter((u, i) => out.indexOf(u) === i);
  }

  function gmBinary(url, headers, timeout) {
    return new Promise((resolve, reject) => {
      if (typeof GM_xmlhttpRequest !== 'function') {
        reject(new Error('没有 GM_xmlhttpRequest'));
        return;
      }
      GM_xmlhttpRequest({
        method: 'GET',
        url: url,
        headers: headers || {},
        responseType: 'arraybuffer',
        timeout: timeout || 60000,
        onload: (res) => resolve(res),
        onerror: () => reject(new Error('网络错误')),
        ontimeout: () => reject(new Error('超时')),
      });
    });
  }

  function toU8(buf) {
    if (!buf) return new Uint8Array(0);
    if (buf instanceof Uint8Array) return buf;
    if (buf instanceof ArrayBuffer) return new Uint8Array(buf);
    try { return new Uint8Array(buf); } catch (e) { return new Uint8Array(0); }
  }

  function headerNum(headers, name) {
    const m = new RegExp('(?:^|[\r\n])\\s*' + name + '\\s*:\\s*(\\d+)', 'i').exec(String(headers || ''));
    return m ? Number(m[1]) : 0;
  }

  async function segmentsFetch(url, total) {
    const parts = [];
    const chunk = Math.ceil(total / UPDATE_SEGMENTS);
    let got = 0;
    for (let i = 0; i < UPDATE_SEGMENTS; i++) {
      const s = i * chunk;
      const e = Math.min(total - 1, s + chunk - 1);
      if (s > e) break;
      const res = await gmBinary(url, { 'Range': 'bytes=' + s + '-' + e }, 90000);
      const buf = toU8(res.response);
      if (res.status === 200) return toU8(res.response);   // 服务器不认 Range，直接整份
      if (res.status !== 206) throw new Error('第' + (i + 1) + '段 HTTP ' + res.status);
      const want = e - s + 1;
      if (buf.byteLength !== want) throw new Error('第' + (i + 1) + '段字节数不符 ' + buf.byteLength + '/' + want);
      parts.push(buf);
      got += buf.byteLength;
      if ((i + 1) % 2 === 0 || i === UPDATE_SEGMENTS - 1) {
        log('更新下载进度：' + Math.round(got / total * 100) + '%', 'info');
      }
    }
    const all = new Uint8Array(total);
    let off = 0;
    parts.forEach((p) => { all.set(p, off); off += p.byteLength; });
    if (off !== total) throw new Error('合并后字节数不符 ' + off + '/' + total);
    return all;
  }

  async function fetchScriptFrom(url) {
    const probe = await gmBinary(url, { 'Range': 'bytes=0-0' }, 25000);
    if (probe.status === 200) {
      const t = new TextDecoder('utf-8').decode(toU8(probe.response));
      if (t.slice(0, 400).indexOf('==UserScript==') < 0) throw new Error('下载内容不是脚本（可能被拦成登录/拦截页）');
      return t;
    }
    if (probe.status !== 206) throw new Error('探测 HTTP ' + probe.status);
    const cr = /bytes\s+\d+-\d+\/(\d+)/i.exec(String(probe.responseHeaders || ''));
    const total = cr ? Number(cr[1]) : headerNum(probe.responseHeaders, 'content-length');
    if (!total) throw new Error('读不到文件大小');
    let u8all;
    if (total >= UPDATE_MIN_SEG_BYTES) {
      u8all = await segmentsFetch(url, total);
    } else {
      const res = await gmBinary(url, {}, 90000);
      u8all = toU8(res.response);
      if (u8all.byteLength !== total) throw new Error('字节数不符 ' + u8all.byteLength + '/' + total);
    }
    const text = new TextDecoder('utf-8').decode(u8all);
    if (text.slice(0, 400).indexOf('==UserScript==') < 0) throw new Error('下载内容不是脚本（可能被拦成登录/拦截页）');
    return text;
  }

  function installUpdateFile(text) {
    const blob = new Blob([text], { type: 'text/javascript;charset=utf-8' });
    const burl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = burl;
    a.download = UPDATE_FILE;
    a.style.display = 'none';
    (document.body || document.documentElement).appendChild(a);
    a.click();
    setTimeout(() => {
      try { URL.revokeObjectURL(burl); } catch (e) { /* ignore */ }
      try { a.remove(); } catch (e) { /* ignore */ }
    }, 60000);
  }

  async function downloadUpdate() {
    if (updateDownloading) return '';
    const repo = String(CFG.updateRepo || '').trim().replace(/^https?:\/\/github\.com\//, '').replace(/\.git$/, '');
    if (!repo) { log('下载更新：没填更新仓库（设置页「更新仓库」）', 'warn'); return ''; }
    updateDownloading = true;
    const base = 'https://raw.githubusercontent.com/' + repo + '/main/' + encodeURIComponent(UPDATE_FILE);
    const urls = updateMirrorUrls(base);
    let lastErr = null;
    try {
      for (const u of urls) {
        const label = u === base ? 'GitHub 直连' : ((u.split('/')[2] || '镜像'));
        for (let attempt = 1; attempt <= 2; attempt++) {
          try {
            log('更新下载：' + label + '（第 ' + attempt + ' 次）', 'info');
            const text = await fetchScriptFrom(u);
            const m = /^\/\/\s*@version\s+([\d.]+)/m.exec(text.slice(0, 4000));
            const rv = m ? m[1] : '';
            if (!rv) throw new Error('内容里没有 @version');
            if (cmpVer(rv, FALLBACK_VERSION) < 0) throw new Error('拿到的是旧版 v' + rv);
            log('更新下载完成：v' + rv + '（' + Math.round(text.length / 1024) + ' KB），已存进「下载」目录；' +
              '篡改猴弹安装页就点『安装』，没弹就把文件拖进浏览器', 'ok');
            installUpdateFile(text);
            return rv;
          } catch (e) {
            lastErr = e;
            log('该地址失败：' + (e && e.message || e) + ' → 换下一个', 'warn');
          }
        }
      }
    } finally {
      updateDownloading = false;
    }
    throw lastErr || new Error('所有地址都失败');
  }
"""


def need(text: str, anchor: str, label: str) -> None:
    n = text.count(anchor)
    if n != 1:
        raise SystemExit("[锚点异常] %s 出现 %d 次（应为 1 次），中止，不写文件" % (label, n))


def main() -> int:
    with open(TARGET, "r", encoding="utf-8-sig") as f:
        src = f.read()

    head_anchor = "// @version      " + OLD_VER
    fb_anchor = "const FALLBACK_VERSION = '" + OLD_VER + "'"
    decl_anchor = ("  const UPDATE_FILE = '学习通答题-精简版.user.js';\n"
                   "  let updateChecking = false;\n")
    log_anchor = "：在篡改猴里打开本脚本→更新，或喊 AI 把新版文件装上"
    btn_anchor = ('        <button type="button" class="btn ghost" data-act="check-update">检查脚本更新</button>\n')
    handler_anchor = "      if (act === 'check-update') {\n"

    need(src, head_anchor, "@version 头")
    need(src, fb_anchor, "FALLBACK_VERSION")
    need(src, decl_anchor, "UPDATE_FILE 声明块")
    need(src, log_anchor, "发现新版本提示语")
    need(src, btn_anchor, "检查更新按钮")
    need(src, handler_anchor, "check-update 处理器")

    if "v1.4.4 内置更新下载器" in src:
        print("已经打过 v1.4.4 补丁，跳过")
        return 0

    # 备份
    os.makedirs(BAK_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    bak = os.path.join(BAK_DIR, "%s_改前备份%s_%s" % (stamp, OLD_VER, os.path.basename(TARGET)))
    shutil.copy2(TARGET, bak)
    print("备份:", bak)

    out = src
    # 1. 版本号
    out = out.replace(head_anchor, "// @version      " + NEW_VER, 1)
    out = out.replace(fb_anchor, "const FALLBACK_VERSION = '" + NEW_VER + "'", 1)
    # 2. 插入下载器主体（紧跟在 UPDATE_FILE 声明后）
    out = out.replace(decl_anchor, decl_anchor + "\n" + NEW_CODE, 1)
    # 3. 发现新版后的提示改成指向新按钮
    out = out.replace(log_anchor, "：点下面「下载并安装更新」（直连+镜像+8 段并发），或喊 AI 把新版文件装上", 1)
    # 4. UI 新增按钮
    out = out.replace(
        btn_anchor,
        btn_anchor + '        <button type="button" class="btn ghost" data-act="download-update" style="margin-top:8px">下载并安装更新（直连+镜像+分段）</button>\n',
        1,
    )
    # 5. 点击处理器
    handler = (
        "      if (act === 'download-update') {\n"
        "        btn.disabled = true;\n"
        "        const oldText = btn.textContent;\n"
        "        btn.textContent = '下载中…（看日志）';\n"
        "        try {\n"
        "          const v = await downloadUpdate();\n"
        "          if (v) btn.textContent = '已下载 v' + v;\n"
        "        } catch (err) {\n"
        "          log('更新下载失败：' + (err && err.message || err), 'error');\n"
        "        } finally {\n"
        "          setTimeout(() => { btn.disabled = false; btn.textContent = oldText; }, 2500);\n"
        "        }\n"
        "        return;\n"
        "      }\n\n"
    )
    out = out.replace(handler_anchor, handler + handler_anchor, 1)

    if out == src:
        raise SystemExit("没有发生任何替换，中止")
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(out)
    print("已写入:", TARGET, "大小", os.path.getsize(TARGET))
    print("版本:", NEW_VER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
