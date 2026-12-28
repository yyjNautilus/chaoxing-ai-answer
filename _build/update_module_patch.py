# -*- coding: utf-8 -*-
"""v1.3.2：脚本内置更新检查（私有仓库走 GitHub API 拉 raw，不依赖 @updateURL）。

为什么不用 @updateURL：私有仓库的 raw / 更新地址需要登录，篡改猴自己拉会 401，
所以改成脚本自己用 GM_xmlhttpRequest 请求 api.github.com（Accept: vnd.github.raw），
带用户填的只读令牌，比对远端 @version 与本地版本，有新版就在日志里提示。

改动点：
  1. DEFAULTS 增加 autoUpdate / updateRepo / ghToken；
  2. 插入 checkUpdate()（24 小时节流、手动检查不受限、401/404 各自提示）；
  3. 设置页新增「自动检查更新」「更新仓库」「GitHub 只读令牌」三项 + 「检查更新」按钮；
  4. 启动 3 秒后自动检查一次；版本 1.3.1 → 1.3.2。
apply(text) 幂等。
"""

UPDATE_FUNCS = """  /* ======================================================================
   * v1.3.2 更新检查
   * 私有仓库的更新地址要登录，篡改猴的 @updateURL 拉不动，所以脚本自己问
   * api.github.com（Accept: application/vnd.github.raw 直接拿原文，1MB 以上也能拿）。
   * 令牌只存本机油猴存储，只填 contents:read 就够，别给写权限。
   * ==================================================================== */
  const UPDATE_FILE = '学习通答题-精简版.user.js';
  let updateChecking = false;

  function verArr(v) {
    return String(v || '').split('.').map((x) => parseInt(x, 10) || 0);
  }
  function cmpVer(a, b) {
    const x = verArr(a);
    const y = verArr(b);
    const n = Math.max(x.length, y.length);
    for (let i = 0; i < n; i++) {
      const d = (x[i] || 0) - (y[i] || 0);
      if (d) return d > 0 ? 1 : -1;
    }
    return 0;
  }
  async function checkUpdate(manual) {
    if (updateChecking) return;
    const repo = String(CFG.updateRepo || '').trim().replace(/^https?:\\/\\/github\\.com\\//, '').replace(/\\.git$/, '');
    if (!repo) {
      if (manual) log('更新检查：没填更新仓库（形如 用户名/仓库名）', 'warn');
      return;
    }
    if (!manual) {
      const last = Number(gmGet('lcs_update_last', 0)) || 0;
      if (Date.now() - last < 24 * 3600 * 1000) return; // 一天最多查一次
      gmSet('lcs_update_last', Date.now());
    }
    updateChecking = true;
    const tok = String(CFG.ghToken || gmGet('lcs_gh_token', '') || '').trim();
    const headers = { 'Accept': 'application/vnd.github.raw' };
    if (tok) headers['Authorization'] = 'Bearer ' + tok;
    const url = 'https://api.github.com/repos/' + repo + '/contents/' + encodeURIComponent(UPDATE_FILE) + '?ref=main';
    try {
      const res = await gmRequest({ method: 'GET', url: url, headers: headers, timeout: 30000 });
      if (res.status === 401 || res.status === 403) {
        if (manual) log('更新检查：私有仓库要令牌（设置页填「GitHub 只读令牌」，contents:read 即可）', 'warn');
        return;
      }
      if (res.status === 404) {
        if (manual) log('更新检查：仓库 ' + repo + ' 里没有 ' + UPDATE_FILE + '（仓库名或分支不对？）', 'warn');
        return;
      }
      if (res.status < 200 || res.status >= 300) {
        if (manual) log('更新检查失败：HTTP ' + res.status, 'warn');
        return;
      }
      const m = /^\\/\\/\\s*@version\\s+([\\d.]+)/m.exec(String(res.responseText || '').slice(0, 4000));
      const remoteVer = m ? m[1] : '';
      const cur = FALLBACK_VERSION;
      if (remoteVer && cmpVer(remoteVer, cur) > 0) {
        log('发现新版本 v' + remoteVer + '（当前 v' + cur + '）：在篡改猴里打开本脚本→更新，或喊 AI 把新版文件装上', 'warn');
      } else if (manual) {
        log('已是最新：当前 v' + cur + (remoteVer ? '，仓库里 v' + remoteVer : '，仓库里没读到版本号'), 'ok');
      }
    } catch (e) {
      if (manual) log('更新检查失败：' + (e && e.message || e), 'warn');
    } finally {
      updateChecking = false;
    }
  }

"""

