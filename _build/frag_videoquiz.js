  /* ----------------------------------------------------------------------
   * v1.2.6：视频弹题（.ans-videoquiz）
   *
   * 超星视频播到指定时间点会暂停播放器并弹题，必须作答才能继续。
   * 它不是 .TiMu / .questionLi / li[qid]，所以 1.1.x 以后「只答题」的精简版
   * 一直识别不到（最早的合并版里有独立的一段弹题逻辑，精简时被剪掉了）。
   * 这里只做识别，作答仍走 answerAll（同一套 DeepSeek 双模型校验 / 置信度投票），
   * 答完再点「提交」→「继续播放」。
   * -------------------------------------------------------------------- */
  function parseVideoQuiz(el, index) {
    const stemEl = el.querySelector(
      '.ans-videoquiz-title, .tkItem_title, .ans-videoquiz-tit, .videoquiz-title, .ans-videoquiz-title-txt'
    );
    let rawStem = '';
    if (stemEl) rawStem = textOf(stemEl);
    else {
      // 没有标题节点时，克隆一份去掉选项/按钮再取文字，避免把选项读进题干
      try {
        const clone = el.cloneNode(true);
        $$('.ans-videoquiz-opt, input, button, .ans-videoquiz-btn', clone).forEach((n) => n.remove());
        rawStem = textOf(clone);
      } catch (e) { rawStem = textOf(el); }
    }
    rawStem = rawStem.replace(/\s+/g, ' ').replace(/^(请回答下列问题|回答正确|回答错误)[:：]?/, '').trim();
    const tag = matchTypeTag(rawStem);

    let labelEls = $$('.ans-videoquiz-opt label', el);
    if (!labelEls.length) {
      labelEls = $$('input[name="ans-videoquiz-opt"]', el)
        .map((inp) => inp.closest('label') || inp.parentElement)
        .filter(Boolean);
    }
    if (!labelEls.length) labelEls = $$('.ans-videoquiz-opt li', el);
    labelEls = labelEls.filter((o) => textOf(o).trim().length > 0);

    const options = labelEls.map((o, i) => {
      const inp = o.querySelector('input') || (String(o.tagName).toUpperCase() === 'INPUT' ? o : null);
      const raw = textOf(o);
      const isLi = String(o.tagName).toUpperCase() === 'LI';
      return {
        label: isLi ? (optionLabelFromElement(o.querySelector('a') || o, raw, i)) : optionLabelFromElement(o, raw, i),
        text: stripOptionLabel(raw),
        raw: raw,
        el: o,
        input: inp,
      };
    }).filter((o) => o.text);

    let type = 'single';
    if (labelEls.some((o) => {
      const i = o.querySelector('input');
      return i && String(i.type).toLowerCase() === 'checkbox';
    })) type = 'multi';
    else if (options.length && options.every((o) => /^(对|错|正确|错误|是|否|√|×|T|F)$/i.test(o.text.trim()))) type = 'judge';

    return {
      index,
      el,
      mode: 'videoquiz',
      type,
      tag,
      stem: stripTypeTag(rawStem),
      options,
      inputs: [],
      answer: [],
      ok: false,
    };
  }

  function collectVideoQuiz(root) {
    const list = $$('.ans-videoquiz', root);
    const out = [];
    list.forEach((el) => {
      const submit = el.querySelector('#videoquiz-submit, .ans-videoquiz-submit, .videoquiz-submit');
      if (!visible(el) && !visible(submit)) return; // 隐藏的预置容器不算
      const q = parseVideoQuiz(el, out.length);
      if (q && q.options.length) out.push(q);
    });
    return out;
  }

  // 答完弹题 → 提交 → 继续播放。封面/遮罩残留时兜底清理，避免视频卡住。
  async function finishVideoQuiz(q) {
    const scope = (q && q.el) ? q.el : document;
    await sleep(900 + Math.random() * 900);

    const submit = scope.querySelector('#videoquiz-submit, .ans-videoquiz-submit, .videoquiz-submit') ||
      document.querySelector('#videoquiz-submit, .ans-videoquiz-submit');
    if (submit && visible(submit)) {
      try { submit.click(); log('视频弹题已提交', 'ok'); } catch (e) { log('视频弹题点提交失败：' + e.message, 'error'); }
    } else log('视频弹题没找到提交按钮，请手动提交', 'warn');

    await sleep(1200);
    let cont = document.querySelector('#videoquiz-continue, .ans-videoquiz-continue, .videoquiz-continue');
    if (cont && visible(cont)) {
      try { cont.click(); log('已点「继续播放」，视频恢复', 'ok'); } catch (e) { /* ignore */ }
    } else {
      // 部分版本提交后没有「继续」按钮，只留下遮罩：确认已提交再移除，别让视频一直停着
      const box = document.querySelector('.ans-videoquiz');
      const stillSubmit = document.querySelector('#videoquiz-submit');
      if (box && !stillSubmit) {
        try { box.remove(); log('已清理弹题遮罩，视频恢复播放', 'info'); } catch (e) { /* ignore */ }
        $$('.x-component-default').forEach((c) => { try { c.style.display = 'none'; } catch (e) { /* ignore */ } });
      }
    }
    try {
      const v = document.querySelector('video');
      if (v && v.paused) v.play().catch(() => {});
    } catch (e) { /* ignore */ }
  }
