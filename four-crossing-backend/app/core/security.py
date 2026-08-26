"""安全相关功能"""
from typing import Optional
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from threading import RLock

from fastapi import Header, HTTPException, Request, status
from pydantic import BaseModel

from app.config import get_settings
from app.services.state_service import AppStateStore, get_state_store


class APIKey(BaseModel):
    """API密钥模型"""
    key_id: str
    key_hash: str
    name: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    is_active: bool = True


class APIKeyManager:
    """API密钥管理器"""
    
    def __init__(self):
        self._keys: dict[str, APIKey] = {}
    
    @staticmethod
    def hash_key(api_key: str) -> str:
        """对API密钥进行哈希"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def create_key(self, name: str, expires_days: Optional[int] = None) -> tuple[str, APIKey]:
        """创建新的API密钥"""
        raw_key = f"kg_{secrets.token_urlsafe(32)}"
        key_id = secrets.token_hex(8)
        
        expires_at = None
        if expires_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_days)
        
        api_key = APIKey(
            key_id=key_id,
            key_hash=self.hash_key(raw_key),
            name=name,
            created_at=datetime.now(timezone.utc),
            expires_at=expires_at
        )
        
        self._keys[key_id] = api_key
        return raw_key, api_key
    
    def verify_key(self, raw_key: str) -> Optional[APIKey]:
        """验证API密钥"""
        key_hash = self.hash_key(raw_key)
        
        for key in self._keys.values():
            if key.key_hash == key_hash and key.is_active:
                if key.expires_at and key.expires_at < datetime.now(timezone.utc):
                    return None
                return key
        return None
    
    def revoke_key(self, key_id: str) -> bool:
        """撤销API密钥"""
        if key_id in self._keys:
            self._keys[key_id].is_active = False
            return True
        return False


# 全局密钥管理器实例
api_key_manager = APIKeyManager()


async def verify_api_key(x_api_key: Optional[str] = Header(None)) -> Optional[APIKey]:
    """验证API密钥的依赖注入"""
    if not x_api_key:
        return None
    
    key = api_key_manager.verify_key(x_api_key)
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效或已过期的API密钥"
        )
    return key


async def require_admin_api_key(
    x_api_key: Optional[str] = Header(None),
) -> str:
    """Protect administrative data mutations with a configured static key."""
    from app.config import get_settings

    configured_key = get_settings().admin_api_key
    if not configured_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="管理写接口未启用；请先配置 ADMIN_API_KEY",
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, configured_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的管理 API Key",
        )
    return x_api_key


class RateLimiter:
    """简单的速率限制器"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[datetime]] = {}
    
    def check_rate_limit(self, client_id: str) -> tuple[bool, int]:
        """
        检查速率限制
        返回: (是否允许, 剩余请求数)
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=self.window_seconds)
        
        if client_id not in self._requests:
            self._requests[client_id] = []
        
        # 清理过期记录
        self._requests[client_id] = [
            t for t in self._requests[client_id] if t > cutoff
        ]
        
        current_count = len(self._requests[client_id])
        
        if current_count >= self.max_requests:
            return False, 0
        
        self._requests[client_id].append(now)
        return True, self.max_requests - current_count - 1


# 全局速率限制器
rate_limiter = RateLimiter(
    max_requests=get_settings().ai_rate_limit_per_minute,
    window_seconds=60,
)

class AIUsageLimiter:
    """Persist daily request and token budgets in the application state DB."""

    namespace = "ai_usage"

    def __init__(self, state_store: Optional[AppStateStore] = None):
        from app.config import get_settings

        self._settings = get_settings()
        self._state = state_store or get_state_store()
        self._lock = RLock()

    @staticmethod
    def _periods(now: Optional[datetime] = None) -> tuple[str, str, str]:
        current = now or datetime.now(timezone.utc)
        return (
            current.strftime("%Y-%m-%d"),
            current.strftime("%Y-%m"),
            current.strftime("%Y"),
        )

    @staticmethod
    def _key(principal: str) -> str:
        return hashlib.sha256(principal.encode("utf-8")).hexdigest()

    def _load(self, principal: str) -> tuple[str, dict]:
        day, month, year = self._periods()
        key = self._key(principal)
        usage = self._state.get(self.namespace, key) or {}
        if usage.get("day") != day:
            usage["day"] = day
            usage["requests_day"] = 0
            usage["tokens_day"] = 0
        if usage.get("month") != month:
            usage["month"] = month
            usage["tokens_month"] = 0
        if usage.get("year") != year:
            usage["year"] = year
            usage["tokens_year"] = 0
        usage.setdefault("requests_day", 0)
        usage.setdefault("tokens_day", 0)
        usage.setdefault("tokens_month", 0)
        usage.setdefault("tokens_year", 0)
        return key, usage

    def _save(self, key: str, usage: dict) -> None:
        self._state.put(self.namespace, key, usage)

    def check_and_increment_request(self, principal: str) -> None:
        with self._lock:
            key, usage = self._load(principal)
            limit = self._settings.ai_daily_request_limit
            if usage["requests_day"] >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"单用户每日请求已达到 {limit} 次限制",
                )
            usage["requests_day"] += 1
            self._save(key, usage)

    def reserve_tokens(self, principal: str, estimated_tokens: int) -> dict:
        """Reserve a conservative token estimate before calling the provider."""
        amount = max(1, int(estimated_tokens))
        with self._lock:
            key, usage = self._load(principal)
            limits = {
                "tokens_day": self._settings.ai_daily_token_budget,
                "tokens_month": self._settings.ai_monthly_token_budget,
                "tokens_year": self._settings.ai_annual_token_budget,
            }
            for field, limit in limits.items():
                if usage[field] + amount > limit:
                    labels = {
                        "tokens_day": "每日",
                        "tokens_month": "每月",
                        "tokens_year": "年度",
                    }
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"{labels[field]} token 额度已用尽（限制 {limit:,}）",
                    )

            for field in limits:
                usage[field] += amount
            self._save(key, usage)
            return {
                "estimated_tokens": amount,
                "daily_tokens": usage["tokens_day"],
                "monthly_tokens": usage["tokens_month"],
                "annual_tokens": usage["tokens_year"],
            }

    def usage(self, principal: str) -> dict:
        with self._lock:
            _key, usage = self._load(principal)
            return dict(usage)


ai_usage_limiter = AIUsageLimiter()


def get_ai_principal(request: Request) -> str:
    """Use an explicit identity when available, otherwise fall back to IP."""
    user_id = request.headers.get("X-User-ID")
    if user_id:
        return f"user:{user_id.strip()}"
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return f"api-key:{hashlib.sha256(api_key.encode('utf-8')).hexdigest()}"
    client_id = request.client.host if request.client else "unknown"
    return f"ip:{client_id}"


def estimate_tokens(text: str, max_output_tokens: Optional[int] = None) -> int:
    """Conservative estimate used for pre-call budget reservation."""
    from app.config import get_settings

    output = max_output_tokens or get_settings().ai_max_output_tokens
    return max(1, (len(text) + 1) // 2 + output)


async def enforce_daily_request_limit(request: Request) -> None:
    ai_usage_limiter.check_and_increment_request(get_ai_principal(request))


def reserve_ai_tokens(request: Request, text: str, max_output_tokens: Optional[int] = None) -> dict:
    return ai_usage_limiter.reserve_tokens(
        get_ai_principal(request),
        estimate_tokens(text, max_output_tokens),
    )


async def enforce_rate_limit(request: Request) -> None:
    client_id = request.client.host if request.client else "unknown"
    allowed, _remaining = rate_limiter.check_rate_limit(client_id)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="请求过于频繁，请稍后重试",
        )
