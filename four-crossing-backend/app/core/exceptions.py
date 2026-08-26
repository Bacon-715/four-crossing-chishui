"""自定义异常"""
from fastapi import HTTPException, status


class KGException(Exception):
    """知识图谱基础异常"""
    def __init__(self, message: str, code: str = "KG_ERROR"):
        self.message = message
        self.code = code
        super().__init__(self.message)


class EntityNotFoundError(KGException):
    """实体未找到"""
    def __init__(self, entity_id: str):
        super().__init__(
            message=f"实体未找到: {entity_id}",
            code="ENTITY_NOT_FOUND"
        )


class RelationNotFoundError(KGException):
    """关系未找到"""
    def __init__(self, entity_id: str):
        super().__init__(
            message=f"关系未找到: {entity_id}",
            code="RELATION_NOT_FOUND"
        )


class EvidenceNotFoundError(KGException):
    """证据未找到"""
    def __init__(self, evidence_id: str):
        super().__init__(
            message=f"证据未找到: {evidence_id}",
            code="EVIDENCE_NOT_FOUND"
        )


class ArchiveNotFoundError(KGException):
    """档案未找到"""
    def __init__(self, archive_id: str):
        super().__init__(
            message=f"档案未找到: {archive_id}",
            code="ARCHIVE_NOT_FOUND"
        )


class SimulationError(KGException):
    """推演错误"""
    def __init__(self, message: str):
        super().__init__(
            message=f"推演失败: {message}",
            code="SIMULATION_ERROR"
        )


class AgentError(KGException):
    """Agent执行错误"""
    def __init__(self, message: str):
        super().__init__(
            message=f"Agent执行失败: {message}",
            code="AGENT_ERROR"
        )


# neo4j removed


class VectorStoreError(KGException):
    """向量存储错误"""
    def __init__(self, message: str):
        super().__init__(
            message=f"向量存储错误: {message}",
            code="VECTOR_STORE_ERROR"
        )


def raise_http_exception(error: KGException) -> HTTPException:
    """将业务异常转换为HTTP异常"""
    status_map = {
        "ENTITY_NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "RELATION_NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "EVIDENCE_NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "ARCHIVE_NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "SIMULATION_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "AGENT_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "VECTOR_STORE_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
    }
    
    status_code = status_map.get(error.code, status.HTTP_400_BAD_REQUEST)
    return HTTPException(
        status_code=status_code,
        detail={
            "code": error.code,
            "message": error.message
        }
    )
