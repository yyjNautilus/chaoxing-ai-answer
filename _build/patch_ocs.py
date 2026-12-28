# -*- coding: utf-8 -*-
"""给 OCS 网课助手打「答题协调」补丁（最小侵入：2 处插入 + 版本号 +1）。

用法：
    python _build\\patch_ocs.py                      # 默认读同目录的 学习通助手-重构版.user.js
    python _build\\patch_ocs.py 某个新版OCS.user.js   # OCS 更新后，把官方新版传进来重新打

v2（2026-11-25）：握手改成「扫 frame 树 + 认准有题目的那个 frame + 宽限期」
  * 旧版只读 OCS 传进来的那一个 win 的 __CX_ANS_ONLY_BOOTED__，而超星的测验常常在更深一层
    的 iframe 里，于是误报「没检测到外部答题脚本」→ 直接跳过，答题脚本根本没机会答。
  * 现在递归扫描 win 及其同源子 frame（最多 4 层），谁有 .TiMu/.questionLi/[qid] 就以谁为准；
    必须有题的那个 frame 里也有外部脚本，才进入等待。
  * 页面加载慢时给 20 秒宽限再判定「没有外部脚本」，不误杀。
  * 状态也优先从 DOM 属性 data-cxa-state / data-cxa-booted 读，跨沙箱也能拿到。

设计要点（为了 OCS 换版本也能重打）：
  * 不按「整段原文」匹配，改按结构定位：
      - 配置项：正则找 `enableChapterTest: {` 这一整块（到同缩进的 `},` 结束）；
      - 分支：只认 `if (!CXProject.scripts.study.cfg.enableChapterTest) {` 这一行。
    官方改文案、加配置项、调缩进都不影响；真找不到就直接报错退出，绝不乱插。
  * 原始文件永不覆盖，输出 学习通助手-重构版_协调版.user.js。
  * 幂等：同一份输入重复跑，输出逐字节一致。
"""
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 源（官方原版）统一放 老版\，成品放根目录
SRC_DIRS = [BASE, os.path.join(BASE, "老版")]
OUT_DIR = BASE


def pick_source():
    """不靠文件名找源文件：认「体积够大 + 有 OCS 头 + 没打过补丁」的那份。"""
    cands = []
    for d in SRC_DIRS:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith((".js", ".user.js")):
                continue
            p = os.path.join(d, f)
            try:
                if os.path.getsize(p) < 500 * 1024:
                    continue
                head = open(p, "rb").read(64 * 1024).decode("utf-8", "ignore")
            except OSError:
                continue
            if "OCS 网课助手" not in head:
                continue
            try:
                body = open(p, "rb").read()
            except OSError:
                continue
            if b"externalChapterTest" in body:      # 已打过补丁的那份
                continue
            cands.append(p)
    if len(cands) == 1:
        return cands[0]
    if len(cands) > 1:
        print("[补丁失败] 目录里有多份看起来像官方原版的 OCS，请用参数指定：")
        for c in cands:
            print("   ", c)
        raise SystemExit(2)
    print("[补丁失败] 目录里没找到官方原版 OCS（>500KB、含「OCS 网课助手」头、未打补丁）")
    print("→ 把官方原版 .user.js 放进", BASE, "或 老版\\，或用参数指定路径。")
    raise SystemExit(2)


def pick_output():
    """优先沿用根目录里已有的「协调版」文件名。"""
    for d in [OUT_DIR, BASE]:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(".js") and "协调版" in f:
                return os.path.join(d, f)
    return os.path.join(OUT_DIR, "学习通助手OCS_协调版.user.js")


SRC = sys.argv[1] if len(sys.argv) > 1 else pick_source()
# 第二个参数可指定输出文件（自测时避免覆盖正式协调版）
OUT = sys.argv[2] if len(sys.argv) > 2 else pick_output()

raw = open(SRC, "rb").read()
HAS_BOM = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
NL = "\r\n" if "\r\n" in text else "\n"
text = text.replace("\r\n", "\n")  # 统一在 LF 上处理，写盘时还原


def die(msg, detail=""):
    print("[补丁失败] " + msg)
    if detail:
        print(detail)
    print("→ 把这份 OCS 文件发我，我按新版结构重新对齐锚点。")
    raise SystemExit(2)


if "externalChapterTest" in text:
    die("源文件里已有 externalChapterTest，你传进来的是已打过补丁的文件",
        "请传官方原版（学习通助手-重构版.user.js）。")

