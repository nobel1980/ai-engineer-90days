from collections.abc import Generator

import pytest
from crud_api import app
from database import Base, get_db
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


def test_full_demand_crud_lifecycle() -> None:
    # 1. Create
    create_res = client.post(
        "/demands",
        json={
            "employer_name": "Al-Rajhi Construction",
            "country": "Saudi_Arabia",
            "trade": "Welder",
            "quantity": 50,
            "salary_bdt": 70000,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    demand_id = created["id"]
    assert created["country"] == "saudi_arabia"
    assert created["status"] == "open"

    # 2. List & Filter
    list_res = client.get("/demands", params={"country": "saudi_arabia"})
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # 3. Get by ID
    get_res = client.get(f"/demands/{demand_id}")
    assert get_res.status_code == 200
    assert get_res.json()["employer_name"] == "Al-Rajhi Construction"

    # 4. Partial Update (PATCH)
    patch_res = client.patch(
        f"/demands/{demand_id}",
        json={"quantity": 45, "status": "filled"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["quantity"] == 45
    assert patch_res.json()["status"] == "filled"

    # 5. Delete
    del_res = client.delete(f"/demands/{demand_id}")
    assert del_res.status_code == 204

    # 6. Verify 404 after delete
    missing_res = client.get(f"/demands/{demand_id}")
    assert missing_res.status_code == 404
