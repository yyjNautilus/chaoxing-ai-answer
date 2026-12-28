// ==UserScript==
// @name         🎓 学习通 AI 答题 · 精简版（只答题）
// @namespace    https://lcs.local/cx-ans-only
// @version      1.2.6
// @description  只保留答题：看到题目就答 → 答完提交 → 题目页还有「下一页」就先翻页继续答，最后一页才提交。答题策略与原版一致（DeepSeek 双模型校验、置信度阈值、拟人节奏、字体解密、本地答案缓存）。已移除视频播放、视频弹题、章节任务点、自动下一节、文档滚动、多任务点队列、跳过清单等全部非答题功能；可与 OCS 网课助手并存：视频与章节翻页交给它，题目页内翻页与提交交给本脚本。
// @author       Little Code Sauce
// @license      MIT
// @match        *://*.chaoxing.com/*
// @match        *://*.edu.cn/*
// @match        *://*.nbdlib.cn/*
// @match        *://*.hnsyu.net/*
// @match        *://*.gdhkmooc.com/*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_registerMenuCommand
// @grant        GM_info
// @grant        unsafeWindow
// @connect      api.deepseek.com
// @connect      *
// @run-at       document-start
// ==/UserScript==

(function () {
  'use strict';

  /* 页面真实 window：给别的脚本（OCS 的答题协调）看的标记必须写在页面 window 上。
   * 篡改猴在 @grant 模式下 window 是沙箱代理，写上去外部（父窗口）读不到，
   * 这就是 OCS 日志里「没检测到外部答题脚本」的根因。
   * 同时在 documentElement 上打一个属性，跨沙箱也能读到（DOM 是共享的）。 */
  const PAGE = (typeof unsafeWindow !== 'undefined' && unsafeWindow) ? unsafeWindow : window;

  function markBooted() {
    try { PAGE.__CX_ANS_ONLY_BOOTED__ = true; } catch (e) { /* ignore */ }
    try { window.__CX_ANS_ONLY_BOOTED__ = true; } catch (e) { /* ignore */ }
    try { document.documentElement.setAttribute('data-cxa-booted', '1'); } catch (e) { /* ignore */ }
  }

  // 用独立的启动标记：旧版（1.0.16）与本脚本可以同时安装、互不顶掉
  if (PAGE.__CX_ANS_ONLY_BOOTED__) return;
  markBooted();
