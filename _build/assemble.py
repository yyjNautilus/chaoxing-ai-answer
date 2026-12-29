# -*- coding: utf-8 -*-
"""把 1.0.16 备份里「答题相关」的代码区间，与新写的精简骨架拼成新脚本。

只做拼接 + 少量定点替换，不手抄旧代码，避免抄错。
"""
import io
import os

BASE = r"D:\my own special applications\超星刷课"
SRC = os.path.join(BASE, "老版", "20261118_1627_源1.0.16_篡改猴脚本_改前备份.txt")
BUILD = os.path.join(BASE, "_build")
OUT = os.path.join(BASE, "学习通答题-精简版.user.js")

with io.open(SRC, "r", encoding="utf-8") as f:
    lines = f.read().split("\n")  # 0-based list


def cut(a, b):
    """1-based inclusive 行区间"""
    return "\n".join(lines[a - 1 : b])


def frag(name):
    with io.open(os.path.join(BUILD, name), "r", encoding="utf-8") as f:
        return f.read().rstrip("\n")


# ---- 先合并人工补充的字形指纹（有 _build/font_extra.json 才生效）----
import sys as _sys
_sys.path.insert(0, BUILD)
import merge_font_extra
merge_font_extra.merge()

# ---- 内嵌字体指纹表（原来是从 www.forestpolice.org 在线拉取）----
import json

with io.open(os.path.join(BUILD, "table.json"), "r", encoding="utf-8") as f:
    TABLE = json.load(f)
TABLE_JSON = json.dumps(TABLE, ensure_ascii=False, separators=(",", ":"))
CHUNK = 480
chunks = [TABLE_JSON[i:i + CHUNK] for i in range(0, len(TABLE_JSON), CHUNK)]

FONT_BLOCK = [
    "",
    "  /* ---------- 字形指纹表（已内嵌，不再联网）----------",
    "   * 原来源：https://www.forestpolice.org/ttf/2.0/table.json（个人站，证书不规范、",
    "   * 随时可能停服）。为了不再弹跨域授权、断网与站点挂掉时也能解密，直接把快照",
    "   * 内嵌进脚本。表结构：{\"字形路径 md5 后 8 位\": 真实字符码位}，共 "
    + str(len(TABLE)) + " 条。",
    "   * 要更新：替换 _build/table.json，重新跑 _build/assemble.py 即可。 */",
    "  const FONT_TABLE_JSON =",
]
for i, c in enumerate(chunks):
    sep = "+" if i < len(chunks) - 1 else ";"
    FONT_BLOCK.append("    '" + c + "'" + sep)
FONT_BLOCK += [
    "",
    "  function loadFontTable() {",
    "    if (FONT_TABLE) return Promise.resolve(FONT_TABLE);",
    "    if (fontTablePromise) return fontTablePromise;",
    "    fontTablePromise = (async () => {",
    "      try {",
    "        FONT_TABLE = JSON.parse(FONT_TABLE_JSON);",
    "        return FONT_TABLE;",
    "      } catch (e) {",
    "        log('内嵌字体表解析失败（脚本可能被截断），解密将降级：' + e.message, 'warn');",
    "        return null;",
    "      }",
    "    })();",
    "    return fontTablePromise;",
    "  }",
    "",
]
FONT_BLOCK = "\n".join(FONT_BLOCK)


parts = [
    frag("frag0_header.js"),
    cut(32, 106),      # 0. 基础工具 + 「1. 配置」标题
    frag("frag1_cfg.js"),   # 精简后的 DEFAULTS / normalizeCfg
    cut(157, 200),     # gmGet / gmSet / CFG 载入 / saveCfg / reloadCfg
    cut(217, 232),     # CACHE（答案缓存）
    frag("frag2_pause.js"),  # 总闸（重写：独立消息协议）
    cut(304, 329),     # 2. 运行状态 & 日志
    cut(331, 430),     # 3. DeepSeek 调用 + PROMPT + extractJson
    cut(432, 687),     # 4. 题目解析
    cut(689, 981),     # 5. 字体解密（前半：TTF 解析 / 字形指纹 / md5）
    FONT_BLOCK,        # 内嵌字体表 + 本地版 loadFontTable
    cut(1004, 1080),   # 5. 字体解密（后半：decryptDocument）
    cut(1081, 1249),   # 6. 选项选择 & 填答
    cut(1251, 1489),   # 7. AI 答题（双模型 / 置信度 / 拟人节奏）+ qHasAnswerInDom
    cut(1491, 1529),   # 8. 提交
    cut(2203, 2240),   # 提交确认弹窗（原本在章节模块里，答题要用）
    frag("frag3_main.js"),   # 9. 答题主流程（含「下一页」）
    frag("frag4_ui.js"),     # 10. UI
    frag("frag5_boot.js"),   # 11. 启动
]

