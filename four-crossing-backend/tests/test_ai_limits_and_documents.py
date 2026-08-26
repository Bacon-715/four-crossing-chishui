from zipfile import ZipFile
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.security import AIUsageLimiter
from app.services.ai_simulation_service import calculate_evidence_confidence
from app.services.document_text_service import extract_document_text
from app.services.state_service import AppStateStore


def test_usage_limits_persist_and_block_at_configured_thresholds(tmp_path):
    limiter = AIUsageLimiter(AppStateStore(tmp_path / "usage.db"))
    limiter._settings = SimpleNamespace(
        ai_daily_request_limit=2,
        ai_daily_token_budget=10,
        ai_monthly_token_budget=20,
        ai_annual_token_budget=30,
    )

    limiter.check_and_increment_request("user:test")
    limiter.check_and_increment_request("user:test")
    with pytest.raises(HTTPException) as request_error:
        limiter.check_and_increment_request("user:test")
    assert request_error.value.status_code == 429

    limiter.reserve_tokens("user:test", 10)
    with pytest.raises(HTTPException) as token_error:
        limiter.reserve_tokens("user:test", 1)
    assert token_error.value.status_code == 429

    restarted = AIUsageLimiter(AppStateStore(tmp_path / "usage.db"))
    restarted._settings = limiter._settings
    assert restarted.usage("user:test")["tokens_day"] == 10


def test_docx_text_is_extractable(tmp_path):
    document = tmp_path / "archive.docx"
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:r><w:t>四渡赤水</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>渡江机动作战</w:t></w:r></w:p></w:body></w:document>'
    )
    with ZipFile(document, "w") as archive:
        archive.writestr("word/document.xml", xml)

    assert extract_document_text(document) == "四渡赤水\n渡江机动作战"


def test_evidence_confidence_uses_retrieval_and_graph_quality():
    score = calculate_evidence_confidence(
        [{"source_type": "A", "relevance": 0.8}],
        [{"confidence": 0.6}],
    )
    assert score == 0.75
