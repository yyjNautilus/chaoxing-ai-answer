# 学习通 AI 答题 · 精简版

超星学习通（chaoxing / edu.cn 等）网页上的**只答题**油猴脚本：看到题目就答 → 答完提交 → 题目页还有「下一页」就先翻页继续答，最后一页才提交。
可以与 OCS 网课助手并存：视频与章节翻页交给 OCS，题目页内翻页与提交交给本脚本。

> 本仓库已**公开**，多条地址可直接安装；自备模型 API Key（脚本只把题干发给你自己填的接口，不经过任何中间服务器）。

作者：**yyjNautilus** ｜ 许可：**MIT**（见 `LICENSE`）｜ 主页 / 反馈：`https://github.com/yyjNautilus/chaoxing-ai-answer`

## 当前版本

| 项 | 值 |
|---|---|
| 版本 | **1.4.7** |
| 文件 | `学习通答题-精简版.user.js` |
| 作者 | yyjNautilus |
| 规模 | 6849 行 / 约 1.37 MB（内嵌 20902 条字形指纹，不联网拉字体表） |
| 自测 | `node --check` 通过；分发地址实测：jsDelivr / ghproxy.net / raw 均返回最新版（gh-proxy.com 有 CDN 缓存，可能短暂滞后） |

## 一键安装（三条地址，任选一条，装到的都是同一份 1.4.7）

**① 主推 · jsDelivr（公共 CDN，国内实测 1.4 MB 约 0.7 秒，最省事）**

```
https://cdn.jsdelivr.net/gh/yyjNautilus/chaoxing-ai-answer@main/%E5%AD%A6%E4%B9%A0%E9%80%9A%E7%AD%94%E9%A2%98-%E7%B2%BE%E7%AE%80%E7%89%88.user.js
```

**② 备用 · ghproxy.net（GitHub 加速，支持 Range 分段）**

```
https://ghproxy.net/https://raw.githubusercontent.com/yyjNautilus/chaoxing-ai-answer/main/%E5%AD%A6%E4%B9%A0%E9%80%9A%E7%AD%94%E9%A2%98-%E7%B2%BE%E7%AE%80%E7%89%88.user.js
```

**③ 备用 · GitHub 直连 raw（境外网络最快）**

```
https://raw.githubusercontent.com/yyjNautilus/chaoxing-ai-answer/main/%E5%AD%A6%E4%B9%A0%E9%80%9A%E7%AD%94%E9%A2%98-%E7%B2%BE%E7%AE%80%E7%89%88.user.js
```

（文件名是中文，那串 `%E5%AD%A6...` 就是 `学习通答题-精简版.user.js` 的百分号编码；整行复制，别手动改编码，错一个字节就 404。）

打开后篡改猴会显示脚本安装页（能看到版本号与代码预览），点「安装」即可。三条都打不开时，把 `.user.js` 文件发给别人、**拖进浏览器窗口**，篡改猴同样弹安装页。

> `@updateURL` / `@downloadURL` 仍指向 ③ 号 raw 地址；但脚本 **v1.4.5 起自己带下载器**，不依赖篡改猴那套更新，见下面「更新」。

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
- **更新检查（v1.4.5 改）**：启动后一天一次问「有没有新版」。**不再依赖 `api.github.com`**（国内常被 RST），改为按镜像读文件头 4KB 直接解析 `@version`，拿不到才回退 GitHub API；公开库不需要令牌。也可在面板点「检查脚本更新」手动查。
- **与 OCS 协调**：页面 window 变量 `__CX_ANS_ONLY_BOOTED__`、DOM 属性 `data-cxa-booted`、状态 `data-cxa-state`（answering / answered / submitted / blocked / noquestions），配合协调版 OCS 的「把答题交给外部脚本」开关使用。

## 更新（v1.4.4 起内置下载器，v1.4.5 起多镜像）

面板 →「更新与维护」有两个按钮：

- **检查脚本更新**：按镜像读文件头拿 `@version` 比对（raw → ghproxy.net → gh-proxy.com → jsDelivr，取到第一个能用的）
- **下载并安装更新（直连+镜像+分段）**：真的下载新版本

下载器策略（照搬自本机另一套「校园网自动连接助手」的实现）：

1. 直连 GitHub → 失败按 `ghproxy.net` → `gh-proxy.com` → `jsDelivr` 依次兜底，每个地址重试一次
2. 文件 ≥1 MB 走 **8 段 Range 并发**，服务器不认 Range 就自动回退单连接
3. 下完校验**字节总数 + `==UserScript==` 头 + `@version`**，不符丢弃重下
4. 校验通过后把新版 `.user.js` 存进浏览器「下载」目录，篡改猴随即弹安装页 → 点「安装」完成

> 最后那一步「安装」必须手点：浏览器不允许用户脚本静默替换自己。这是所有 userscript 的共同限制。