text = "\n".join(parts) + "\n"

# ---- 定点替换 ----
def replace_once(t, old, new, tag):
    n = t.count(old)
    if n != 1:
        raise SystemExit("[补丁失败] %s 命中 %d 次（应为 1 次），源文件可能已变化" % (tag, n))
    return t.replace(old, new)


text = replace_once(text, "const FALLBACK_VERSION = '1.0.16';", "const FALLBACK_VERSION = '1.2.6';", "version")

# ---- v1.1.5：低置信度从「留空」改为「最多重答 5 次取众数」 ----
text = replace_once(text, """    // === 低置信度答案留空，不硬填 ===
    const threshold = Number(CFG.confThreshold);
    if (Number.isFinite(threshold) && threshold > 0) {
      Array.from(primary.keys()).forEach((id) => {
        const item = primary.get(id);
        if (item && item.confidence < threshold) {
          primary.delete(id);
          conflicts.add(id);
          log('第 ' + (id + 1) + ' 题置信度 ' + item.confidence.toFixed(2) + ' 低于 ' + threshold.toFixed(2) + '，已留空', 'warn');
        }
      });
    }
""", """    // === 低置信度：不直接留空，标出来交给 answerAll 做「多答投票」 ===
    const lowconf = new Set();
    const threshold = Number(CFG.confThreshold);
    if (Number.isFinite(threshold) && threshold > 0) {
      Array.from(primary.keys()).forEach((id) => {
        const item = primary.get(id);
        if (item && item.confidence < threshold) {
          lowconf.add(id);
          log('第 ' + (id + 1) + ' 题置信度 ' + item.confidence.toFixed(2) + ' 低于 ' + threshold.toFixed(2) + '，进入重答投票', 'warn');
        }
      });
    }
""", "lowconf")

text = replace_once(text, """    map.__conflicts = conflicts;
    return map;""", """    map.__conflicts = conflicts;
    map.__lowconf = lowconf;
    return map;""", "lowconf-export")

