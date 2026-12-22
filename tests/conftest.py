import models
import pytest
from database import get_db
from fastapi.testclient import TestClient
from test_database import TestingSessionLocal, test_engine

from main import app


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    models.Base.metadata.create_all(bind=test_engine)

    yield

    models.Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def db_session():
    db = TestingSessionLocal()

    #Start with a clean todos table
    db.query(models.Todo).delete()
    db.commit()

    yield db

    #Clean up after the test
    db.rollback()
    db.query(models.Todo).delete()
    db.commit()

    db.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