# ---------- 1. 配置项：章节测验交给外部答题脚本（放回「学习设置」，不再新开页签） ----------
# 教训：新开一个 Script 页签会让部分 OCS 版本的配置面板渲染出错（整块 UI 点不动），
# 所以开关放回原有 study.cfg —— 5.6.7 已验证不会破坏面板。
m_cfg = re.search(r"(?m)^([ \t]*)enableChapterTest: \{\n[\s\S]*?^\1\},\n", text)
if not m_cfg:
    die("没找到 enableChapterTest 配置项（OCS 配置区结构可能变了）")

A = m_cfg.group(1)
B, C, D, E = A + "  ", A + "    ", A + "      ", A + "        "

cfg_block = "\n".join([
    f"{A}externalChapterTest: {{",
    f'{B}elementClassName: "config-details",',
    f'{B}label: "把答题交给外部脚本（不再需要题库）",',
    f'{B}attrs: {{ type: "checkbox", title: "开启：OCS 不再要求题库、也不再自己答题（题库在运行时被临时清空），章节测验只等外部脚本答完并提交；关闭则与官方原版完全一致。" }},',
    f"{B}defaultValue: false",
    f"{A}}},",
    "",
])
text = text[:m_cfg.end()] + cfg_block + text[m_cfg.end():]

# ---------- 2. 分支：等外部答题脚本答完再继续 ----------
RE_BR = re.compile(r"(?m)^([ \t]*)if \(!CXProject\.scripts\.study\.cfg\.enableChapterTest\) \{")
if len(RE_BR.findall(text)) != 1:
    die("章节测验分支锚点命中 %d 次（应为 1 次），结构变了，不敢乱插" % len(RE_BR.findall(text)))

m_br = RE_BR.search(text)
A = m_br.group(1)
B, C, D, E = A + "  ", A + "    ", A + "      ", A + "        "

