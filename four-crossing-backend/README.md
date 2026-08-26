# 四渡赤水知识图谱后端

基于 FastAPI、SQLite、ChromaDB 和 sentence-transformers 的档案证据约束型知识图谱服务。

## 环境

- Python 3.12–3.14
- 依赖版本已锁定在 `requirements.txt`
- 开发与测试依赖位于 `requirements-dev.txt`

```powershell
python -m pip install -r requirements-dev.txt
```

复制 `.env.example` 为 `.env`。AI Key 是可选项；不配置时，问答使用本地档案检索，推演自动使用规则引擎。

管理写接口默认锁定。需要知识图谱增删改或档案上传时，请配置：

```env
ADMIN_API_KEY=请替换为足够长的随机值
```

调用管理接口时发送请求头 `X-API-Key`。

## 启动

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 健康检查：http://127.0.0.1:8000/health
- API 文档：http://127.0.0.1:8000/docs

## 数据

- 知识图谱：`data/knowledge_graph.db`
- 向量索引：`data/embeddings/`
- 会话、推演与上传元数据：`data/app_state.db`
- 原始史料目录：默认读取 `../四渡赤水史料`

档案文件只能通过目录中的确定 ID 访问，服务不会接受任意文件系统路径。

## 测试

```powershell
python -m pytest
```
