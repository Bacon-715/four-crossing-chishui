# AI 推演 API 接入 PR 汇报

## PR 标题

`feat: 接入 AI 推演 API、知识图谱 RAG 与额度保护`

## 功能概述

完成四渡赤水项目的 AI API 接入，实现基于知识图谱和档案 RAG 的历史推演功能，并增加 API 调用限流和 token 额度保护。

## 已完成事项

- 接入 OpenAI 兼容格式的 AI API，模型和 API Key 从后端 `.env` 读取。
- 实现 `/api/simulation/ask` 推演接口。
- AI 返回结果增加结构化 JSON 校验，包含：
  - 推演分析
  - 推演结论
  - 可信度
  - 参考依据
  - 推演变量
- 接入知识图谱：
  - 自动匹配历史事件。
  - 查询事件相关人物、地点、组织和历史关系。
- 接入 RAG：
  - 检索相关历史档案。
  - 返回证据链、档案标题、来源和相关度。
  - 无法找到证据时返回警告。
- 增加基于知识图谱和 RAG 结果的后端可信度计算。
- 增加规则推演回退机制，AI API 不可用时仍能返回基础推演结果。
- 增加 API 限流和额度控制：
  - 每 IP 每分钟 10 次。
  - 单用户每天 50 次。
  - 每日 token 100,000。
  - 每月 token 1,000,000。
  - 年度 token 10,000,000。
- 额度数据持久化到 SQLite，服务重启后不会清零。
- 支持 Markdown、TXT、DOCX、PDF 档案抽取和 RAG 索引。
- 增加档案全量索引脚本，并支持重复执行而不产生重复分块。
- 前端推演结果增加知识图谱事实、档案证据链和警告信息展示。

## 验证结果

- 后端测试：11 项全部通过。
- 前端测试：2 项通过。
- 前端构建成功。
- Python 编译检查通过。
- RAG 索引完成：
  - 37 个档案。
  - 494 个文本分块。
  - 重复索引后数量保持不变。
- 3 个 PDF 为扫描件，没有文本层，当前暂未进入 RAG，需要后续接入 OCR。

## 使用方式

启动后端：

```powershell
cd four-crossing-backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

打开 API 调试页面：

```text
http://127.0.0.1:8000/docs
```

重新索引档案：

```powershell
.\venv\Scripts\python.exe -m app.scripts.index_archives
```

## 当前范围说明

本次已完成个人本地使用和 API 接入。

API Key 只应保存在后端 `.env` 中，不能提交到 GitHub 或放入前端代码。

