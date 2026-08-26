from app.services.state_service import AppStateStore


def test_state_store_persists_between_instances(tmp_path):
    database = tmp_path / "state.db"
    first = AppStateStore(database)
    first.put("sessions", "one", {"value": 42})

    second = AppStateStore(database)
    assert second.get("sessions", "one") == {"value": 42}
    assert second.list("sessions") == [{"value": 42}]
    assert second.delete("sessions", "one") is True
    assert second.get("sessions", "one") is None
