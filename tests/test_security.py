from pathlib import Path


def test_recherche_injection_sql(client):
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale(client):
    client.post("/tasks", json={"title": "Préparer la recette"})
    client.post("/tasks", json={"title": "Relire la PR"})
    resp = client.get("/tasks/search", query_string={"q": "recette"})
    assert [t["title"] for t in resp.get_json()] == ["Préparer la recette"]


def test_import_yaml_objet_python_refuse(client):
    charge = '!!python/object/apply:os.system ["echo VULNERABLE"]'
    resp = client.post("/tasks/import", data=charge)
    assert resp.status_code == 400


def test_import_yaml_valide(client):
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_serveur_dev_securise():
    source = Path(__file__).resolve().parent.parent.joinpath("wsgi.py").read_text()
    assert "debug=True" not in source
    assert "0.0.0.0" not in source
