# AI Usage

> 请按本人实际参与情况核对并调整下方"本人负责"部分，确保面试时能逐项解释。

## 环境与模型

- 助手：WorkBuddy（模型：Tencent Hunyuan Hy）
- 本地环境：Windows / Python 3.14 / Node.js 22 / 无头 Google Chrome
- 任务：JLU-CP 2027 Dry Lab Technical Assessment · Task 2

## AI 生成的部分

| 内容 | AI 参与 |
|---|---|
| `prep/prepare.py` | 生成 PDB 固定列解析、筛链/去水/altLoc 过滤、5 Å 接触残基计算 |
| `prep/template.html` | 生成页面布局、CSS 配色、3Dmol 交互逻辑与全部控件 |
| `prep/build.py` | 生成"库 + 数据内联成单 HTML"的构建与离线自检 |
| `README.md` / 本文档 | 生成结构与草稿，包含预处理说明和三个问题的答案 |
| 验证流程 | 设计无头浏览器截图与断网验证命令 |

## 本人负责的部分

需求核对（以官方英文题面与中文翻译为准）、三个 PDB 结构的字段核查、接触残基结果的抽样复核、视觉方案的最终取舍、断网验证与截图确认、最终提交。

## 踩过的坑

1. **`file://` 下 `fetch()` 读本地 PDB 会被 CORS 拦截** —— 改为把清洗后的 PDB 文本直接内联为 JS 字符串，`addModel()` 只解析内存数据。
2. **`CRO` 是 `HETATM` 但不是水** —— 若按"删除全部 HETATM"处理会丢掉 GFP 发色团，因此按残基名白名单保留。
3. **`AQ4` 的链 ID 不可靠** —— 按 `resn == "AQ4"` 匹配，而不是按链过滤。
4. **altLoc 重复坐标** —— 只保留空白或 `A`，否则同一残基会出现多套原子位置。
5. **`addSurface()` 异步** —— 导出图片前需等待其 Promise，否则导出的是没有表面的画面。
6. **标签定位** —— 预处理阶段预计算 CA 锚点坐标，避免依赖库对 selection 中心的隐式行为。
7. **截图时 `file://...?query` 被 Chrome 当作文件名** —— 改用 `#hash` 参数复现不同状态，且不影响双击默认视图。

## 最有效的提示词

1. "按官方题面逐条列出 Task 2 的硬性限制，特别标出 single HTML / fully offline / no external links。"
2. "用 Python 标准库解析 PDB 固定列，计算重原子间 5 Å 接触残基，注意 CRO 是共价嵌入的 HETATM、AQ4 按残基名匹配、1BRS 以对侧链为目标。"
3. "用 3Dmol.js 实现三结构切换、六种表示且可组合、接触残基高亮加标签，所有数据内联，禁止任何运行时网络请求。"
4. "给出一套克制的科研工具风配色，避开默认绿色与彩虹色，并提供色盲友好方案。"
5. "用构建脚本把库和数据内联进单个 index.html，并检查没有外部 script / link / 锚点。"

## 人工验证记录

- `node --check` 通过（应用脚本无语法错误）；
- 页面无外部 `<script src>` / `<link href>` / 外链 `<a>`，应用代码无网络调用；
- 无头 Chrome 在 `--host-resolver-rules="MAP * ~NOTFOUND"` 下仍正常渲染；
- 三张截图分别验证 1EMA、1M17、1BRS 及色盲配色切换。
