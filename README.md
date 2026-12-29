# 学习通 AI 答题 · 精简版

超星学习通（chaoxing / edu.cn 等）网页上的**只答题**油猴脚本：看到题目就答 → 答完提交 → 题目页还有「下一页」就先翻页继续答，最后一页才提交。
可以与 OCS 网课助手并存：视频与章节翻页交给 OCS，题目页内翻页与提交交给本脚本。

> 本仓库已**公开**，可以直接下载 raw 安装；自备模型 API Key（脚本只把题干发给你自己填的接口，不经过任何中间服务器）。

## 当前版本

| 项 | 值 |
|---|---|
| 版本 | **1.4.0** |
| 文件 | `学习通答题-精简版.user.js` |
| 规模 | 6260 行 / 约 1.4 MB（内嵌 20902 条字形指纹，不联网拉字体表） |
| 自测 | `node --check` 通过；`_build/smoke_test.js` 14 个 jsdom 用例全 PASS |

## 一键安装

浏览器装好 Tampermonkey / 篡改猴后，直接点这个链接（raw，公开仓库免登录）：

```
https://raw.githubusercontent.com/yyjNautilus/chaoxing-ai-answer/main/%E5%AD%A6%E4%B9%A0%E9%80%9A%E7%AD%94%E9%A2%98-%E7%B2%BE%E7%AE%80%E7%89%88.user.js
```

（文件名是中文，链接里那串 `%E5%AD%A6...` 就是 `学习通答题-精简版.user.js` 的百分号编码；直接点上面这行即可，别手动改编码，改错一个字节就 404。）

脚本头部已带 `@updateURL` / `@downloadURL` 指向上面这个地址，所以**从 raw 链接装的那份会自动跟版本**（v1.3.4 起）。手动装的（复制粘贴）不会自动更新，可在面板里点「检查更新」。

> v1.4.0 起设置第二页改版：通道简化为单/双/三模式，API Key 按平台独立保存并以掩码显示，每个通道有独立「测试」按钮。升级后旧 Key 与多通道开关会自动迁移，不用重填。

## 功能

- **答题**：单选 / 多选 / 判断 / 填空；题干加密字体本地解密（内嵌字形表，解不出的字用「□」占位，可读率 < 35% 的题不硬答）。
- **答题策略**：双模型校验（主模型 + 校验模型，可留空）、冲突按主模型填、置信度低于阈值最多重答 5 轮取众数、拟人节奏、答案本地缓存。
- **多平台接口（16 个预设）**：DeepSeek 官方、阿里云百炼（通义千问）、Kimi、智谱 GLM、硅基流动、火山方舟（豆包）、腾讯混元、百度千帆、MiniMax、阶跃星辰、OpenAI、OpenRouter、Groq、**本地 Ollama**、**本地 LM Studio**、自定义 / 中转站。选平台自动填地址与候选模型，模型名也可手填。
  - **DeepSeek 官方（v1.3.4 按官方文档改过名）**：现行模型只有 `deepseek-flash`（= DeepSeek-V4.1-Flash-1214，1M 上下文、384K 输出，支持思考/非思考双模式）和 `deepseek-v4-pro`（= V4-Pro-0813，2026-09-14 起请求已路由到 V4.1-Flash 计费）；`deepseek-chat` / `deepseek-reasoner` 于 2026-07-24 弃用，别再用。地址 `https://api.deepseek.com`。
  - **百炼候选按账号实际开通的模型列全（21 个）**：qwen3.8-max / qwen3.8-27b / qwen4-max / qwen4-35b-a3b / qwen3.8-flash / qwen3.8-2.4t-a95b / deepseek-v4-pro-0813 / deepseek-v4.1-flash / deepseek-v4.1-flash-1214 / kimi-k3.1-pro / glm-5.4 / qwen3-vl-plus / qwen3.5-ocr / decision-model / gui-plus / tongyi-xiaomi-analysis-pro / tongyi-xiaomi-analysis-flash / qwen-flash-character / qwen-mt-plus / qwen-mt-flash / qwen-mt-lite。**一个 Key 就能调 deepseek / kimi / glm / qwen 四家**，双模型校验与多通道投票都够用。
