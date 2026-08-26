"""FastAPI 应用入口"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.core.exceptions import KGException
from app.api.routes import knowledge, chat, evidence, simulation

__version__ = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """应用生命周期管理"""
    settings = get_settings()

    print(f"启动四渡赤水知识图谱后端 v{__version__}")
    print(f"调试模式: {settings.debug}")
    
    from app.services.sqlite_kg_service import KGService
    from app.services.rag_service import RAGService
    
    try:
        kg_service = KGService()
        stats = kg_service.get_stats()
        print(f"知识图谱状态: {stats}")
    except Exception as e:
        print(f"警告: 知识图谱初始化失败 - {e}")
    
    try:
        rag_service = RAGService()
        stats = rag_service.get_stats()
        print(f"向量存储状态: {stats}")
    except Exception as e:
        print(f"警告: 向量存储初始化失败 - {e}")
    
    yield
    
    print("关闭四渡赤水知识图谱后端")



app = FastAPI(
    title="四渡赤水时序知识图谱系统",
    description="""
## 系统简介

基于档案证据约束型的四渡赤水历史知识图谱系统后端。

### 核心功能

- **知识图谱管理**: 实体、关系、图谱查询
- **证据约束问答**: 基于原始档案的智能问答
- **档案检索**: 向量化的史料检索
- **历史推演**: 决策方案模拟与评估

### 设计原则

1. **证据约束**: 所有答案必须有档案依据
2. **三级追溯**: 结论 -> 证据 -> 原文
3. **史料分级**: A(原始档案) > B(官方) > C(日记) > D(回忆录) > E(研究)
    """,
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(KGException)
async def kg_exception_handler(request: Request, exc: KGException):
    """业务异常处理器"""
    return JSONResponse(
        status_code=500,
        content={
            "code": exc.code,
            "message": exc.message
        }
    )


@app.get("/", tags=["健康检查"])
async def root():
    """系统健康检查"""
    return {
        "name": "四渡赤水时序知识图谱系统",
        "version": __version__,
        "status": "running"
    }


@app.get("/health", tags=["健康检查"])
async def health_check():
    """详细健康检查"""
    status = {
        "api": "healthy",
        "version": __version__
    }

    try:
        from app.services.sqlite_kg_service import get_kg_service
        kg = get_kg_service()
        stats = kg.get_stats()
        status["knowledge_graph"] = f"ready ({stats['total_entities']} entities, {stats['total_relations']} relations)"
    except Exception as e:
        status["knowledge_graph"] = f"error: {str(e)}"

    try:
        from app.services.rag_service import get_rag_service
        rag = get_rag_service()
        stats = rag.get_stats()
        status["vector_store"] = stats.get("status", "unknown")
    except Exception as e:
        status["vector_store"] = f"error: {str(e)}"

    return status


app.include_router(knowledge.router)
app.include_router(chat.router)
app.include_router(evidence.router)
app.include_router(simulation.router)


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
