# -*- coding: utf-8 -*-
"""v1.2.8：把子 iframe 里的题目摘要回传顶层，面板才能显示章节测验的题目。

章节测验的题目在 2~3 层嵌套 iframe 里，顶层 state.questions 一直是空，
旧版面板因此显示「0 题 / 本页题目不显示」。这里加：
  - 子页面 reportQuestionsToTop()（postMessage __lcsQ）
  - 顶层 CHILD_QS 缓存 + renderQuestions/updateStatus 走 displayQuestions()
  - updateStatus 递归统计深层题目数（最多 4 层）

apply(text) -> text
"""

UI_BLOCK = """  /* ======================================================================
   * v1.2.8 子页面题目回传
   * 章节测验的题目在 2~3 层嵌套 iframe 里，顶层 state.questions 一直是空的，
   * 旧版面板因此「不显示题目」。现在子页面把题目摘要 postMessage 回顶层。
   * ==================================================================== */
  const CHILD_QS = new Map();

  function reportQuestionsToTop() {
    if (IS_TOP) return;
    try {
      const list = (state.questions || []).map((q) => ({
        index: q.index || 0,
        type: q.type || 'unknown',
        stem: String(q.stem || '').slice(0, 120),
        answer: (q.answer || []).map((x) => String(x)),
        filled: qHasAnswerInDom(q),
      }));
      window.top.postMessage({ __lcsQ: 1, frame: location.href, qs: list }, '*');
    } catch (e) { /* ignore */ }
  }

  function countQuestionsDeep(win, depth) {
    let n = 0;
    try {
      n += win.document.querySelectorAll('.TiMu, .questionLi, [qid], .ans-videoquiz').length;
    } catch (e) { return 0; }
    if (depth <= 0) return n;
    try {
      Array.from(win.document.querySelectorAll('iframe')).forEach((f) => {
        if (f.contentWindow) n += countQuestionsDeep(f.contentWindow, depth - 1);
      });
    } catch (e) { /* 跨域 */ }
    return n;
  }

  // 顶层优先用自己的题目；顶层没有（题目在子页面）就用子页面回报的清单
  function displayQuestions() {
    if (state.questions && state.questions.length) {
      return state.questions.map((q) => ({
        stem: q.stem,
        type: q.type,
        answer: q.answer && q.answer.length ? q.answer.join(' / ') : '',
        filled: qHasAnswerInDom(q),
        unknown: q.type === 'unknown',
        child: false,
      }));
    }
    const out = [];
    CHILD_QS.forEach((list) => {
      (list || []).forEach((q) => out.push({
        stem: q.stem,
        type: q.type,
        answer: q.answer && q.answer.length ? q.answer.join(' / ') : '',
        filled: !!q.filled,
        unknown: q.type === 'unknown',
        child: true,
      }));
    });
    return out;
  }

"""

RENDER_BLOCK = """  function renderQuestions() {
    if (!UI.root) return;
    const list = UI.root.getElementById('qlist');
    const head = UI.root.getElementById('q-head');
    if (!list) return;
    const qs = displayQuestions();
    const fromChild = qs.length > 0 && qs[0].child;
    head.style.display = qs.length ? 'block' : 'none';
    head.textContent = (fromChild ? '子页面题目（' : '本页题目（') + qs.length + '）';
    list.innerHTML = qs.map((q) => {
      // 答案优先看内存；内存没答上但页面里确实已勾选/已填，就按页面实际状态显示，
      // 避免「明明填好了却显示待作答」
      let ans;
      let cls = 'qa';
      if (q.answer) {
        ans = q.answer;
      } else if (q.filled) {
        ans = '已作答（页面已确认）';
        cls = 'qa ok';
      } else if (q.unknown) {
        ans = '识别失败：选项/题干解析不到，需人工处理';
        cls = 'qa bad';
      } else {
        ans = '待作答';
      }
      return `<div class="qitem">
        <div class="qs">${esc((q.stem || '(无题干)').slice(0, 90))}<span class="badge">${q.unknown ? '识别失败' : (TYPE_LABEL[q.type] || q.type)}</span></div>
        <div class="${cls}">${esc(String(ans).slice(0, 120))}</div>
      </div>`;
    }).join('');
  }

"""