- **DeepSeek 思考模式（v1.3.4）**：`off`（默认，发 `thinking: disabled`，答题更快更省）/ `on` / `default`（不发该字段，走官方默认=思考）。只对 `api.deepseek.com` 上的 `deepseek-*` 模型生效，别的平台与中转不受影响。
- **多通道投票（v1.3.1）**：A（主）+ B + C 三路并行答同一批题，按多数取答案；平票按「冲突时按主模型答案填入」的设置走。B/C 可用本地模型，Key 可留空。
- **设置页 v1.4.0 重构**：
  - 通道只有**单通道 / 双通道 / 三通道**三个模式，未启用的通道卡片收起但配置保留；
  - Key 按平台存进本机保险库（`keyVault`），同一平台只填一次，切换平台输入框在「空（未保存）/ 掩码 `sk-****后4位`（已保存）」之间切换，不会串显或被空值覆盖；留空表示不修改，「清除」才删除；
  - 每张通道卡片有独立**测试**按钮，只测当前平台/模型/Key，并区分 Key 无效、模型或地址错误、余额不足、限流、网络异常等；错误文案会抹掉完整 Key；
  - 设置按折叠分组组织，高级项默认收起。
- **更新检查（v1.3.2）**：启动一天一次问本仓库有没有新版；公开库不需要令牌，私有库才要填只读令牌 `contents:read`。也可点「检查更新」手动查。
- **与 OCS 协调**：页面 window 变量 `__CX_ANS_ONLY_BOOTED__`、DOM 属性 `data-cxa-booted`、状态 `data-cxa-state`（answering / answered / submitted / blocked / noquestions），配合协调版 OCS 的「把答题交给外部脚本」开关使用。

## 安装（手动方式）

1. 浏览器装 Tampermonkey / 篡改猴。
2. 新建脚本，把 `学习通答题-精简版.user.js` 全文粘进去保存。
3. 打开学习通答题页，左下角面板 → 设置：选平台 → 填 API Key → 选主模型（可选校验模型）→ 点「测试 API 连接」。

## 设置要点

- **通道模式**：默认单通道；要投票再切到双通道/三通道，对应卡片才展开。切走模式不会清空已填的 B/C 配置。
- **API Key**：按平台只填一次；已保存显示掩码，输入框留空 = 不修改，换 Key 直接输入新值，废弃 Key 点「清除」。
- **API 平台**：换平台后地址与候选模型自动跟随；「自定义 / 中转站」地址填到 `/v1` 这一层，脚本自动接 `/chat/completions`。
- **测试**：每个通道单独测；401/403 先查 Key，404 或模型报错查模型名与地址，402/余额提示查账户额度，超时/网络错误查地址、代理与跨域。
- **JSON 模式**：`auto` 下按平台与模型判断；某平台报 400 说 `response_format` 不支持，就改成 `off`。
- **校验模型**：留空 = 只问主模型一次（默认）。想查重优先用「多通道」，比同平台双模型更有效（DeepSeek 官方两个名字底层已是同一个 V4.1-Flash）。
- **多通道**：B/C 至少要填「模型 + 接口地址」才生效；本地 Ollama 需允许跨域（`OLLAMA_ORIGINS=*`）。
- **自动提交**：作业 / 章节测验默认开，考试默认关（`autoSubmitExam`，慎用）。

## 构建与自测

```bat
cd <本仓库>
python _build\assemble.py      :: 用 1.0.16 原稿 + 各 frag + 各 patch 重建 .user.js
node --check 学习通答题-精简版.user.js
node _build\smoke_test.js      :: 14 个 jsdom 用例（需 _build\node_modules 里的 jsdom，跑一遍 2~3 分钟）
```

补丁按顺序串在 `assemble.py` 里，每个 `*_patch.py` 都有幂等 `apply(text)`，锚点命中次数不对就 `SystemExit`，不会写坏文件：

```
frag0..frag5 + 1.0.16 代码区间  →  font_v127_patch  →  panel_v128_patch
  →  model_providers_patch（多平台）  →  multi_channel_patch（多通道）
  →  update_module_patch（更新检查）  →  bailian_models_patch（百炼候选）
  →  deepseek_models_patch（DeepSeek 官方模型名 + 思考模式）  →  public_repo_patch（raw 更新地址）
  →  ui_v140_patch（通道三模式 + Key 保险库 + 独立测试 + 折叠设置页）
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
- 双模型校验命中前提是「校验模型与主模型不同」；跨平台互查要用「多通道」。
- DeepSeek 官方 `deepseek-v4-pro` 现在与 `deepseek-flash` 走同一个底层模型，拿它当校验模型等于自问自答。
- Key 保险库按平台 id 存储：同一平台在 A/B/C 共用一个 Key；需要同平台多 Key 时，可在某一路选不同的中转条目。
- 供个人学习使用；脚本会把题干发给你配置的第三方模型接口，注意隐私与账号风险。