2026-12-30 实测（本机网络）：`jsDelivr` 整份 1.37 MB 0.7 s；`ghproxy.net` 206 支持分段、探测 2.4 s；`gh-proxy.com` 有 CDN 缓存（可能暂给旧版）；直连 raw 11 s 且分段会 `Connection reset`。

> **发版后如需 jsDelivr 立刻给最新版**，访问一次清缓存接口（返回 `"status":"finished"` 即生效，秒级）：
> `https://purge.jsdelivr.net/gh/yyjNautilus/chaoxing-ai-answer@main/<URL 编码后的文件名>`
> 不清也能自己过期，但会滞后；ghproxy.net / raw 没有这层缓存。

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
  →  wait_ready_patch（v1.4.3：iframe 深层题目「等题目就绪」）
  →  update_downloader_patch（v1.4.4：内置更新下载器，多镜像 + 8 段 Range）
  →  public_channel_patch（v1.4.5：镜像版本探测 + jsDelivr 兜底）
  →  author_patch（v1.4.6：署名改 yyjNautilus、补 homepage/support、License）
→  legibility_patch（v1.4.7：密文可读率只按 PUA 判，明文题干不再被误标、字体噪音降为一次）
```

（`wait_ready_patch` / `update_downloader_patch` / `public_channel_patch` 也可以对成品单独跑，脚本自带锚点唯一性校验与改前备份。）

## 目录

```
学习通答题-精简版.user.js      成品（装进篡改猴的就是它）
学习通答题-精简版_说明.md      详细变更与排错记录（按时间追加）
安装与更新说明.md              可直接转发给别人的安装/更新说明（三条地址 + 验证步骤）
LICENSE                        MIT 许可（Copyright (c) 2026 yyjNautilus）
_build/                        构建与自测脚本、字形表 table.json、片段 frag*.js、各 patch
                              探路：dl_probe.mjs（下载链路）/ mirror_probe.mjs（镜像可用性）/ jsd_check.mjs（jsDelivr）
                              运维：check_remote.py（远端版本核对）/ scan_secrets.py（提交前密钥扫描）
老版/20261118_1627_源1.0.16_篡改猴脚本_改前备份.txt   构建所需的原始底稿
```

## 更新日志

| 版本 | 要点 |
|---|---|
| 1.4.7 | **修「一直弹面板、完全不答题」**：`markUnreadable` 改成先看文本里有没有 PUA 私用区字符再标记（老版按 `.font-cxsecret` 类名一刀切，而超星给选项字母 A/B/C/D 也套了这个类，导致每题可读率 0% → 命中「密文不硬答」全线跳过）；`legibilityOf` 前加明文直通；字体下载/解析失败按 URL+格式去重，只报一次，不再刷屏；解析前先认字体容器格式（TTF/WOFF/WOFF2/HTML）| 
| 1.4.6 | 署名改为 yyjNautilus（`@author` / `@copyright`），补 `@homepageURL` / `@supportURL`；仓库加 `LICENSE`（MIT）。`@namespace` 故意保持不变，避免篡改猴把新版当成另一个脚本 |
| 1.4.5 | 版本探测改走镜像读文件头（不再依赖 `api.github.com`）；下载兜底加 jsDelivr；`updateMirrorUrls` 支持 `jsDelivr` 的 `gh/<repo>@main/<file>` 形式 |
| 1.4.4 | **内置更新下载器**：直连 + 镜像兜底、≥1 MB 8 段 Range 并发、下载后校验字节数/脚本头/版本；面板新增「下载并安装更新」 |
| 1.4.3 | iframe 深层题目「等题目就绪」：读到 0 题时轮询等待（强制 20 s / 自动 8 s），按钮触发后 1.2 s、3.2 s 各补发一次指令，修掉时序竞态导致的「本页识别到 0 题」 |
| 1.4.1 / 1.4.2 | 字体等待与密文不硬答（详见 `学习通答题-精简版_说明.md`） |

## 限制

- 只负责答题，不碰视频播放、文档滚动、章节任务点与自动下一节（那些交给 OCS）。
- 装完/更新完必须**刷新一次学习通页面**，面板才会跑新代码；确认版本看面板日志里打印的 `v1.4.7`，或篡改猴管理面板里该脚本的版本号。
- 双模型校验命中前提是「校验模型与主模型不同」；跨平台互查要用「多通道」。
- DeepSeek 官方 `deepseek-v4-pro` 现在与 `deepseek-flash` 走同一个底层模型，拿它当校验模型等于自问自答。
- Key 保险库按平台 id 存储：同一平台在 A/B/C 共用一个 Key；需要同平台多 Key 时，可在某一路选不同的中转条目。
- 供个人学习使用；脚本会把题干发给你配置的第三方模型接口，注意隐私与账号风险。