text = replace_once(text, """      const need = pending.filter((q) => !q.answer.length && !skipRetry.has(q));
      if (need.length) {
        let remaining = need.slice();
        for (let attempt = 0; attempt < 2 && remaining.length; attempt++) {
          if (attempt > 0) await humanPause(2500, 6500);
          try {
            const map = await askBatch(remaining);
            const conflicts = (map && map.__conflicts) || new Set();
            const stillMissing = [];
            remaining.forEach((q, idx) => {
              const ans = map.get(idx);
              if (ans && ans.length) {
                q.answer = ans;
                q.ok = true;
                CACHE[qCacheKey(q)] = ans;
                cacheSaveSoon();
              } else {
                if (conflicts.has(idx)) skipRetry.add(q);
                stillMissing.push(q);
              }
            });
            remaining = stillMissing.filter((q) => !skipRetry.has(q));
            state.stats.asked++;
          } catch (err) {
            log('AI 请求失败（第 ' + (attempt + 1) + ' 次）：' + err.message, 'error');
            if (attempt === 0) await sleep(1200);
          }
        }
        const blank = need.filter((q) => !q.answer.length);
        if (blank.length) {
          log('本批有 ' + blank.length + ' 题双模型冲突或置信度不足，保持空白等待人工确认', 'warn');
        }
      }
""", """      const need = pending.filter((q) => !q.answer.length && !skipRetry.has(q));
      if (need.length) {
        // 高置信度：第一轮直接采用。
        // 低置信度：不删答案，改成最多 5 轮重复作答、取票数最多的答案；
        //           打平则退回主模型第一轮的答案（用户指定）。
        const VOTE_MAX = 5;
        let remaining = need.slice();
        const toVote = new Set();
        const tally = new Map();   // q -> Map(答案key -> 票数)
        const firstAns = new Map(); // q -> 第一轮答案
        for (let attempt = 0; attempt < VOTE_MAX && remaining.length; attempt++) {
          if (attempt > 0) await humanPause(2500, 6500);
          try {
            const map = await askBatch(remaining);
            const conflicts = (map && map.__conflicts) || new Set();
            const lowconf = (map && map.__lowconf) || new Set();
            const nextRound = [];
            remaining.forEach((q, idx) => {
              const ans = map.get(idx);
              if (!ans || !ans.length) {
                if (conflicts.has(idx)) skipRetry.add(q); // 双模型冲突：沿用原逻辑，留空不硬填
                nextRound.push(q);
                return;
              }
              if (!firstAns.has(q)) firstAns.set(q, ans);
              if (attempt === 0 && !lowconf.has(idx)) {
                q.answer = ans;
                q.ok = true;
                CACHE[qCacheKey(q)] = ans;
                cacheSaveSoon();
                return;
              }
              toVote.add(q);
              let t = tally.get(q);
              if (!t) { t = new Map(); tally.set(q, t); }
              if (!q.__voteAns) q.__voteAns = new Map();
              const key2 = normalizeAnswerArr(ans);
              t.set(key2, (t.get(key2) || 0) + 1);
              if (!q.__voteAns.has(key2)) q.__voteAns.set(key2, ans);
              if (attempt + 1 < VOTE_MAX) nextRound.push(q);
            });
            remaining = nextRound;
            state.stats.asked++;
            // 已经出现绝对多数（> 剩余轮次数）就没必要再问，省时间省钱
            if (attempt >= 1 && remaining.every((q) => {
              const t = tally.get(q);
              let best = 0, total = 0;
              if (t) t.forEach((n) => { best = Math.max(best, n); total += n; });
              return best > total - best + (VOTE_MAX - attempt - 1);
            })) break;
          } catch (err) {
            log('AI 请求失败（第 ' + (attempt + 1) + ' 次）：' + err.message, 'error');
            if (attempt === 0) await sleep(1200);
          }
        }
        // 结算：票数最多者胜；平票用主模型第一轮答案
        Array.from(toVote).forEach((q) => {
          const t = tally.get(q) || new Map();
          let bestKey = '', bestN = -1, tie = false;
          t.forEach((n, k) => {
            if (n > bestN) { bestN = n; bestKey = k; tie = false; }
            else if (n === bestN) tie = true;
          });
          let ans = bestN > 0 ? (q.__voteAns && q.__voteAns.get(bestKey)) : null;
          let how = '投票 ' + bestN + ' 票（共 ' + t.size + ' 种答案）';
          if (!ans) {
            ans = firstAns.get(q) || null;
            how = '没有有效票，退回首轮答案';
          } else if (tie) {
            ans = firstAns.get(q) || ans;
            how = '最高票平票，按主模型首轮答案';
          }
          if (ans && ans.length) {
            q.answer = ans;
            q.ok = true;
            CACHE[qCacheKey(q)] = ans;
            cacheSaveSoon();
            log('第 ' + ((q.index || 0) + 1) + ' 题重答投票：' + how + ' → ' + ans.join(' / '), 'info');
          }
        });
        const blank = need.filter((q) => !q.answer.length);
        if (blank.length) {
          log('本批有 ' + blank.length + ' 题重答 ' + VOTE_MAX + ' 轮仍没有可用答案（多为双模型冲突），保持空白待人工确认', 'warn');
        }
      }
""", "vote")

# ---- v1.2.5：双模型冲突不再一律留空 —— 默认按主模型答案填入（设置里可关）----
text = replace_once(text, """            primary.delete(idx);
            conflicts.add(idx);
            conflict++;
            log('第 ' + (idx + 1) + ' 题双模型答案不一致，已留空待人工确认', 'warn');
""", """            if (CFG.dualConflictFill) {
              // v1.2.5：冲突照样采纳主模型答案。原来一律留空，只要两个模型对同一句
              // 半乱码题干的理解稍有差别，这题就永远是空白，页面也就永远不翻页不提交。
              conflict++;
              log('第 ' + (idx + 1) + ' 题双模型答案不一致，按主模型答案填入（建议复核）', 'warn');
              return;
            }
            primary.delete(idx);
            conflicts.add(idx);
            conflict++;
            log('第 ' + (idx + 1) + ' 题双模型答案不一致，已留空待人工确认', 'warn');
""", "conflict-fill")