DEFAULTS_OLD = """    cProvider: '', cBaseUrl: '', cApiKey: '', cModel: '',
"""

DEFAULTS_NEW = """    cProvider: '', cBaseUrl: '', cApiKey: '', cModel: '',
    // ---- v1.3.2 更新检查 ----
    autoUpdate: true,                          // 启动后一天一次问 GitHub 有没有新版
    updateRepo: 'yyjNautilus/chaoxing-ai-answer',
    ghToken: '',                               // 只读令牌（contents:read），只存在本机
"""

FUNCS_ANCHOR = "  const SCHEMA = ["
FUNCS_NEW = UPDATE_FUNCS + "  const SCHEMA = ["

SCHEMA_OLD = """    { k: 'jsonMode', label: 'JSON 模式（auto=按平台判断）', type: 'select', options: ['auto', 'on', 'off'] },
"""

SCHEMA_NEW = """    { k: 'jsonMode', label: 'JSON 模式（auto=按平台判断）', type: 'select', options: ['auto', 'on', 'off'] },
    { k: 'autoUpdate', label: '启动后检查更新（一天一次）', type: 'switch' },
    { k: 'updateRepo', label: '更新仓库（用户名/仓库名）', type: 'text', ph: 'yyjNautilus/chaoxing-ai-answer' },
    { k: 'ghToken', label: 'GitHub 只读令牌（私有库才要，contents:read 即可）', type: 'password', ph: 'github_pat_xxxxxxxx' },
"""

BTN_OLD = """    }).join('') + `<button class="btn" id="btn-test" style="margin-top:10px">测试 API 连接</button>
"""
BTN_NEW = """    }).join('') + `<button class="btn" id="btn-test" style="margin-top:10px">测试 API 连接</button>
      <button class="btn ghost" id="btn-update" style="margin-top:8px">检查更新</button>
"""

UPD_HANDLER_ANCHOR = """    const atlasBtn = box.querySelector('#btn-font-atlas');
"""
UPD_HANDLER_NEW = """    const updBtn = box.querySelector('#btn-update');
    if (updBtn) {
      updBtn.addEventListener('click', async () => {
        updBtn.textContent = '检查中…';
        try { await checkUpdate(true); } catch (e) { log('更新检查异常：' + (e && e.message || e), 'warn'); }
        setTimeout(() => { updBtn.textContent = '检查更新'; }, 2200);
      });
    }

    const atlasBtn = box.querySelector('#btn-font-atlas');
"""

BOOT_OLD = """    buildSettings(root);
    } catch (e) {
"""
BOOT_NEW = """    buildSettings(root);
    // v1.3.2：启动后稍等再问一次有没有新版（一天一次，失败静默）
    if (CFG.autoUpdate) setTimeout(() => { try { checkUpdate(false); } catch (e) { /* ignore */ } }, 3000);
    } catch (e) {
"""

VER_OLD = "// @version      1.3.1"
VER_NEW = "// @version      1.3.2"
FB_OLD = "const FALLBACK_VERSION = '1.3.1';"
FB_NEW = "const FALLBACK_VERSION = '1.3.2';"


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次）" % (tag, n))
    return text.replace(old, new, 1)


def apply(text):
    if "// @version      1.3.2" in text and "function checkUpdate" in text:
        return text
    text = rep(text, DEFAULTS_OLD, DEFAULTS_NEW, "defaults")
    text = rep(text, FUNCS_ANCHOR, FUNCS_NEW, "funcs")
    text = rep(text, SCHEMA_OLD, SCHEMA_NEW, "schema")
    text = rep(text, BTN_OLD, BTN_NEW, "button")
    text = rep(text, UPD_HANDLER_ANCHOR, UPD_HANDLER_NEW, "handler")
    text = rep(text, BOOT_OLD, BOOT_NEW, "boot")
    text = rep(text, VER_OLD, VER_NEW, "version")
    text = rep(text, FB_OLD, FB_NEW, "fallback-version")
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
        print("nothing to do（已是 v1.3.2）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path, "lines:", out.count("\n"))
