def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


class TestReadProjects:
    def test_empty(self, client):
        response = client.get("/projects/")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_projects_ordered_by_id(self, client):
        first = make_project(client, name="First", project_nr=1)
        second = make_project(client, name="Second", project_nr=2)
        third = make_project(client, name="Third", project_nr=3)

        response = client.get("/projects/")

        assert response.status_code == 200
        assert [p["id"] for p in response.json()] == [
            first["id"],
            second["id"],
            third["id"],
        ]
        assert [p["name"] for p in response.json()] == ["First", "Second", "Third"]


class TestCreateProject:
    def test_create(self, client):
        response = client.post("/projects/", json={"name": "Acme", "project_nr": 42})

        assert response.status_code == 200
        body = response.json()
        assert body["name"] == "Acme"
        assert body["project_nr"] == 42
        assert body["id"] is not None

    def test_name_required(self, client):
        response = client.post("/projects/", json={"project_nr": 42})
        assert response.status_code == 422

    def test_project_nr_required(self, client):
        response = client.post("/projects/", json={"name": "Acme"})
        assert response.status_code == 422

    def test_project_nr_must_be_int(self, client):
        response = client.post("/projects/", json={"name": "Acme", "project_nr": "abc"})
        assert response.status_code == 422


class TestUpdateProject:
    def test_update(self, client):
        project = make_project(client)

        response = client.put(
            f"/projects/{project['id']}",
            json={"name": "New Name", "project_nr": 7},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["id"] == project["id"]
        assert body["name"] == "New Name"
        assert body["project_nr"] == 7

    def test_update_not_found(self, client):
        response = client.put("/projects/999", json={"name": "Nope", "project_nr": 1})

        assert response.status_code == 200
        assert response.json() == {"error": "Project not found"}

    def test_update_invalid_project_id(self, client):
        response = client.put("/projects/abc", json={"name": "Nope", "project_nr": 1})
        assert response.status_code == 422


class TestDeleteProject:
    def test_delete(self, client):
        project = make_project(client)

        response = client.delete(f"/projects/{project['id']}")

        assert response.status_code == 200
        assert response.json() == {"message": "Project deleted successfully"}
        assert client.get("/projects/").json() == []

    def test_delete_not_found(self, client):
        response = client.delete("/projects/999")

        assert response.status_code == 200
        assert response.json() == {"error": "Project not found"}
