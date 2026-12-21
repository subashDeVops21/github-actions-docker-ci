from app.main import create_app


def client():
    return create_app().test_client()


def test_health():
    res = client().get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_info_has_version():
    res = client().get("/info")
    assert res.status_code == 200
    assert "version" in res.get_json()


def test_unknown_disk_path():
    res = client().get("/disk/does/not/exist")
    assert res.status_code == 404