body = "\n".join([
    f"{A}if (!CXProject.scripts.study.cfg.enableChapterTest && CXProject.scripts.study.cfg.externalChapterTest) {{",
    f'{B}/* [cxa 协调] 交给外部答题脚本：扫 win 及其同源子 frame，找到"有题目且外部脚本在里面"的那个 frame，',
    f"{B}   等它把这一节答完/提交后再继续；找不到就按原版逻辑跳过（开关关闭时不走这里） */",
    f"{B}func = async () => {{",
    f"{C}const cxaT0 = Date.now();",
    f"{C}let cxaWaiting = false;",
    f"{C}let cxaHadQ = false;",
    f"{C}const cxaScan = () => {{",
    f'{D}const out = {{ hasQ: false, booted: false, qBooted: false, qState: "", doneMark: false }};',
    f"{D}const walk = (w2, d) => {{",
    f"{D}  if (!w2 || d > 4) return;",
    f"{D}  let booted = false;",
    f'{D}  let state = "";',
    f"{D}  let hasQ = false;",
    f"{D}  let doneMark = false;",
    f"{D}  try {{",
    f"{D}    const de = w2.document && w2.document.documentElement;",
    f'{D}    booted = !!(w2.__CX_ANS_ONLY_BOOTED__ || typeof w2.__CXA_STATE === "string" || (de && de.getAttribute("data-cxa-booted")));',
    f'{D}    state = String(w2.__CXA_STATE || (de && de.getAttribute("data-cxa-state")) || "");',
    f'{D}    hasQ = !!(w2.document && w2.document.querySelector(".TiMu,.questionLi,[qid],.answerCon,.stem_answer,.questionLiWrap"));',
    f'{D}    doneMark = !!(w2.document && w2.document.querySelector(".testTit_status_complete,.mark_answer,.rightAnswerContent")) ||',
    f'{D}      /本次成绩|最终成绩|我的答案|正确答案/.test((w2.document.body && w2.document.body.innerText) || "");',
    f"{D}  }} catch (e) {{",
    f"{D}    return;",
    f"{D}  }}",
    f"{D}  if (booted) out.booted = true;",
    f"{D}  if (doneMark) out.doneMark = true;",
    f"{D}  if (hasQ && !out.hasQ) {{",
    f"{D}    out.hasQ = true;",
    f"{D}    out.qBooted = booted;",
    f"{D}    out.qState = state;",
    f"{D}    out.doneMark = doneMark;",
    f"{D}  }}",
    f"{D}  let n = 0;",
    f"{D}  try {{ n = w2.frames.length; }} catch (e) {{ return; }}",
    f"{D}  for (let i = 0; i < n; i++) walk(w2.frames[i], d + 1);",
    f"{D}}};",
    f"{D}walk(win, 0);",
    f"{D}return out;",
    f"{C}}};",
    f"{C}let cxaBlockedWarned = false;",
    f"{C}while (Date.now() - cxaT0 < 600000) {{",
    f"{D}const s = cxaScan();",
    f"{D}if (s.hasQ) {{",
    f"{E}cxaHadQ = true;",
    f"{E}if (s.doneMark) {{",
    f'{E}  if (cxaWaiting) $msgwc.success("[答题协调] 外部答题脚本已处理完：" + jobName);',
    f"{E}  return;",
    f"{E}}} else if (!s.qBooted) {{",
    f"{E}  if (!cxaBlockedWarned) {{",
    f"{E}    cxaBlockedWarned = true;",
    f'{E}    $msgwc.warn("[答题协调] 题目所在的 iframe 里没有外部答题脚本，本节目录不会替它作答：" + jobName);',
    f'{E}    $console.warn("[答题协调] 题目所在的 iframe 里没有外部答题脚本（可能是脚本没注入该 frame），继续等待，不跳过：" + jobName);',
    f"{E}  }}",
    f"{E}  if (Date.now() - cxaT0 > 180000) {{",
    f'{E}    $console.warn("[答题协调] 题目 frame 里始终没有外部脚本，3 分钟后不再等：" + jobName);',
    f"{E}    return;",
    f"{E}  }}",
    f'{E}}} else if (s.qState === "answered" || s.qState === "submitted") {{',
    f'{E}  if (cxaWaiting) $msgwc.success("[答题协调] 外部答题脚本已处理完：" + jobName);',
    f"{E}  return;",
    f'{E}}} else if (s.qState === "blocked" || s.qState === "noquestions") {{',
    f"{E}  if (!cxaBlockedWarned) {{",
    f"{E}    cxaBlockedWarned = true;",
    f'{E}    $msgwc.warn("[答题协调] 外部答题脚本没识别到题目（状态：" + s.qState + "），本节不会自动提交：" + jobName);',
    f'{E}    $console.warn("[答题协调] 外部答题脚本没识别到题目（状态 " + s.qState + "），本层可能没采集到新版题目 DOM，继续等待：" + jobName);',
    f"{E}  }}",
    f"{E}  if (Date.now() - cxaT0 > 180000) {{",
    f'{E}    $console.warn("[答题协调] 外部脚本 3 分钟都没读到题，不再干等，本节按未完成继续：" + jobName);',
    f"{E}    return;",
    f"{E}  }}",
    f'{E}}} else if (s.qState === "" && Date.now() - cxaT0 > 30000) {{',
    f'{E}  if (!cxaBlockedWarned) {{',
    f'{E}    cxaBlockedWarned = true;',
    f'{E}    $console.warn("[答题协调] 外部脚本没有回状态（已等 30 秒），继续等待，不跳过：" + jobName);',
    f"{E}  }}",
    f"{E}}} else if (!cxaWaiting) {{",
    f"{E}  cxaWaiting = true;",
    f'{E}  $msgwc.info("[答题协调] 等外部答题脚本作答：" + jobName);',
    f'{E}  $console.info("[答题协调] 等外部答题脚本作答：" + jobName);',
    f"{E}}}",
    f"{D}}} else if (cxaHadQ) {{",
    f'{D}  if (cxaWaiting) $msgwc.success("[答题协调] 外部答题脚本已处理完：" + jobName);',
    f"{D}  return;",
    f"{D}}} else {{",
    f"{D}  if (!s.booted && Date.now() - cxaT0 > 20000) {{",
    f'{D}    $console.warn("[答题协调] 没检测到外部答题脚本，按原逻辑跳过：" + jobName);',
    f"{D}    return;",
    f"{D}  }}",
    f"{D}  if (Date.now() - cxaT0 > 60000) {{",
    f"{D}    if (!cxaBlockedWarned) {{",
    f"{D}      cxaBlockedWarned = true;",
    f'{D}      $console.warn("[答题协调] 页面里没发现题目（新版 DOM 可能采集不到），继续等待，不跳过：" + jobName);',
    f"{D}    }}",
    f"{D}  }}",
    f"{D}  if (!cxaWaiting && s.booted) {{",
    f"{D}    cxaWaiting = true;",
    f'{D}    $msgwc.info("[答题协调] 等外部答题脚本作答：" + jobName);',
    f'{D}    $console.info("[答题协调] 等外部答题脚本作答：" + jobName);',
    f"{D}  }}",
    f"{D}}}",
    f"{D}await $.sleep(1000);",
    f"{C}}}",
    f'{C}$msgwc.warn("[答题协调] 等外部答题脚本超时（10 分钟），本节未完成，继续往下走：" + jobName);',
    f"{B}}};",
    f"{A}}} else if (!CXProject.scripts.study.cfg.enableChapterTest) {{",
])
text = text[:m_br.start()] + body + text[m_br.end():]

# ---------- 2.5 外部答题模式下，静默「题库未配置」提示 ----------
# 只掐「提示」这一个出口（全脚本的题库空提示都走它），不改它的启动逻辑，
# 保证开关关闭时与原版 100% 一致。
ANCHOR_WARN = "  const answerWrapperEmptyWarning = lib.cors.defineTopFunction((duration) => {"
if text.count(ANCHOR_WARN) != 1:
    die("题库提示函数锚点命中 %d 次（应为 1 次）" % text.count(ANCHOR_WARN))
