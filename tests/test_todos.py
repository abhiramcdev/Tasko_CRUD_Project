from uuid import UUID

import models


def test_create_todos(client,db_session):
    payload = {"name": "Learn Pytest"}

    response = client.post("/todos", json=payload)

    #Check HTTP response
    assert response.status_code == 201

    data = response.json()

    #Check response data
    assert data["name"] == "Learn Pytest"
    assert data["status"] == "todo"

    #Check whether a valid UUIS was generated
    todo_id = UUID(data["id"])

    #Verify that the Todo exists in PostgresSQL
    saved_todo = db_session.query(models.Todo).filter(
        models.Todo.id == todo_id
    ).first()

    assert saved_todo is not None 
    assert saved_todo.name == "Learn Pytest"
    assert saved_todo.status == "todo"

def test_create_todo_without_name(client):
    response = client.post("/todos", json={})

    assert response.status_code == 422

    data = response.json()

    assert data["detail"][0]["type"] == "missing"
    assert data["detail"][0]["loc"] == ["body", "name"]
    assert data["detail"][0]["msg"] == "Field required"

    
def test_create_todo_with_empty_name(client):
    payload = {"name": ""}

    response = client.post("/todos", json=payload)

    assert response.status_code == 422

    data = response.json()

    assert data["detail"][0]["type"] == "string_too_short"
    assert data["detail"][0]["loc"] == ["body", "name"]
    assert data["detail"][0]["msg"] == "String should have at least 1 character"

def test_create_todo_with_long_name(client):
    payload = {"name": "A" * 201}

    response = client.post("/todos", json=payload)

    assert response.status_code == 422

    data = response.json()

    assert data["detail"][0]["type"] == "string_too_long"
    assert data["detail"][0]["loc"] == ["body", "name"]
    assert data["detail"][0]["msg"] == "String should have at most 200 characters"


def test_create_todo_with_invalid_status(client):
    payload = {
        "name": "Learn Pytest",
        "status": "invalid_status"
    }

    response = client.post("/todos", json=payload)

    assert response.status_code == 422

    data = response.json()

    assert data["detail"][0]["type"] == "enum"
    assert data["detail"][0]["loc"] == ["body", "status"]


def test_get_all_todos(client):
    #Arrange: Create two Todos
    client.post("/todos", json={
        "name": "Learn FastAPI",
        "name": "Learn Pytest"
    })

    ##Act: Retrieve all Todos
    response = client.get("/todos")

    #Assert: Verify the response
    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["limit"] == 10
    assert data["offset"] == 0
    assert len(data["todos"]) == 2

    todo_names = {todo["name"] for todo in data["todos"]}
    assert todo_names == {"Learn FastAPI", "Learn Pytest"}