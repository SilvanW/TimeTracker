def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


def make_budget(client, project_id, **overrides):
    payload = {"year": 2025, "time_budget_hours": 100, "budget_source": "estimate"}
    payload.update(overrides)
    response = client.post(f"/projects/{project_id}/budget", json=payload)
    assert response.status_code == 200
    return response.json()


class TestReadBudgets:
    def test_all_budgets_empty(self, client):
        response = client.get("/projects/budgets")
        assert response.status_code == 200
        assert response.json() == []

    def test_all_budgets_ordered_by_project_then_year_desc(self, client):
        p1 = make_project(client, name="P1", project_nr=1)
        p2 = make_project(client, name="P2", project_nr=2)
        make_budget(client, p1["id"], year=2024)
        make_budget(client, p1["id"], year=2025)
        make_budget(client, p2["id"], year=2025)

        response = client.get("/projects/budgets")

        body = response.json()
        assert [(b["project_id"], b["year"]) for b in body] == [
            (p1["id"], 2025),
            (p1["id"], 2024),
            (p2["id"], 2025),
        ]

    def test_project_budgets(self, client):
        p1 = make_project(client)
        p2 = make_project(client)
        make_budget(client, p1["id"], year=2024)
        make_budget(client, p1["id"], year=2025)
        make_budget(client, p2["id"], year=2025)

        response = client.get(f"/projects/{p1['id']}/budget")

        body = response.json()
        assert [(b["project_id"], b["year"]) for b in body] == [
            (p1["id"], 2025),
            (p1["id"], 2024),
        ]

    def test_project_budgets_with_year_filter(self, client):
        p1 = make_project(client)
        make_budget(client, p1["id"], year=2024)
        make_budget(client, p1["id"], year=2025)

        response = client.get(f"/projects/{p1['id']}/budget", params={"year": 2025})

        body = response.json()
        assert len(body) == 1
        assert body[0]["year"] == 2025

    def test_project_budgets_unknown_year(self, client):
        p1 = make_project(client)
        make_budget(client, p1["id"], year=2025)

        response = client.get(f"/projects/{p1['id']}/budget", params={"year": 1999})

        assert response.status_code == 200
        assert response.json() == []


class TestCreateBudget:
    def test_create(self, client):
        project = make_project(client)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"year": 2025, "time_budget_hours": 120, "budget_source": "client"},
        )

        body = response.json()
        assert body["project_id"] == project["id"]
        assert body["year"] == 2025
        assert body["time_budget_hours"] == 120
        assert body["budget_source"] == "client"
        assert body["id"] is not None

    def test_year_is_optional(self, client):
        project = make_project(client)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"time_budget_hours": 120},
        )

        assert response.status_code == 200
        assert response.json()["year"] is None

    def test_budget_source_is_optional(self, client):
        project = make_project(client)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"year": 2025, "time_budget_hours": 120},
        )

        assert response.status_code == 200
        assert response.json()["budget_source"] is None

    def test_time_budget_hours_must_be_at_least_1(self, client):
        project = make_project(client)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"year": 2025, "time_budget_hours": 0},
        )
        assert response.status_code == 422

    def test_project_not_found(self, client):
        response = client.post(
            "/projects/999/budget",
            json={"year": 2025, "time_budget_hours": 100},
        )

        assert response.status_code == 200
        assert response.json() == {"error": "Project not found"}

    def test_duplicate_year_rejected(self, client):
        project = make_project(client)
        make_budget(client, project["id"], year=2025)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"year": 2025, "time_budget_hours": 50},
        )

        assert response.status_code == 200
        assert response.json() == {
            "error": "Budget already exists for this project and year"
        }

    def test_duplicate_null_year_rejected(self, client):
        project = make_project(client)
        make_budget(client, project["id"], year=None)

        response = client.post(
            f"/projects/{project['id']}/budget",
            json={"time_budget_hours": 50},
        )

        assert response.status_code == 200
        assert response.json() == {
            "error": "Budget already exists for this project and year"
        }


class TestUpdateBudget:
    def test_update(self, client):
        project = make_project(client)
        budget = make_budget(client, project["id"], year=2025)

        response = client.put(
            f"/projects/{project['id']}/budget/{budget['id']}",
            json={"year": 2026, "time_budget_hours": 80, "budget_source": "revised"},
        )

        body = response.json()
        assert body["id"] == budget["id"]
        assert body["year"] == 2026
        assert body["time_budget_hours"] == 80
        assert body["budget_source"] == "revised"

    def test_budget_not_found(self, client):
        project = make_project(client)

        response = client.put(
            f"/projects/{project['id']}/budget/999",
            json={"year": 2025, "time_budget_hours": 100},
        )

        assert response.status_code == 200
        assert response.json() == {"error": "Project budget not found"}

    def test_budget_belonging_to_other_project(self, client):
        p1 = make_project(client)
        p2 = make_project(client)
        budget = make_budget(client, p1["id"])

        response = client.put(
            f"/projects/{p2['id']}/budget/{budget['id']}",
            json={"year": 2025, "time_budget_hours": 100},
        )

        assert response.status_code == 200
        assert response.json() == {"error": "Project budget not found"}

    def test_update_to_existing_year_rejected(self, client):
        project = make_project(client)
        make_budget(client, project["id"], year=2024)
        budget_2025 = make_budget(client, project["id"], year=2025)

        response = client.put(
            f"/projects/{project['id']}/budget/{budget_2025['id']}",
            json={"year": 2024, "time_budget_hours": 100},
        )

        assert response.status_code == 200
        assert response.json() == {
            "error": "Budget already exists for this project and year"
        }


class TestDeleteBudget:
    def test_delete(self, client):
        project = make_project(client)
        budget = make_budget(client, project["id"])

        response = client.delete(f"/projects/{project['id']}/budget/{budget['id']}")

        assert response.status_code == 200
        assert response.json() == {"message": "Project budget deleted successfully"}
        assert client.get(f"/projects/{project['id']}/budget").json() == []

    def test_delete_not_found(self, client):
        project = make_project(client)

        response = client.delete(f"/projects/{project['id']}/budget/999")

        assert response.status_code == 200
        assert response.json() == {"error": "Project budget not found"}

    def test_delete_budget_belonging_to_other_project(self, client):
        p1 = make_project(client)
        p2 = make_project(client)
        budget = make_budget(client, p1["id"])

        response = client.delete(f"/projects/{p2['id']}/budget/{budget['id']}")

        assert response.status_code == 200
        assert response.json() == {"error": "Project budget not found"}