guard = ANCHOR_WARN + "\n" + "\n".join([
    "    // [外部答题补丁] 开关打开时由外部脚本负责答题，这里不再要求题库、也不弹提示",
    "    try {",
    "      if (CXProject.scripts.study && CXProject.scripts.study.cfg.externalChapterTest) {",
    '        $console.info("[外部答题] 已接管答题，跳过「题库未配置」提示");',
    "        return;",
    "      }",
    "    } catch (e) { /* ignore */ }",
])
text = text.replace(ANCHOR_WARN, guard, 1)

# ---------- 2.6 硬保险：外部答题模式下把题库清空，官方答题流程彻底不进 ----------
# OCS 所有答题 worker 的入口判断都是「answererWrappers 为空就直接 return」，
# 所以只要在 getWorkOptions 这个唯一出口把题库清空，官方那套就不再运行。
ANCHOR_WO = """            getWorkOptions: () => {
              const workOptions = JSON.parse(JSON.stringify(this.cfg));
              workOptions.answererWrappers = workOptions.answererWrappers.filter(
                (aw) => this.cfg.disabledAnswererWrapperNames.find((daw) => daw === aw.name) === void 0
              );
              return workOptions;"""
if text.count(ANCHOR_WO) != 1:
    die("getWorkOptions 锚点命中 %d 次（应为 1 次）" % text.count(ANCHOR_WO))
guard_wo = ANCHOR_WO.replace("              return workOptions;", "\n".join([
    "              // [外部答题补丁] 开关打开时清空题库：所有答题流程都会在入口处直接返回，",
    "              // 官方「题库→作答→提交」这条链路完全不运行（关掉开关则行为与原版一致）",
    "              try {",
    "                if (CXProject.scripts.study && CXProject.scripts.study.cfg.externalChapterTest) {",
    "                  if (workOptions.answererWrappers.length) {",
    '                    $console.info("[外部答题] 题库已临时屏蔽（" + workOptions.answererWrappers.length + " 个配置不参与答题）");',
    "                  }",
    "                  workOptions.answererWrappers = [];",
    "                }",
    "              } catch (e) { /* ignore */ }",
    "              return workOptions;",
]))
text = text.replace(ANCHOR_WO, guard_wo, 1)

# ---------- 3. 版本号末位递增，确保篡改猴认成更新（内容没变就不动） ----------
def vt(s):
    return tuple(int(x) for x in re.findall(r"\d+", s))


def strip_ver(s):
    return re.sub(r"(?m)^//\s*@version\s+[\d.]+\s*$", "", s, count=1).replace("\r\n", "\n")


floor = ()
if os.path.exists(OUT):
    exist = open(OUT, encoding="utf-8", errors="ignore").read()
    if strip_ver(exist) == strip_ver(text):
        old_ver = re.search(r"(?m)^//\s*@version\s+([\d.]+)", exist)
        print("内容与现有协调版完全一致，不重写：" + OUT)
        print("版本   :", old_ver.group(1) if old_ver else "?")
        raise SystemExit(0)
    old_ver = re.search(r"(?m)^//\s*@version\s+([\d.]+)", exist)
    if old_ver:
        floor = vt(old_ver.group(1))

m_ver = re.search(r"(?m)^(//\s*@version\s+[\d.]+\.)(\d+)\s*$", text)
if not m_ver:
    die("没找到 @version 行，无法定位版本号")
head, last = m_ver.group(1), int(m_ver.group(2))
last += 1
while (vt(head) + (last,)) <= floor:
    last += 1
text = text[:m_ver.start()] + f"{head}{last}" + text[m_ver.end():]

# ---------- 写盘 ----------
text = text.replace("\n", NL)
data = text.encode("utf-8")
if HAS_BOM:
    data = b"\xef\xbb\xbf" + data

# 改前备份：覆盖已有协调版之前，先留一份副本（统一进 老版\，时间戳在前）
if os.path.exists(OUT):
    import shutil, datetime
    old_dir = os.path.join(BASE, "老版")
    os.makedirs(old_dir, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = os.path.join(old_dir, ts + "_备份OCS_学习通助手OCS_协调版.txt")
    shutil.copy2(OUT, bak)
    print("改前备份:", bak)

open(OUT, "wb").write(data)

print("源文件 :", SRC)
print("输出   :", OUT)
print("版本   :", re.search(r"(?m)^//\s*@version\s+([\d.]+)", text).group(1),
      "| 体积:", len(data), "| 行数:", text.count(NL))