text = replace_once(text, "（保留主模型），冲突/留空 ' + conflict + ' 题",
                    "（保留主模型），冲突 ' + conflict + ' 题", "conflict-log-label")

# 冲突题已裁决（填或留空），本轮内不再重问，别再为同一题连烧 5 轮 API
text = replace_once(text, """              if (!ans || !ans.length) {
                if (conflicts.has(idx)) skipRetry.add(q); // 双模型冲突：沿用原逻辑，留空不硬填
                nextRound.push(q);
                return;
              }
""", """              if (!ans || !ans.length) {
                // v1.2.5：冲突已裁决（填或留空），本轮不再重复请求
                if (conflicts.has(idx)) { skipRetry.add(q); return; }
                nextRound.push(q);
                return;
              }
""", "conflict-skip-retry")

# ---- v1.2.2：新版 UI（li 选项）解析 ----
text = replace_once(text, """    const optEls = $$('[class*="before-after"]', el).filter((o) => {
      // 排除包裹整个选项区的容器
      return !o.querySelector('[class*="before-after"]');
    });

    const options = optEls.map((o, i) => {
      const tEl = o.querySelector('.fl.after') || o.querySelector('.after') || o;
      const raw = textOf(tEl);
      return {
        label: optionLabelFromElement(o, raw, i),
        text: stripOptionLabel(raw),
        raw: raw,
        el: o,
        input: o.querySelector('input'),
      };
    }).filter((o) => o.text);""", """    let optEls = $$('[class*="before-after"]', el).filter((o) => {
      // 排除包裹整个选项区的容器
      return !o.querySelector('[class*="before-after"]');
    });

    // v1.2.2：新版 UI（ul.Zy_ulTop.qtDetail > li > i + a）没有 before-after 包装，
    // 直接用 li 当选项。否则 options 为空，整题被当成「解析失败」而放弃作答。
    if (!optEls.length) {
      const ul = el.querySelector('.qtDetail') || el.querySelector('.Zy_ulTop') || el.querySelector('ul');
      if (ul) optEls = $$('li', ul).filter((li) => textOf(li).trim().length > 0);
    }

    const options = optEls.map((o, i) => {
      const isLi = String(o.tagName || '').toUpperCase() === 'LI';
      const tEl = isLi
        ? (o.querySelector('a') || o)
        : (o.querySelector('.fl.after') || o.querySelector('.after') || o);
      const raw = textOf(tEl);
      let label;
      if (isLi) {
        const iEl = o.querySelector('i');
        label = (iEl ? textOf(iEl) : '').replace(/[、.．,，)）]\\s*$/g, '').trim() || String.fromCharCode(65 + i);
      } else {
        label = optionLabelFromElement(o, raw, i);
      }
      return {
        label: label,
        anchor: isLi ? o.querySelector('a') : null,
        cls0: String(o.className || ''),
        acls0: isLi ? String((o.querySelector('a') || {}).className || '') : '',
        text: stripOptionLabel(raw),
        raw: raw,
        el: o,
        input: o.querySelector('input'),
      };
    }).filter((o) => o.text);""", "timu-li-options")

# ---- v1.2.2：点选判定兼容新版 li（点的是 a，选中会改 class） ----
text = replace_once(text, """    const el = opt.el;
    try {
      el.click();
      if (isOptionChecked(opt)) return true;""", """    const el = opt.el;
    const target = opt.anchor || el;
    try {
      target.click();
      if (isOptionChecked(opt)) return true;
      if (target !== el) { el.click(); if (isOptionChecked(opt)) return true; }""", "click-anchor")

text = replace_once(text, """    if (el.getAttribute('aria-checked') === 'true') return true;""", """    if (el.getAttribute('aria-checked') === 'true') return true;
    // 新版 li 选项：没有 input，选中靠 class 变化
    if (opt.cls0 != null && opt.cls0 !== '' && String(el.className || '') !== opt.cls0) return true;
    if (opt.anchor && opt.acls0 != null && String(opt.anchor.className || '') !== opt.acls0) return true;""", "checked-classdiff")

