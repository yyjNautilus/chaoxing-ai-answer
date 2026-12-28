# 学习通 AI 答题 · 精简版

超星学习通（chaoxing / edu.cn 等）网页上的**只答题**油猴脚本：看到题目就答 → 答完提交 → 题目页还有「下一页」就先翻页继续答，最后一页才提交。
可以与 OCS 网课助手并存：视频与章节翻页交给 OCS，题目页内翻页与提交交给本脚本。

> 私有仓库：仅供本人使用与备份，未公开发布。

## 当前版本

| 项 | 值 |
|---|---|
| 版本 | **1.3.3** |
| 文件 | `学习通答题-精简版.user.js` |
| 规模 | 5854 行 / 约 1.4 MB（内嵌 20902 条字形指纹，不联网拉字体表） |
| 自测 | `node --check` 通过；`_build/smoke_test.js` 12 个 jsdom 用例全 PASS |

## 功能

- **答题**：单选 / 多选 / 判断 / 填空；题干加密字体本地解密（内嵌字形表，解不出的字用「□」占位，可读率 < 35% 的题不硬答）。
- **答题策略**：双模型校验（主模型 + 校验模型）、冲突按主模型填、置信度低于阈值最多重答 5 轮取众数、拟人节奏、答案本地缓存。
- **多平台接口（16 个预设）**：DeepSeek 官方、阿里云百炼（通义千问）、Kimi、智谱 GLM、硅基流动、火山方舟（豆包）、腾讯混元、百度千帆、MiniMax、阶跃星辰、OpenAI、OpenRouter、Groq、**本地 Ollama**、**本地 LM Studio**、自定义 / 中转站。选平台自动填地址与候选模型，模型名也可手填。
  - 百炼的候选已按账号实际开通的模型列全（21 个）：qwen3.8-max / qwen3.8-27b / qwen4-max / qwen4-35b-a3b / qwen3.8-flash / qwen3.8-2.4t-a95b / deepseek-v4-pro-0813 / deepseek-v4.1-flash / deepseek-v4.1-flash-1214 / kimi-k3.1-pro / glm-5.4 / qwen3-vl-plus / qwen3.5-ocr / decision-model / gui-plus / tongyi-xiaomi-analysis-pro / tongyi-xiaomi-analysis-flash / qwen-flash-character / qwen-mt-plus / qwen-mt-flash / qwen-mt-lite。**一个 Key 就能调 deepseek / kimi / glm / qwen 四家**，双模型校验与多通道投票都够用。
- **多通道投票（v1.3.1）**：开关打开后 A（主）+ B + C 三路并行答同一批题，按多数取答案；平票按「冲突时按主模型答案填入」的设置走。B/C 可用本地模型，Key 可留空。
- **更新检查（v1.3.2）**：启动一天一次问本仓库有没有新版（私有库需在面板填只读令牌 `contents:read`），也可点「检查更新」手动查。
- **与 OCS 协调**：页面 window 变量 `__CX_ANS_ONLY_BOOTED__`、DOM 属性 `data-cxa-booted`、状态 `data-cxa-state`（answering / answered / submitted / blocked / noquestions），配合协调版 OCS 的「把答题交给外部脚本」开关使用。

## 安装

1. 浏览器装 Tampermonkey / 篡改猴。
2. 新建脚本，把 `学习通答题-精简版.user.js` 全文粘进去保存。
3. 打开学习通答题页，左下角面板 → 设置：选平台 → 填 API Key → 选主模型（可选校验模型）→ 点「测试 API 连接」。

## 设置要点

- **API 平台**：换了平台要重新贴该平台的 Key；「自定义 / 中转站」地址填到 `/v1` 这一层，脚本自动接 `/chat/completions`。
- **JSON 模式**：`auto` 下按平台与模型判断；某平台报 400 说 `response_format` 不支持，就改成 `off`。
- **多通道**：B/C 至少要填「模型 + 接口地址」才生效；本地 Ollama 需允许跨域（`OLLAMA_ORIGINS=*`）。
- **自动提交**：作业 / 章节测验默认开，考试默认关（`autoSubmitExam`，慎用）。

## 构建与自测

```bat
cd <本仓库>
python _build\assemble.py      :: 用 1.0.16 原稿 + 各 frag + 各 patch 重建 .user.js
node --check 学习通答题-精简版.user.js
node _build\smoke_test.js      :: 12 个 jsdom 用例（需 _build\node_modules 里的 jsdom）
```

补丁按顺序串在 `assemble.py` 里，每个 `*_patch.py` 都有幂等 `apply(text)`：

```
frag0..frag5 + 1.0.16 代码区间  →  font_v127_patch  →  panel_v128_patch
  →  model_providers_patch（多平台）  →  multi_channel_patch（多通道）
  →  update_module_patch（更新检查）
```

## 目录

```
学习通答题-精简版.user.js      成品（装进篡改猴的就是它）
学习通答题-精简版_说明.md      详细变更与排错记录（按时间追加）
_build/                        构建与自测脚本、字形表 table.json、片段 frag*.js、各 patch
老版/20261118_1627_源1.0.16_篡改猴脚本_改前备份.txt   构建所需的原始底稿
```

## 限制

- 只负责答题，不碰视频播放、文档滚动、章节任务点与自动下一节（那些交给 OCS）。
- 主模型与校验模型共用一套 Key + 地址；跨平台互查要用「多通道」。
- 私有库的 `@updateURL` 用不了（需登录），所以更新检查是脚本自己调 GitHub API 实现的。
- 供个人学习使用；脚本会把题干发给你配置的第三方模型接口，注意隐私与账号风险。
