
  const DEFAULTS = {
    // ---- 接口 ----
    apiKey: '',
    baseUrl: 'https://api.deepseek.com/v1',
    model: 'deepseek-chat',
    temperature: 0,
    // ---- 答题流程 ----
    autoAnswer: true,        // 看到题目就答
    autoSubmitWork: true,    // 作业 / 章节测验答完自动提交
    autoSubmitExam: false,   // 考试自动提交（默认关，慎用）
    autoNextPage: true,      // 题目页还有「下一页」就先翻页，最后一页才提交
    batchSize: 4,            // 每次请求题目数
    skipAnswered: true,      // 跳过已作答的题
    decryptFont: true,       // 解密切题干字体
    // ---- 答题策略（与原版完全一致，不做改动）----
    dualCheck: true,         // 双模型校验：两边都答且不同才留空
    dualConflictFill: true,  // v1.2.5：冲突时按主模型答案填入（关掉 = 回旧行为，冲突一律留空）
    verifyModel: 'deepseek-reasoner',
    confThreshold: 0.55,     // 低于该置信度 → 最多重答 5 次取众数（平票用主模型首轮答案）
    humanPacing: true,       // 拟人节奏：题间 / 批间随机停顿
    blockSubmitOnUnknown: true, // 有题解析失败（选项/题干读不到）时不自动提交，避免空着交卷
    // ---- 界面 ----
    showPills: true,         // 显示浮动面板与暂停按钮
  };

  function normalizeCfg(cfg) {
    const conf = Number(cfg.confThreshold);
    cfg.confThreshold = Number.isFinite(conf) ? clamp(conf, 0, 1) : DEFAULTS.confThreshold;
    const bs = Number(cfg.batchSize);
    cfg.batchSize = Number.isFinite(bs) ? clamp(Math.round(bs), 1, 8) : DEFAULTS.batchSize;
    return cfg;
  }
