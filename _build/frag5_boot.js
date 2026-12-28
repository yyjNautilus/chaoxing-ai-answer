
  /* ======================================================================
   * 11. 启动
   * ==================================================================== */
  function isTargetPage() {
    if (!/chaoxing\.com$/.test(location.hostname) &&
        !/\.edu\.cn$/.test(location.hostname) &&
        !/nbdlib\.cn$/.test(location.hostname) &&
        !/hnsyu\.net$/.test(location.hostname) &&
        !/gdhkmooc\.com$/.test(location.hostname)) return false;
    return true;
  }

  function boot() {
    if (!isTargetPage()) return;
    markBooted(); // document-start 时 documentElement 可能还没就绪，这里补一次

    // 启动就把状态落到一个确定值，避免 SPA 换页后残留上一轮的 answering 把协调方卡住。
    // 注意：本页已经有题时绝不能写 idle —— 老版 OCS(5.6.7) 把 idle 当「已处理完」，会直接跳过本节。
    let cxaBootState = 'idle';
    try {
      if (isSubmittedView()) cxaBootState = 'answered';
      else if (CFG.autoAnswer && document.querySelector('.TiMu, .questionLi, [qid], .answerCon')) cxaBootState = 'answering';
    } catch (e) { /* ignore */ }
    cxaState(cxaBootState);

    // 跨 iframe 指令：父窗口面板按钮 / 总闸 / 转发给更深层的子 frame
    window.addEventListener('message', (e) => {
      const d = e.data;
      if (!d || d.__cxa !== 1) return;
      if (d.kind === 'pause') setPaused(!!d.v, true);
      else if (d.kind === 'answer') runAnswerFlow(true);
      else if (d.kind === 'submit') {
        // 同样要有安全检查：本层无题或还有空题就不提交，避免远程指令把空白页交上去
        let qs = [];
        try { qs = collectQuestions(document); } catch (e) { qs = []; }
        if (qs.length && !qs.some((q) => !qHasAnswerInDom(q))) {
          if (submitWork()) void confirmSubmitDialog();
        } else {
          log('收到提交指令，但本层' + (qs.length ? ('还有 ' + qs.filter((q) => !qHasAnswerInDom(q)).length + ' 题没填') : '没有题目') + '，拒绝提交', 'warn');
        }
      }
      try {
        Array.from(document.querySelectorAll('iframe')).forEach((f) => {
          try { if (f.contentWindow) f.contentWindow.postMessage(d, '*'); } catch (err) { /* ignore */ }
        });
      } catch (err) { /* ignore */ }
    });

    if (IS_TOP) {
      buildUI();
      mountPauseBtn();
      document.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.shiftKey && String(e.key).toLowerCase() === 'p') {
          e.preventDefault();
          setPaused(!SCRIPT_PAUSED);
        }
      }, true);
      try {
        if (typeof GM_registerMenuCommand === 'function') {
          GM_registerMenuCommand('打开学习通 AI 答题面板', () => {
            const p = UI.root && UI.root.getElementById('panel');
            if (p) p.classList.remove('hidden');
          });
        }
      } catch (e) { /* ignore */ }
      // 子 iframe 里的答题日志汇到主面板
      window.addEventListener('message', (e) => {
        const d = e.data;
        if (!d || d.__lcsLog !== 1 || !d.entry) return;
        state.logs.push(d.entry);
        if (state.logs.length > LOG_MAX) state.logs.shift();
        logSinks.forEach((fn) => { try { fn(d.entry); } catch (err) { /* ignore */ } });
      });
      setInterval(() => { reloadCfg(); updateStatus(); }, 1500);
    } else {
      setInterval(reloadCfg, 2000);
    }

    // 看到题目就答（顶层与各 iframe 各自扫自己的文档，互不影响）
    const tryAnswer = () => {
      if (!CFG.autoAnswer) return;
      if (paused() || state.answering) return;
      const n = document.querySelectorAll('.TiMu, .questionLi, [qid]').length;
      if (n > 0) runAnswerFlow(false);
    };
    // 题目是 ajax 慢慢渲染出来的：一出现就立刻开答，不等下一轮轮询，
    // 否则 OCS 可能在这个空档里读到 idle 而跳过本节（300ms 节流防抖）
    let cxaObsAt = 0;
    try {
      const cxaObs = new MutationObserver(() => {
        const now = Date.now();
        if (now - cxaObsAt < 300) return;
        cxaObsAt = now;
        const st = String(window.__CXA_STATE || '');
        if (st !== 'idle' && st !== '') return;
        tryAnswer();
      });
      cxaObs.observe(document.documentElement || document, { childList: true, subtree: true });
    } catch (e) { /* ignore */ }
    setTimeout(tryAnswer, 400);
    setInterval(tryAnswer, 1500);

    if (IS_TOP) log('答题脚本已启动 v' + VERSION + '（只答题；视频 / 章节翻页交给 OCS 网课助手）', 'ok');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }
})();
