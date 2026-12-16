from app import create_app
from app.main import PAGES


def test_every_sidebar_page_opens():
    client = create_app({"TESTING": True, "SECRET_KEY": "test"}).test_client()
    for slug in PAGES:
        assert client.get(f"/{slug}").status_code == 200
    assert client.get("/nope").status_code == 404
