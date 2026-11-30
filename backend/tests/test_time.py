def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


def make_time(client, project_id, **overrides):
    payload = {
        "project_id": project_id,
        "start": "2025-06-02T09:00:00",
        "end": "2025-06-02T17:00:00",
        "description": "implementation",
    }
    payload.update(overrides)
    response = client.post("/time/", json=payload)
    assert response.status_code == 200
    return response.json()


class TestReadTime:
    def test_empty(self, client):
        response = client.get("/time/")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_entries(self, client):
        project = make_project(client)
        make_time(client, project["id"], description="a")
        make_time(
            client,
            project["id"],
            start="2025-06-03T08:00:00",
            end="2025-06-03T12:00:00",
            description="b",
        )

        response = client.get("/time/")

        body = response.json()
        assert len(body) == 2
        assert [t["description"] for t in body] == ["a", "b"]

    def test_project_ids_filter(self, client):
        p1 = make_project(client, name="Acme", project_nr=1)
        p2 = make_project(client, name="Beta", project_nr=2)
        make_time(client, p1["id"], description="a")
        make_time(client, p2["id"], description="b")

        response = client.get("/time/", params={"project_ids": p2["id"]})

        body = response.json()
        assert len(body) == 1
        assert body[0]["description"] == "b"

    def test_multiple_project_ids(self, client):
        p1 = make_project(client, name="Acme", project_nr=1)
        p2 = make_project(client, name="Beta", project_nr=2)
        make_time(client, p1["id"], description="a")
        make_time(client, p2["id"], description="b")

        response = client.get("/time/", params={"project_ids": [p1["id"], p2["id"]]})

        body = response.json()
        assert len(body) == 2
        assert [t["description"] for t in body] == ["a", "b"]


class TestCreateTime:
    def test_create_with_description(self, client):
        project = make_project(client)

        response = client.post(
            "/time/",
            json={
                "project_id": project["id"],
                "start": "2025-06-02T09:00:00",
                "end": "2025-06-02T17:00:00",
                "description": "implementation",
            },
        )

        body = response.json()
        assert body["project_id"] == project["id"]
        assert body["start"] == "2025-06-02T09:00:00"
        assert body["end"] == "2025-06-02T17:00:00"
        assert body["description"] == "implementation"
        assert body["id"] is not None

    def test_create_without_description(self, client):
        project = make_project(client)

        response = client.post(
            "/time/",
            json={
                "project_id": project["id"],
                "start": "2025-06-02T09:00:00",
                "end": "2025-06-02T17:00:00",
            },
        )

        assert response.status_code == 200
        assert response.json()["description"] is None

    def test_missing_fields_rejected(self, client):
        response = client.post(
            "/time/", json={"project_id": 1, "start": "2025-06-02T09:00:00"}
        )
        assert response.status_code == 422

    def test_invalid_start_rejected(self, client):
        project = make_project(client)

        response = client.post(
            "/time/",
            json={
                "project_id": project["id"],
                "start": "not-a-date",
                "end": "2025-06-02T17:00:00",
            },
        )
        assert response.status_code == 422


class TestUpdateTime:
    def test_update(self, client):
        project = make_project(client)
        entry = make_time(client, project["id"])

        response = client.put(
            f"/time/{entry['id']}",
            json={
                "project_id": project["id"],
                "start": "2025-06-02T08:00:00",
                "end": "2025-06-02T18:00:00",
                "description": "updated",
            },
        )

        body = response.json()
        assert body["id"] == entry["id"]
        assert body["start"] == "2025-06-02T08:00:00"
        assert body["end"] == "2025-06-02T18:00:00"
        assert body["description"] == "updated"

    def test_update_not_found(self, client):
        project = make_project(client)

        response = client.put(
            "/time/999",
            json={
                "project_id": project["id"],
                "start": "2025-06-02T09:00:00",
                "end": "2025-06-02T17:00:00",
            },
        )

        assert response.status_code == 200
        assert response.json() == {"error": "Time entry not found"}


class TestDeleteTime:
    def test_delete(self, client):
        project = make_project(client)
        entry = make_time(client, project["id"])

        response = client.delete("/time/", params={"time_id": entry["id"]})

        assert response.status_code == 200
        assert response.json() == {"message": "Time entry deleted successfully"}
        assert client.get("/time/").json() == []

    def test_delete_not_found(self, client):
        response = client.delete("/time/", params={"time_id": 999})

        assert response.status_code == 200
        assert response.json() == {"error": "Time entry not found"}