STATUS_BLOCK = """  function updateStatus() {
    if (!UI.root) return;
    const set = (id, v) => { const el = UI.root.getElementById(id); if (el) el.textContent = v; };
    let page = '其他页面';
    if (/work\\/view|workDetail|examDetail|selectWorkQuestionYiPiYue/.test(location.href)) page = '已提交（详情页）';
    else if (isExamPage()) page = '考试';
    else if (document.querySelector('.questionLi')) page = '作业';
    else if (document.querySelector('.TiMu')) page = '章节测验';
    else if (document.querySelector('[qid]')) page = '测验';
    set('st-page', page);
    const view = displayQuestions();
    const total = view.length;
    const answered = view.filter((q) => q.filled).length;
    const unknown = view.filter((q) => q.unknown).length;
    set('st-q', total + ' 题' + (unknown ? '（识别失败 ' + unknown + '）' : ''));
    set('st-fill', answered + ' / ' + (total - answered));
    set('st-ai', state.stats.asked + ' / ' + state.stats.cacheHit);
    const nb = findNextPageBtn();
    set('st-next', nb ? '有（答完自动翻）' : '无（答完提交）');
    // 本层没有题时，递归看子页面（章节测验常在 2~3 层 iframe 里）
    if (!state.questions.length) {
      let frames = 0;
      try { frames = document.querySelectorAll('iframe').length; } catch (e) { frames = 0; }
      const deep = countQuestionsDeep(window, 4);
      if (frames || deep) {
        set('st-page', page + ' · 本层 ' + frames + ' 个子页面' +
          (deep ? ('（深层共 ' + deep + ' 题）') : ''));
      }
    }
  }

"""


def _once(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("[面板补丁失败] %s 命中 %d 次（应为 1）" % (tag, n))
    return text.replace(old, new)


def replace_block(text, start, end, new, tag):
    i = text.find(start)
    if i < 0:
        raise SystemExit("[面板补丁失败] 找不到块起点：%s" % tag)
    j = text.find(end, i + len(start))
    if j < 0:
        raise SystemExit("[面板补丁失败] 找不到块终点：%s" % tag)
    return text[:i] + new + text[j:]


def apply(text):
    if "v1.2.8 子页面题目回传" in text:
        return text

    text = _once(text,
                 "  const UI = { root: null, host: null, tab: 'status' };",
                 UI_BLOCK + "  const UI = { root: null, host: null, tab: 'status' };",
                 "ui-vars")

    text = replace_block(text, "  function renderQuestions() {", "  function updateStatus() {",
                         RENDER_BLOCK, "renderQuestions")
    text = replace_block(text, "  function updateStatus() {",
                         "  /* ======================================================================\n   * 11. 启动",
                         STATUS_BLOCK, "updateStatus")

    # 子页面：拿到题目后、流程结束时各回报一次
    text = _once(text,
                 "        state.questions = qs;\n        renderQuestions();\n        log('检测到视频弹题：",
                 "        state.questions = qs;\n        renderQuestions();\n        reportQuestionsToTop();\n        log('检测到视频弹题：",
                 "report-vq")
    text = _once(text,
                 "      state.questions = qs;\n      renderQuestions();\n\n      await answerAll(qs, { force: !!force });",
                 "      state.questions = qs;\n      renderQuestions();\n      reportQuestionsToTop();\n\n      await answerAll(qs, { force: !!force });",
                 "report-main")
    text = _once(text,
                 "    } finally {\n      state.answering = false;\n    }",
                 "    } finally {\n      state.answering = false;\n      reportQuestionsToTop();\n    }",
                 "report-finally")

    # 顶层：接收子页面的题目清单
    text = _once(text,
                 """      window.addEventListener('message', (e) => {
        const d = e.data;
        if (!d || d.__lcsLog !== 1 || !d.entry) return;
        state.logs.push(d.entry);
        if (state.logs.length > LOG_MAX) state.logs.shift();
        logSinks.forEach((fn) => { try { fn(d.entry); } catch (err) { /* ignore */ } });
      });""",
                 """      window.addEventListener('message', (e) => {
        const d = e.data;
        if (!d || d.__lcsLog !== 1 || !d.entry) return;
        state.logs.push(d.entry);
        if (state.logs.length > LOG_MAX) state.logs.shift();
        logSinks.forEach((fn) => { try { fn(d.entry); } catch (err) { /* ignore */ } });
      });
      // v1.2.8：子 iframe 把题目摘要回传顶层，面板才能显示章节测验的题目
      window.addEventListener('message', (e) => {
        const d = e.data;
        if (!d || d.__lcsQ !== 1 || !Array.isArray(d.qs)) return;
        CHILD_QS.set(String(d.frame || 'frame'), d.qs);
        renderQuestions();
        updateStatus();
      });""",
                 "top-listener")

    text = text.replace("// @version      1.2.7", "// @version      1.2.8")
    text = text.replace("const FALLBACK_VERSION = '1.2.7';", "const FALLBACK_VERSION = '1.2.8';")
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
        print("nothing to do（已是 v1.2.8）")
    else:
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("patched:", path)