# ---- v1.1.5：解析失败的题不再被静默丢掉 ----
text = replace_once(text, """    const viable = groups
      .map((list) => list.filter((q) => q && (
        q.options.length > 0 || q.type === 'blank' || q.type === 'short'
      )))
      .sort((a, b) => b.length - a.length);

    // 同一页面可能混有第三方扩展插入的旧题容器；优先使用有效题目最多的一组。
    return viable.find((list) => list.length > 0) || [];""", """    // 同一页面可能混有第三方扩展插入的旧题容器；优先使用「可作答题目最多」的一组。
    // 注意：选中该组后要连解析失败的题一起返回（否则它们会被静默丢弃、
    // 既不填也不报，表现为「有题没写就交卷」）。
    const ranked = groups
      .map((list) => {
        const items = list.filter((q) => !!q);
        const score = items.filter((q) => q.options.length > 0 || q.type === 'blank' || q.type === 'short').length;
        return { items, score };
      })
      .sort((a, b) => b.score - a.score);

    const best = ranked.find((x) => x.score > 0) || ranked.find((x) => x.items.length > 0);
    return best ? best.items : [];""", "collect-unknown")

text = text.replace(
    "  // （兜底常量由合并脚本 _do_merge.py 注入，保证面板显示与实际版本一致）\n", ""
)
text = text.replace(
    "  // v1.0.16：双模型“冲突才留空”、低置信度留空、拟人节奏随机停顿、跳章随机延迟",
    "  // v1.1.1：只答题 + 内嵌字体指纹表（不再联网）；双模型“冲突才留空”、低置信度留空、拟人节奏随机停顿",
)
text = text.replace(
    "  window.__CX_ANS_ONLY_BOOTED__ = true;\n  /*",
    "  window.__CX_ANS_ONLY_BOOTED__ = true;\n\n  /*",
)
# 不再需要远程地址常量
text = text.replace(
    "  const FONT_TABLE_URL = 'https://www.forestpolice.org/ttf/2.0/table.json';\n", ""
)

# ---- v1.2.6：视频内弹题（.ans-videoquiz）也交给 AI 作答 ----
VQ_MODULE = frag("frag_videoquiz.js")
text = replace_once(text, """  function collectQuestions(doc) {
    const root = doc || document;
    const groups = [];""", VQ_MODULE + """
  function collectQuestions(doc) {
    const root = doc || document;
    // 视频弹题优先级最高：它会把播放器暂停住，必须马上答
    if (CFG.videoQuiz !== false) {
      const vq = collectVideoQuiz(root);
      if (vq.length) return vq;
    }
    const groups = [];""", "videoquiz-module")

text = replace_once(text,
    "    blockSubmitOnUnknown: true, // 有题解析失败（选项/题干读不到）时不自动提交，避免空着交卷",
    "    blockSubmitOnUnknown: true, // 有题解析失败（选项/题干读不到）时不自动提交，避免空着交卷\n"
    "    videoQuiz: true,         // v1.2.6：视频内弹题（.ans-videoquiz）也交给 AI 答，并把 OCS「视频内题目」设为忽略",
    "videoquiz-default")

text = replace_once(text,
    "    { k: 'blockSubmitOnUnknown', label: '有题识别失败时禁止自动提交', type: 'switch' },",
    "    { k: 'blockSubmitOnUnknown', label: '有题识别失败时禁止自动提交', type: 'switch' },\n"
    "    { k: 'videoQuiz', label: '视频内弹题也交给 AI（需把 OCS「视频内题目」设为忽略）', type: 'switch' },",
    "videoquiz-schema")

_n_sel = text.count("querySelectorAll('.TiMu, .questionLi, [qid]')")
if _n_sel != 3:
    raise SystemExit("[补丁失败] 题目选择器命中 %d 次（应为 3 次）" % _n_sel)
text = text.replace("querySelectorAll('.TiMu, .questionLi, [qid]')",
                    "querySelectorAll('.TiMu, .questionLi, [qid], .ans-videoquiz')")

text = replace_once(text,
    "document.querySelector('.TiMu, .questionLi, [qid], .answerCon')",
    "document.querySelector('.TiMu, .questionLi, [qid], .answerCon, .ans-videoquiz')",
    "videoquiz-bootstate")

