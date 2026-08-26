"""RAG 服务 - 检索增强生成"""
from typing import Optional, Any
from pathlib import Path
import hashlib

from app.config import get_settings
from app.core.exceptions import VectorStoreError
from app.models.evidence import Archive, ArchiveChunk, SearchQuery, SearchResult, SourceType
from app.models.graph import EvidenceLevel


class RAGService:
    """检索增强生成服务"""

    def __init__(self):
        self._settings = get_settings()
        self._embeddings: dict[str, list[float]] = {}
        self._vector_store = None
        self._initialized = False
        self._embedding_model = None
        self._embedding_failed = False
        # 启动时检查嵌入模型是否可用
        self._check_embedding_model()

    def _check_embedding_model(self):
        """检查嵌入模型是否可用"""
        try:
            import importlib
            importlib.import_module('sentence_transformers')
        except ImportError:
            self._embedding_failed = True
    
    def _get_embedding_model(self):
        """获取或初始化嵌入模型"""
        if self._embedding_model is None:
            try:
                import os
                from sentence_transformers import SentenceTransformer

                model_name = 'paraphrase-multilingual-MiniLM-L12-v2'
                model_path = model_name
                cache_dir = self._settings.data_dir / 'model_cache'
                snapshots_dir = (
                    cache_dir
                    / f"models--sentence-transformers--{model_name}"
                    / "snapshots"
                )
                # The project ships a complete model snapshot. Loading the
                # snapshot directly prevents transformers from making a
                # network HEAD request on every first query.
                if snapshots_dir.exists():
                    snapshots = [
                        path for path in snapshots_dir.iterdir()
                        if path.is_dir() and (path / "config.json").exists()
                    ]
                    if snapshots:
                        model_path = str(max(snapshots, key=lambda path: path.stat().st_mtime))

                if self._settings.hf_endpoint:
                    os.environ.setdefault('HF_ENDPOINT', self._settings.hf_endpoint)
                self._embedding_model = SentenceTransformer(
                    model_path,
                    cache_folder=str(cache_dir),
                    local_files_only=model_path != model_name
                )
            except Exception as e:
                self._embedding_failed = True
                raise VectorStoreError(f"无法加载嵌入模型: {str(e)}") from e
        return self._embedding_model
    
    def _get_embedding(self, text: str) -> Optional[list[float]]:
        """获取文本嵌入向量"""
        if self._embedding_failed:
            return None

        if text in self._embeddings:
            return self._embeddings[text]

        try:
            model = self._get_embedding_model()
            embedding = model.encode(text).tolist()
            self._embeddings[text] = embedding
            return embedding
        except Exception as e:
            # 嵌入模型不可用时标记失败，后续请求直接跳过
            self._embedding_failed = True
            return None
    
    def _init_vector_store(self):
        """初始化向量存储"""
        if self._initialized:
            return

        self._initialized = True

        try:
            import chromadb
            from chromadb.config import Settings

            persist_dir = str(self._settings.embeddings_path)
            Path(persist_dir).mkdir(parents=True, exist_ok=True)

            self._vector_store = chromadb.PersistentClient(
                path=persist_dir,
                settings=Settings(anonymized_telemetry=False)
            )
            self._initialized = True
        except ImportError:
            self._vector_store = None
        except Exception as e:
            raise VectorStoreError(f"无法初始化向量存储: {str(e)}") from e
    
    def add_archive(self, archive: Archive) -> bool:
        """添加档案到向量存储"""
        self._init_vector_store()
        
        if not self._vector_store:
            return False
        
        try:
            collection = self._vector_store.get_or_create_collection(
                name="archives",
                metadata={"hnsw:space": "cosine"}
            )
            
            chunks = self._chunk_text(archive.content or "", chunk_size=500, overlap=50)

            if not chunks:
                return False
            collection.delete(where={"archive_id": archive.id})
            
            for i, chunk_content in enumerate(chunks):
                chunk_id = f"{archive.id}_chunk_{i}"
                embedding = self._get_embedding(chunk_content)
                
                collection.upsert(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    documents=[chunk_content],
                    metadatas=[{
                        "archive_id": archive.id,
                        "title": archive.title,
                        "source": archive.source,
                        "source_type": archive.source_type.value if hasattr(archive.source_type, 'value') else archive.source_type,
                        "chunk_index": i
                    }]
                )
            
            return True
        except Exception as e:
            raise VectorStoreError(f"添加档案失败: {str(e)}") from e
    
    def add_archive_dict(self, archive: dict) -> bool:
        """从字典添加档案"""
        self._init_vector_store()
        
        if not self._vector_store:
            return False
        
        try:
            collection = self._vector_store.get_or_create_collection(
                name="archives",
                metadata={"hnsw:space": "cosine"}
            )
            
            content = archive.get("content", "")
            chunks = self._chunk_text(content, chunk_size=500, overlap=50)

            if not chunks:
                return False
            collection.delete(where={"archive_id": archive["id"]})
            
            for i, chunk_content in enumerate(chunks):
                chunk_id = f"{archive['id']}_chunk_{i}"
                embedding = self._get_embedding(chunk_content)
                
                collection.upsert(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    documents=[chunk_content],
                    metadatas=[{
                        "archive_id": archive["id"],
                        "title": archive.get("title", ""),
                        "source": archive.get("source", ""),
                        "source_type": archive.get("evidence_level", "E"),
                        "chunk_index": i
                    }]
                )
            
            return True
        except Exception as e:
            raise VectorStoreError(f"添加档案失败: {str(e)}") from e
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """将文本分块"""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            chunk = text[start:end]
            
            if len(chunks) > 0 and overlap > 0:
                chunk = text[start:start + chunk_size]
            
            if chunk.strip():
                chunks.append(chunk.strip())
            
            start = end - overlap if end < text_len else end
        
        return chunks
    
    def search(
        self,
        query: SearchQuery
    ) -> list[SearchResult]:
        """向量检索"""
        self._init_vector_store()

        if not self._vector_store:
            return []

        try:
            collection = self._vector_store.get_or_create_collection(
                name="archives",
                metadata={"hnsw:space": "cosine"}
            )

            query_embedding = self._get_embedding(query.query)

            # 嵌入模型不可用时，返回空结果
            if query_embedding is None:
                return []

            where_filter = {}
            if query.source_types:
                types = [t.value if hasattr(t, 'value') else t for t in query.source_types]
                where_filter["source_type"] = {"$in": types}

            # Older bundled indexes were created before the cosine metadata
            # was applied, so Chroma treats their vectors as L2 and returns
            # distances greater than 1. Rank the small local corpus by cosine
            # explicitly to keep relevance scores stable across index versions.
            import numpy as np

            stored = collection.get(
                where=where_filter if where_filter else None,
                include=["documents", "metadatas", "embeddings"]
            )
            if not stored["ids"]:
                return []

            vectors = np.asarray(stored["embeddings"], dtype=np.float32)
            query_vector = np.asarray(query_embedding, dtype=np.float32)
            denominators = np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vector)
            similarities = np.divide(
                vectors @ query_vector,
                denominators,
                out=np.zeros(len(vectors), dtype=np.float32),
                where=denominators > 0
            )
            ranked_indices = np.argsort(-similarities)
            
            search_results = []
            seen_archives = set()
            
            for index in ranked_indices:
                doc = stored["documents"][int(index)]
                metadata = stored["metadatas"][int(index)]
                archive_id = metadata.get("archive_id", "")
                
                if archive_id in seen_archives and len(search_results) >= 5:
                    continue
                seen_archives.add(archive_id)
                
                relevance = float(similarities[int(index)])
                if relevance < query.min_confidence:
                    continue
                
                raw_source_type = metadata.get("source_type", "ARCHIVE")
                source_type_map = {
                    "A": SourceType.ARCHIVE,
                    "B": SourceType.OFFICIAL,
                    "C": SourceType.DIARY,
                    "D": SourceType.MEMOIR,
                    "E": SourceType.RESEARCH,
                }
                try:
                    source_type = SourceType(raw_source_type)
                except ValueError:
                    source_type = source_type_map.get(raw_source_type, SourceType.ARCHIVE)

                archive = Archive(
                    id=archive_id,
                    title=metadata.get("title", ""),
                    source=metadata.get("source", ""),
                    source_type=source_type,
                    metadata={"evidence_level": raw_source_type}
                )
                
                search_results.append(SearchResult(
                    archive=archive,
                    relevance_score=relevance,
                    matched_chunks=[doc],
                    highlights=[self._highlight_match(doc, query.query)]
                ))

                if len(search_results) >= query.offset + query.limit:
                    break
            
            return search_results[query.offset:query.offset + query.limit]
        except Exception as e:
            raise VectorStoreError(f"检索失败: {str(e)}") from e
    
    def _highlight_match(self, text: str, query: str) -> str:
        """高亮匹配文本"""
        words = query.split()
        highlighted = text
        
        for word in words:
            if len(word) > 2:
                import re
                pattern = re.compile(re.escape(word), re.IGNORECASE)
                highlighted = pattern.sub(f"**{word}**", highlighted)
        
        return highlighted
    
    def get_evidence_for_entity(
        self,
        entity_id: str,
        entity_name: str,
        max_results: int = 5
    ) -> list[dict]:
        """获取与实体相关的证据"""
        query = SearchQuery(
            query=f"{entity_name} {entity_id}",
            limit=max_results
        )
        
        results = self.search(query)
        
        evidence = []
        for result in results:
            evidence.append({
                "archive_id": result.archive.id,
                "title": result.archive.title,
                "source": result.archive.source,
                "source_type": result.archive.source_type.value if hasattr(result.archive.source_type, 'value') else result.archive.source_type,
                "content": result.matched_chunks[0] if result.matched_chunks else "",
                "relevance": result.relevance_score,
                "highlights": result.highlights
            })
        
        return evidence
    
    def delete_archive(self, archive_id: str) -> bool:
        """删除档案的向量数据"""
        self._init_vector_store()
        
        if not self._vector_store:
            return False
        
        try:
            collection = self._vector_store.get_or_create_collection("archives")
            
            chunks = collection.get(
                where={"archive_id": archive_id},
                include=[]
            )
            
            if chunks["ids"]:
                collection.delete(ids=chunks["ids"])
            
            return True
        except Exception:
            return False
    
    def get_stats(self) -> dict[str, Any]:
        """获取向量存储统计"""
        self._init_vector_store()
        
        if not self._vector_store:
            return {"status": "not_initialized", "total_chunks": 0}
        
        try:
            collection = self._vector_store.get_or_create_collection("archives")
            count = collection.count()
            metadata = collection.get(include=["metadatas"])["metadatas"]
            archive_count = len({
                item.get("archive_id")
                for item in metadata
                if item.get("archive_id")
            })
            
            return {
                "status": "ready",
                "total_chunks": count,
                "total_archives": archive_count
            }
        except Exception:
            return {"status": "error", "total_chunks": 0}


# 全局服务实例
_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """获取RAG服务实例"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
