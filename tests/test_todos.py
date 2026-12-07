import pytest
from fastapi.testclient import TestClient

from app.main import app, store


@pytest.fixture(autouse=True)
def reset_store():
    store.clear()
    yield
    store.clear()


@pytest.fixture
def client():
    return TestClient(app)


def make(client, title="Buy milk", **extra):
    resp = client.post("/todos", json={"title": title, **extra})
    assert resp.status_code == 201
    return resp.json()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_list_starts_empty(client):
    assert client.get("/todos").json() == []


def test_create_returns_201_and_todo(client):
    resp = client.post("/todos", json={"title": "Buy milk"})
    assert resp.status_code == 201
    assert resp.json() == {"id": 1, "title": "Buy milk", "done": False}


def test_create_with_done_true(client):
    assert make(client, done=True)["done"] is True


def test_ids_increment(client):
    assert [make(client, f"t{i}")["id"] for i in range(3)] == [1, 2, 3]


def test_create_rejects_empty_title(client):
    assert client.post("/todos", json={"title": ""}).status_code == 422


def test_create_rejects_missing_title(client):
    assert client.post("/todos", json={}).status_code == 422


def test_create_rejects_too_long_title(client):
    assert client.post("/todos", json={"title": "x" * 201}).status_code == 422


def test_get_existing(client):
    todo = make(client)
    resp = client.get(f"/todos/{todo['id']}")
    assert resp.status_code == 200
    assert resp.json() == todo


def test_get_missing_returns_404(client):
    resp = client.get("/todos/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo 999 not found"


def test_list_returns_all(client):
    make(client, "a")
    make(client, "b")
    assert [t["title"] for t in client.get("/todos").json()] == ["a", "b"]


def test_list_filter_by_done(client):
    make(client, "open")
    make(client, "finished", done=True)
    assert [t["title"] for t in client.get("/todos?done=true").json()] == ["finished"]
    assert [t["title"] for t in client.get("/todos?done=false").json()] == ["open"]


def test_list_search_by_title_case_insensitive(client):
    make(client, "Buy MILK")
    make(client, "buy oat milk")
    make(client, "Walk dog")
    titles = [t["title"] for t in client.get("/todos?q=milk").json()]
    assert titles == ["Buy MILK", "buy oat milk"]
    assert client.get("/todos?q=nothing").json() == []


def test_list_search_combined_with_done(client):
    make(client, "Buy milk")
    make(client, "Drink milk", done=True)
    make(client, "Walk dog")
    assert [t["title"] for t in client.get("/todos?q=milk&done=false").json()] == ["Buy milk"]
    assert [t["title"] for t in client.get("/todos?q=milk&done=true").json()] == ["Drink milk"]


def test_list_empty_search_returns_all(client):
    make(client, "a")
    make(client, "b", done=True)
    assert client.get("/todos?q=").json() == client.get("/todos").json()
    assert len(client.get("/todos?q=").json()) == 2


def test_patch_marks_done_and_keeps_title(client):
    todo = make(client)
    resp = client.patch(f"/todos/{todo['id']}", json={"done": True})
    assert resp.status_code == 200
    assert resp.json() == {"id": todo["id"], "title": "Buy milk", "done": True}


def test_patch_changes_title(client):
    todo = make(client)
    resp = client.patch(f"/todos/{todo['id']}", json={"title": "Buy oat milk"})
    assert resp.json()["title"] == "Buy oat milk"
    assert client.get(f"/todos/{todo['id']}").json()["title"] == "Buy oat milk"


def test_patch_missing_returns_404(client):
    assert client.patch("/todos/42", json={"done": True}).status_code == 404


def test_patch_rejects_empty_title(client):
    todo = make(client)
    assert client.patch(f"/todos/{todo['id']}", json={"title": ""}).status_code == 422


def test_delete_removes_todo(client):
    todo = make(client)
    resp = client.delete(f"/todos/{todo['id']}")
    assert resp.status_code == 204
    assert resp.content == b""
    assert client.get(f"/todos/{todo['id']}").status_code == 404


def test_delete_missing_returns_404(client):
    resp = client.delete("/todos/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo 999 not found"


def test_delete_twice_returns_404_second_time(client):
    todo = make(client)
    assert client.delete(f"/todos/{todo['id']}").status_code == 204
    assert client.delete(f"/todos/{todo['id']}").status_code == 404


def test_list_default_limit_is_20(client):
    for i in range(25):
        make(client, f"t{i}")
    assert [t["id"] for t in client.get("/todos").json()] == list(range(1, 21))


def test_list_limit_and_offset(client):
    for i in range(5):
        make(client, f"t{i}")
    assert [t["id"] for t in client.get("/todos?limit=2").json()] == [1, 2]
    assert [t["id"] for t in client.get("/todos?limit=2&offset=2").json()] == [3, 4]
    assert [t["id"] for t in client.get("/todos?offset=3").json()] == [4, 5]
    assert client.get("/todos?offset=10").json() == []


def test_list_pagination_applies_after_filters(client):
    for i in range(4):
        make(client, f"open{i}")
        make(client, f"done{i}", done=True)
    titles = [t["title"] for t in client.get("/todos?done=true&limit=2&offset=1").json()]
    assert titles == ["done1", "done2"]


@pytest.mark.parametrize("query", ["limit=0", "limit=-1", "offset=-1", "limit=abc"])
def test_list_rejects_invalid_pagination(client, query):
    assert client.get(f"/todos?{query}").status_code == 422