text = replace_once(text,
    "  const submittedNotified = new Set();",
    "  const submittedNotified = new Set();\n"
    "  // v1.2.6：视频弹题的去重 / 失败退避\n"
    "  const vqDone = new Set();\n"
    "  let vqBackoffKey = '';\n"
    "  let vqBackoffUntil = 0;",
    "videoquiz-vars")

text = replace_once(text, "      const key = pageKey(qs);", """      // ---- v1.2.6：视频弹题：答完立刻提交 + 继续播放，不翻页、不交卷 ----
      if (qs.length && qs[0].mode === 'videoquiz') {
        const vkey = 'vq|' + qs.map((q) => qCacheKey(q)).join('||');
        if (Date.now() < vqBackoffUntil && vqBackoffKey === vkey) {
          cxaState('blocked');
          return; // 刚失败过，退避期内不重复烧 API
        }
        if (vqDone.has(vkey)) { cxaState('answered'); return; } // 已经处理完，等页面自己收遮罩

        state.questions = qs;
        renderQuestions();
        log('检测到视频弹题：' + String(qs[0].stem || '').slice(0, 40) + '（' + qs.length + ' 题），交给 AI 作答', 'info');

        await answerAll(qs, { force: true });
        if (qs.some((q) => !qHasAnswerInDom(q))) {
          vqBackoffKey = vkey;
          vqBackoffUntil = Date.now() + 20000;
          log('视频弹题没答上（AI 没给出可用答案，或选项点不中），视频会保持暂停；可手动作答，脚本 20 秒后再试', 'warn');
          cxaState('blocked');
          return;
        }
        await finishVideoQuiz(qs[0]);
        vqDone.add(vkey);
        cxaState('answered');
        return;
      }

      const key = pageKey(qs);""", "videoquiz-branch")

text = replace_once(text,
    """      if (!qs.length) {
        log('本层文档没有识别到题目（题目可能在子页面里，点「AI 回答本页题目」会把指令转给子页面）', 'info');
        cxaState('noquestions'); // 明确告诉协调方「我没读到题」，不要当成答完了
        return;
      }""",
    """      if (!qs.length) {
        log('本层文档没有识别到题目（题目可能在子页面里，点「AI 回答本页题目」会把指令转给子页面）', 'info');
        // 视频帧答完弹题后遮罩会被页面收走，这层其实已经没活干了，别再报 noquestions
        cxaState(vqDone.size ? 'answered' : 'noquestions'); // 明确告诉协调方「我没读到题」，不要当成答完了
        return;
      }""", "videoquiz-noquestions")

# ---- v1.2.7：字体解密重写（多字体 / 按字体缓存 / 全 hash 优先 / 字形对照表导出） ----
import sys as _sys
_sys.path.insert(0, BUILD)
import font_v127_patch
text = font_v127_patch.apply(text)

# ---- v1.2.8：子 iframe 题目回传顶层，面板显示章节测验题目 ----
import panel_v128_patch
text = panel_v128_patch.apply(text)

# ---- v1.3.0：接口层扩成多平台预设（DeepSeek / 千问 / Kimi / 智谱 / 豆包 / 混元 / 千帆 / MiniMax / …） ----
import model_providers_patch
text = model_providers_patch.apply(text)

# ---- v1.3.1：多通道答题（A 主 + B/C 并行投票）+ 本地模型平台 ----
import multi_channel_patch
text = multi_channel_patch.apply(text)

# ---- v1.3.2：内置更新检查（私有仓库走 GitHub API，不依赖 @updateURL） ----
import update_module_patch
text = update_module_patch.apply(text)

# ---- v1.3.3：按账号实际开通的模型更新百炼候选列表 ----
import bailian_models_patch
text = bailian_models_patch.apply(text)

# ---- v1.3.4：DeepSeek 官方改用现行模型名（deepseek-flash / deepseek-v4-pro）+ 思考模式开关 ----
import deepseek_models_patch
text = deepseek_models_patch.apply(text)

# ---- v1.3.4：仓库转公开，头部接上 raw 的 @updateURL / @downloadURL（篡改猴也能自己查更新了） ----
import public_repo_patch
text = public_repo_patch.apply(text)

# ---- v1.4.0：设置第二页重构（单/双/三通道、按平台 Key 保险库、每通道独立测试、折叠分组） ----
import ui_v140_patch
text = ui_v140_patch.apply(text)

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)

print("written:", OUT)
print("lines:", text.count("\n"))
