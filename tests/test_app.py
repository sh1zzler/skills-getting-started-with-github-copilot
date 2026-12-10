from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture(autouse=True)
def isolate_activities(monkeypatch):
    monkeypatch.setattr(app_module, "activities", deepcopy(app_module.activities))


@pytest.fixture
def client():
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    activities = response.json()
    assert activity_name in activities
    assert activities[activity_name]["participants"] == [
        "michael@mergington.edu",
        "daniel@mergington.edu",
    ]


def test_signup_adds_participant(client):
    # Arrange
    email = "new-student@mergington.edu"

    # Act
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": email},
    )
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for Chess Club"
    }
    assert email in activities["Chess Club"]["participants"]


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    params = {"email": "new-student@mergington.edu"}

    # Act
    first_response = client.post("/activities/Chess Club/signup", params=params)
    duplicate_response = client.post("/activities/Chess Club/signup", params=params)

    # Assert
    assert first_response.status_code == 200
    assert duplicate_response.status_code == 400
    assert duplicate_response.json()["detail"] == (
        "Student already signed up for this activity"
    )


def test_signup_rejects_unknown_activity(client):
    # Arrange
    params = {"email": "new-student@mergington.edu"}

    # Act
    response = client.post(
        "/activities/Unknown Activity/signup",
        params=params,
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    # Arrange
    email = "new-student@mergington.edu"
    client.post("/activities/Chess Club/signup", params={"email": email})

    # Act
    response = client.delete("/activities/Chess Club/signup", params={"email": email})
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from Chess Club"}
    assert email not in activities["Chess Club"]["participants"]


def test_unregister_rejects_unregistered_participant(client):
    # Arrange
    params = {"email": "not-signed-up@mergington.edu"}

    # Act
    response = client.delete(
        "/activities/Chess Club/signup",
        params=params,
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
    # Arrange
    params = {"email": "new-student@mergington.edu"}

    # Act
    response = client.delete(
        "/activities/Unknown Activity/signup",
        params=params,
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_root_redirects_to_static_page(client):
    # Arrange
    redirect_path = "/static/index.html"

    # Act
    redirect_response = client.get("/", follow_redirects=False)
    page_response = client.get(redirect_path)

    # Assert
    assert redirect_response.status_code == 307
    assert redirect_response.headers["location"] == redirect_path
    assert page_response.status_code == 200
    assert "Mergington High School" in page_response.text
