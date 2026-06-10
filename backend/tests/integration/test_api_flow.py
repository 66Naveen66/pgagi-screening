"""Integration tests: the full interview lifecycle through the real API stack
(routers → services → repositories → SQLite), with fake LLM + fake retrieval."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_roles_only_active(client):
    r = client.get("/api/v1/roles")
    assert r.status_code == 200
    slugs = [x["slug"] for x in r.json()]
    assert "ai-ml-engineer" in slugs
    assert "data-scientist" not in slugs  # inactive roles hidden


def test_resume_parse(client):
    r = client.post(
        "/api/v1/resumes/parse",
        files={"file": ("cv.txt", b"Python and PyTorch. Deep learning and NLP.", "text/plain")},
    )
    assert r.status_code == 200
    assert "Python" in r.json()["profile"]["technologies"]


def test_unknown_role_returns_404_envelope(client):
    r = client.get("/api/v1/roles/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_full_interview_to_report(client):
    resume = b"Python, PyTorch, deep learning, NLP, computer vision, fine-tuning. Finance."
    iv = client.post(
        "/api/v1/interviews",
        data={"role_slug": "ai-ml-engineer"},
        files={"file": ("cv.txt", resume, "text/plain")},
    )
    assert iv.status_code == 201
    iid = iv.json()["id"]

    for _ in range(3):
        q = client.post(f"/api/v1/interviews/{iid}/questions/next")
        assert q.status_code == 201, q.text
        qid = q.json()["id"]
        a = client.post(
            f"/api/v1/interviews/{iid}/questions/{qid}/answer",
            json={"text": "A grounded answer.", "time_taken_seconds": 12},
        )
        assert a.status_code == 201

    rep = client.post(f"/api/v1/interviews/{iid}/report")
    assert rep.status_code == 201
    body = rep.json()
    assert body["overall_score"] is not None
    assert body["hiring_recommendation"] is not None
    assert isinstance(body["strengths"], list)


def test_duplicate_answer_conflict(client):
    resume = b"Python, machine learning, NLP."
    iid = client.post(
        "/api/v1/interviews",
        data={"role_slug": "ai-ml-engineer"},
        files={"file": ("c.txt", resume, "text/plain")},
    ).json()["id"]
    qid = client.post(f"/api/v1/interviews/{iid}/questions/next").json()["id"]
    client.post(f"/api/v1/interviews/{iid}/questions/{qid}/answer", json={"text": "a"})
    dup = client.post(f"/api/v1/interviews/{iid}/questions/{qid}/answer", json={"text": "b"})
    assert dup.status_code == 409
