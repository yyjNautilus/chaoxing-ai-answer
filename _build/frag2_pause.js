
  /* ======================================================================
   * 1.5 【总闸】一键停住：答题 / 翻页 / 提交全部停手
   * 状态存 sessionStorage，刷新后保持；子 iframe 通过 postMessage 同步。
   * ==================================================================== */
  const PAUSE_KEY = 'cxa_paused_v1';
  let SCRIPT_PAUSED = false;
  try { SCRIPT_PAUSED = sessionStorage.getItem(PAUSE_KEY) === '1'; } catch (e) { /* ignore */ }
  function paused() { return SCRIPT_PAUSED; }

  function paintPauseBtn() {
    const btn = document.getElementById('cxa-pause-btn');
    if (btn) {
      btn.textContent = SCRIPT_PAUSED ? '▶ 已暂停 · 点此恢复' : '⏸ 停止答题';
      btn.style.background = SCRIPT_PAUSED ? 'rgba(180,40,40,.94)' : 'rgba(40,40,40,.86)';
    }
    // 主面板里的同一个开关（影子 DOM 内）
    try {
      const pb = UI.root && UI.root.getElementById('btn-pause');
      if (pb) pb.textContent = SCRIPT_PAUSED ? '▶ 继续答题' : '⏸ 全部暂停';
    } catch (e) { /* ignore */ }
  }

  function mountPauseBtn() {
    if (!IS_TOP) return;
    const existing = document.getElementById('cxa-pause-btn');
    if (!CFG.showPills) { if (existing) existing.remove(); return; }
    if (existing || !document.body) return;
    const btn = document.createElement('div');
    btn.id = 'cxa-pause-btn';
    btn.style.cssText = [
      'position:fixed', 'left:16px', 'bottom:16px', 'z-index:2147483647',
      'padding:9px 16px', 'border-radius:22px', 'color:#fff',
      'font:600 13px/1.2 system-ui,-apple-system,sans-serif', 'cursor:pointer',
      'user-select:none', 'background:rgba(40,40,40,.86)',
      'box-shadow:0 3px 12px rgba(0,0,0,.3)', 'transition:background .15s',
    ].join(';');
    btn.title = '停住本脚本：不答题、不翻页、不提交。人工改完再点一次恢复。';
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      e.preventDefault();
      setPaused(!SCRIPT_PAUSED);
    }, true);
    document.body.appendChild(btn);
    paintPauseBtn();
  }

  function setPaused(v, remote) {
    const next = !!v;
    SCRIPT_PAUSED = next;
    try { sessionStorage.setItem(PAUSE_KEY, next ? '1' : '0'); } catch (e) { /* ignore */ }
    try { UW.__cxaPaused = next; } catch (e) { /* ignore */ }
    if (!remote) {
      cxaSend('pause', { v: next });
      log(next ? '【已暂停】答题 / 翻页 / 提交全部停手，人工处理完再点一次恢复' : '【已恢复】脚本继续答题', next ? 'warn' : 'ok');
    }
    if (typeof cxaState === 'function') cxaState(next ? 'paused' : 'idle');
    paintPauseBtn();
  }
