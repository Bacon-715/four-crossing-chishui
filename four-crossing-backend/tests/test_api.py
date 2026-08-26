from fastapi.testclient import TestClient

from app.main import app
from app.api.routes.chat import get_evidence_agent
from app.models.chat import AgentResponse


def test_health_and_catalog_are_ready():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["knowledge_graph"].startswith("ready")

        archives = client.get("/api/evidence/archives?limit=100")
        assert archives.status_code == 200
        items = archives.json()
        assert len(items) >= 20
        assert items[0]["file_path"].startswith("/api/evidence/archive/")

        content = client.get(items[0]["file_path"])
        assert content.status_code == 200
        assert len(content.content) > 0


def test_read_models_share_consistent_counts():
    with TestClient(app) as client:
        graph = client.get("/api/knowledge/graph").json()
        stats = client.get("/api/knowledge/statistics").json()
        archives = client.get("/api/evidence/archives?limit=500").json()

        assert len(graph["nodes"]) == stats["total_entities"]
        assert stats["by_type"]["DOCUMENT"] == len(archives)


def test_administrative_writes_are_locked_without_key():
    with TestClient(app) as client:
        response = client.post(
            "/api/knowledge/entity",
            json={"id": "test", "name": "test", "type": "EVENT"},
        )
        assert response.status_code == 503


def test_simulation_accepts_and_serializes_date_range():
    with TestClient(app) as client:
        response = client.post(
            "/api/simulation/simulate",
            params={
                "scenario_id": "test-date-range",
                "start_date": "1935-01-15T00:00:00",
                "end_date": "1935-01-29T00:00:00",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["start_date"] == "1935-01-15T00:00:00"
        assert payload["end_date"] == "1935-01-29T00:00:00"
        assert client.delete(f"/api/simulation/{payload['id']}").status_code == 200


def test_streaming_chat_emits_valid_events_and_persists_messages():
    class FakeAgent:
        async def ask(self, **_kwargs):
            return AgentResponse(answer="测试回答", confidence=0.8)

    app.dependency_overrides[get_evidence_agent] = lambda: FakeAgent()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/chat/ask/stream",
                json={"question": "流式测试"},
            )
            assert response.status_code == 200
            events = [
                line.removeprefix("data: ")
                for line in response.text.splitlines()
                if line.startswith("data: ")
            ]
            assert '"type": "session"' in events[0]
            assert any('"type": "token"' in event for event in events)
            assert events[-1] == "[DONE]"

            sessions = client.get("/api/chat/history").json()
            session = next(item for item in sessions if item["title"] == "流式测试")
            assert [message["role"] for message in session["messages"]] == [
                "user",
                "assistant",
            ]
            client.delete("/api/chat/history", params={"session_id": session["id"]})
    finally:
        app.dependency_overrides.pop(get_evidence_agent, None)
