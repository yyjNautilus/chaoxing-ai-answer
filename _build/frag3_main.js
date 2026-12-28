
  /* ======================================================================
   * 9. 答题主流程
   *   看到题目就答 → 本页答完：有「下一页」就翻页继续 → 最后一页才提交
   *   视频 / 章节翻页 / 文档阅读交给 OCS 网课助手，本脚本一概不碰。
   * ==================================================================== */
  function isSubmittedView() {
    if (/\/work\/view|workDetail|examDetail|selectWorkQuestionYiPiYue/.test(location.href)) return true;
    const marks = $$('.mark_answer, .rightAnswerContent').filter(visible);
    if (marks.length) return true;
    const body = (document.body && document.body.innerText) || '';
    if (/我的答案|正确答案|本次成绩|查看答案/.test(body)) return true;
    return false;
  }

  /* ---------- 题目页内的分页器 ----------
   * 只认「题目页的分页按钮」。文档阅读器 / PPT / 视频 / 章节的翻页按钮是
   * OCS 网课助手的地盘，这里用文本 + 容器黑名单双重排除，避免两个脚本抢按钮。 */
  const NEXT_PAGE_TEXT_RE = /^(下一页|下一頁|下一题|下一題|下题|next)$/i;
  const PAGE_BLACKLIST_RE = /ans-attach-online|ans-video|mooc-docs|reader|preview|ppt|pdf|player/i;

  function isDisabledEl(el) {
    if (!el) return true;
    if (el.disabled) return true;
    const cls = String(el.className || '');
    if (/disabled|disable|forbid|gray|grey|huise/i.test(cls)) return true;
    const aria = String((el.getAttribute && el.getAttribute('aria-disabled')) || '');
    return aria === 'true';
  }

  function findNextPageBtn() {
    let list = [];
    try {
      list = $$('a, button, input[type="button"], input[type="submit"], li, div, span', document);
    } catch (e) { return null; }
    const hit = list.find((el) => {
      if (!visible(el) || isDisabledEl(el)) return false;
      // 先按字面长度粗筛，避免对整页大容器反复调用 textOf（1.5 秒一次，要省）
      const raw = el.textContent || '';
      if (raw.length > 12) return false;
      const t = (el.tagName === 'INPUT' ? String(el.value || '') : textOf(el)).replace(/\s+/g, '');
      if (!NEXT_PAGE_TEXT_RE.test(t)) return false;
      if (PAGE_BLACKLIST_RE.test(String(el.className || ''))) return false;
      const bad = el.closest('.ans-attach-online, .mooc-docs-reader, .preview, .ppt, .pdf, .ans-video-player, .vjs-tech, .ans-job');
      if (bad) return false;
      return true;
    });
    return hit || null;
  }

  function clickNextPage(el) {
    if (!el) return false;
    try {
      el.click();
      return true;
    } catch (e) {
      try {
        el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
        return true;
      } catch (e2) { return false; }
    }
  }

  let answeredKey = '';
  const submittedNotified = new Set();
  // 「下一页」每页只点一次：点过的页面指纹记在这里，题目没变就不再重复点，
  // 避免 4 秒一轮的自动循环把同一页连点多次、一路跳过好几页
  let nextClickedKey = '';
  let nextWarnedKey = '';
  // v1.2.5：同一页连续多轮没有进展就退避。
  // 原来「有题没填上 → answeredKey='' → return」，1.5 秒轮询立刻再来一轮，
  // 一道答不出的题会被无限重问（日志里 20:54–20:57 连刷十几轮就是这么来的）。
  let failKey = '';          // 失败页的指纹
  let failCount = 0;         // 连续无进展轮数
  let failLevel = 0;         // 已告警的退避档位，避免刷屏
  let failBackoffUntil = 0;  // 退避截止时间戳

  /* ---------- 对外的状态标记（衔接点）----------
   * 给别的脚本 / 自动化留一个可观测入口：
   *   document.documentElement[data-cxa-state] = answering | answered | submitted | paused
   *   window.__CXA_STATE 同步一份
   * 需要让别的工具「等本脚本答完再动」时，读它即可，不用改本脚本。 */
  function cxaState(v) {
    try { document.documentElement.setAttribute('data-cxa-state', v); } catch (e) { /* ignore */ }
    // 页面真实 window 上同步一份（沙箱 window 外部读不到）
    try { PAGE.__CXA_STATE = v; } catch (e) { /* ignore */ }
    try { window.__CXA_STATE = v; } catch (e) { /* ignore */ }
  }

  function pageKey(qs) {
    const sig = qs.map((q) => q.stem + '#' + q.options.map((o) => o.label + o.text).join('|')).join(';');
    return location.href + '#' + qs.length + '#' + hashStr(sig);
  }

  async function runAnswerFlow(force) {
    if (paused()) return; // 总闸：暂停时不答题、不翻页、不提交
    if (state.answering) return;
    if (isSubmittedView()) {
      const k = location.href;
      if (!submittedNotified.has(k)) {
        submittedNotified.add(k);
        log('这是已提交的作业详情页，跳过自动作答', 'info');
      }
      cxaState('answered'); // 已交卷/回顾页：把状态落到终态，协调方（OCS）就不会一直等
      return;
    }

    state.answering = true;
    cxaState('answering');
    if (force) {
      // 手动重答：清空退避，立刻重试（否则用户点了按钮还在等冷却）
      failKey = ''; failCount = 0; failLevel = 0; failBackoffUntil = 0;
      log('手动答题指令已收到，开始扫描本页题目…', 'info');
    }
    try {
      await decryptDocument(document);
      // 解密会改变 DOM 文本，必须重新解析
      let qs = collectQuestions(document);
      // 解析不出来的题（选项 DOM 特殊、图片题、连线题等）不再静默丢弃：
      // 标成 unknown 放到列表里，答不了就报出来，避免「悄悄留空还自动交卷」
      qs.forEach((q) => {
        const answerable = q.options.length > 0 || q.type === 'blank' || q.type === 'short';
        q.unrecognized = !answerable;
        if (!answerable) q.type = 'unknown';
      });
      if (decryptFailed) qs.forEach((q) => { q.encrypted = true; });
      if (!qs.length) {
        log('本层文档没有识别到题目（题目可能在子页面里，点「AI 回答本页题目」会把指令转给子页面）', 'info');
        cxaState('noquestions'); // 明确告诉协调方「我没读到题」，不要当成答完了
        return;
      }

      const key = pageKey(qs);
      // 退避期内不再重复作答（手动点「AI 回答本页题目」是 force，直接跳过这段）
      if (!force && key === failKey && Date.now() < failBackoffUntil) {
        cxaState('blocked'); // 没答完，别让协调方当成 answered
        return;
      }
      if (!force && answeredKey === key) {
        // 本页已完整处理过：把状态落回 answered，别让轮询反复把状态抬回 answering
        // 把协调方（OCS）吊住；但「下一页」已点、还没换页时保持 answering 等换页
        if (nextClickedKey !== key) cxaState('answered');
        return;
      }
      state.questions = qs;
      renderQuestions();

      await answerAll(qs, { force: !!force });
      const unanswered = qs.filter((q) => !qHasAnswerInDom(q));
      if (unanswered.length) {
        answeredKey = '';
        const unk = unanswered.filter((q) => q.type === 'unknown');
        if (unk.length) {
          const brief = (v) => (String(v || '').replace(/\s+/g, ' ').slice(0, 24) || '(无题干)');
          log('有 ' + unk.length + ' 题解析失败，脚本答不了：' +
            unk.slice(0, 8).map((q) => '第 ' + ((q.index || 0) + 1) + ' 题「' + brief(q.stem) + '」').join('；') +
            (unk.length > 8 ? ' 等' : ''), 'error');
        }
        const other = unanswered.length - unk.length;
        log('仍有 ' + unanswered.length + ' 题未填入' +
          (unk.length ? '（其中解析失败 ' + unk.length + ' 题）' : '') +
          (other ? '，其中 AI 可答但没填上 ' + other + ' 题' : '') +
          '，本轮不翻页也不提交', 'warn');
        // 连续无进展 → 阶梯退避：第 3 轮停 2 分钟，第 6/9/12/15 轮各再加 2 分钟（上限 10 分钟）
        if (key === failKey) failCount++;
        else { failKey = key; failCount = 1; failLevel = 0; }
        if (failCount >= 3) {
          const level = Math.min(5, Math.floor(failCount / 3));
          const waitMin = level * 2;
          failBackoffUntil = Date.now() + waitMin * 60000;
          if (failLevel !== level) {
            failLevel = level;
            log('本页连续 ' + failCount + ' 轮没进展，暂停自动重试 ' + waitMin +
              ' 分钟（避免一直消耗 API）。要立即重试请点「AI 回答本页题目」，或人工补这 ' +
              unanswered.length + ' 题', 'error');
          }
        }
        if (unk.length) {
          if (CFG.blockSubmitOnUnknown) {
            log('已开启「识别失败禁止自动提交」：本页不会自动交卷，请人工补这些题（或在设置里关掉该开关）', 'warn');
          } else {
            log('「识别失败禁止自动提交」已关闭：这些题会保持空白，按原流程继续', 'warn');
          }
          // 解析失败的题重试也救不回来：状态标成 blocked，让协调方知道「没答完」而不是「答完了」
          cxaState('blocked');
        }
        return;
      }
      answeredKey = key;
      failKey = ''; failCount = 0; failLevel = 0; failBackoffUntil = 0; // 本页答完了，清掉退避
      // 注意：这里先不把状态标成 answered —— 还有翻页/提交没做完，
      // 协调方（OCS）看到 answered 就会立刻翻页，会把提交打断。

      // ① 本页有「下一页」→ 先翻页，最后一页才提交
      const nextBtn = CFG.autoNextPage ? findNextPageBtn() : null;
      if (nextBtn) {
        if (nextClickedKey === key) {
          if (nextWarnedKey !== key) {
            nextWarnedKey = key;
            log('点过「下一页」但题目没变（可能没生效或还在加载），不再重复点击，必要时请手动翻页', 'warn');
          }
          cxaState('blocked'); // 翻页没生效，不能当答完
          return;
        }
        log('本页 ' + qs.length + ' 题已作答，翻到下一页继续', 'ok');
        await sleep(1200 + Math.random() * 1200);
        if (clickNextPage(nextBtn)) {
          nextClickedKey = key;
          return;
        }
        log('点击「下一页」失败，改为提交当前页', 'warn');
      }

      // ② 没有下一页 → 提交
      const needSubmit = isExamPage() ? CFG.autoSubmitExam : CFG.autoSubmitWork;
      if (needSubmit) {
        await sleep(1200);
        if (submitWork()) {
          log('已触发提交', 'ok');
          cxaState('submitted');
          await confirmSubmitDialog();
        } else {
          log('未找到提交按钮，请手动提交', 'warn');
          cxaState('answered'); // 答案已填好，只是没点提交，放协调方往下走
        }
      } else {
        log('已关闭自动提交，答案已填入，请自行检查后提交', 'info');
        cxaState('answered');
      }
    } catch (e) {
      log('答题流程异常：' + e.message, 'error');
      cxaState('error'); // 别让协调方一直等一个已经死掉的流程
    } finally {
      state.answering = false;
    }
  }
