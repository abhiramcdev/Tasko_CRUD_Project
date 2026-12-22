from enum import StrEnum
from uuid import UUID, uuid7

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)  # pydantic is used to define the structure of the data

from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy.orm import Session
import models
from database import get_db
from typing import Literal
from datetime import datetime


app = FastAPI(
    title="Tasko API",
    description="A backend API for managing trip to-dos.",
    version="1.0.0",
)


# Allowed task statuses
class Status(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


# Structure of a new task
class TodoCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    status: Status = Status.TODO

# For Patch
class TodoUpdate(BaseModel):
    name: str = Field(default=None, min_length=1, max_length=200)
    status: Status = None


# Structure of the response
class TodoRead(TodoCreate):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TodoListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    todos: list[TodoRead]


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "message": "Tasko API is running."}


# Create a new task
@app.post("/todos", response_model=TodoRead, status_code=201)
def create_todo(todo: TodoCreate, db: Session = Depends(get_db)):
    new_todo = models.Todo(
        name = todo.name,
        status = todo.status.value
    )

    db.add(new_todo)
    db.commit()
    db.refresh(new_todo)

    return new_todo

# Read a task
@app.get("/todos/{todo_id}", response_model = TodoRead)
def get_todo(todo_id: UUID, db: Session = Depends(get_db)):
    todo = db.query(models.Todo).filter(
        models.Todo.id == todo_id
    ).first()
    
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo Not Found")

    return todo


# Read all tasks
@app.get("/todos", response_model=TodoListResponse)
def get_todos(
    status: Status | None = None,
    search: str | None = None,
    sort_by: Literal["name", "status", "created_at"] | None = None,
    sort_order: Literal["asc", "desc"] = "asc",
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    query = db.query(models.Todo)

    # Filtering
    if status is not None:
        query = query.filter(models.Todo.status == status.value)

    # Searching
    if search is not None:
        query = query.filter(
            models.Todo.name.ilike(f"%{search}%")
        )

    # Sorting
    if sort_by is not None:
        if sort_by == "name":
            column = models.Todo.name
        elif sort_by == "status":
            column = models.Todo.status
        else:
            column = models.Todo.created_at

        if sort_order == "desc":
            query = query.order_by(column.desc(), models.Todo.id.asc())
        else:
            query = query.order_by(column.asc(), models.Todo.id.desc())

    
    # Pagination
    total = query.count()
    todos = query.limit(limit).offset(offset).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "todos": todos
    }


# Update a task
@app.put("/todos/{todo_id}", response_model=TodoRead)
def update_todo(todo_id: UUID, updated_todo: TodoCreate, db: Session = Depends(get_db)):
    todo = db.query(models.Todo).filter(
        models.Todo.id == todo_id
    ).first()

    if todo is None:
        raise HTTPException(status_code=404, detail="Todo Not Found")

    todo.name = updated_todo.name
    todo.status = updated_todo.status.value

    db.commit()
    db.refresh(todo)

    return todo

# Patch a task
@app.patch("/todos/{todo_id}", response_model=TodoRead)
def patch_todo(
    todo_id: UUID,
    updated_todo: TodoUpdate,
    db: Session = Depends(get_db)):

    todo = db.query(models.Todo).filter(
        models.Todo.id == todo_id
    ).first()

    if todo is None:
        raise HTTPException(status_code=404,detail="Todo Not Found")
    
    update_data = updated_todo.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400,detail="No fields provided for update")

    for key, value in update_data.items():
        if value is not None:
            setattr(todo, key, value.value if isinstance(value, Status) else value)

    db.commit()
    db.refresh(todo)

    return todo

# Delete a task
@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: UUID, db: Session = Depends(get_db)):
    todo = db.query(models.Todo).filter(
        models.Todo.id == todo_id
    ).first()
    
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo Not Found")

    deleted_todo = {
        "id": str(todo.id),
        "name": todo.name,
        "status": todo.status
    }

    db.delete(todo)
    db.commit()

    return {
        "message": "Todo deleted successfully",
        "deleted_todo": deleted_todo
    }

