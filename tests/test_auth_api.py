from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from app.seed import seed_demo


def make_client(tmp_path):
    db_path = tmp_path / "test_auth.db"
    log_path = tmp_path / "test_auth_logs.jsonl"
    app = create_app({
        "TESTING": True,
        "DATABASE": str(db_path),
        "LOG_PATH": str(log_path),
        "SECRET_KEY": "test-secret",
        "ALLOW_DEMO_AUTH": True,
    })
    with app.app_context():
        seed_demo(reset=True)
    return app.test_client()


def test_demo_login_and_protected_endpoint(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/api/auth/demo-login", json={})
    assert response.status_code == 200
    data = response.get_json()
    assert data["token_type"] == "Bearer"
    assert data["access_token"]

    protected = client.get("/api/auth/protegido", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert protected.status_code == 200
    assert protected.get_json()["ok"] is True

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "admin@estacion.local"


def test_missing_bearer_token_is_rejected(tmp_path):
    client = make_client(tmp_path)
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert "Token Bearer" in response.get_json()["detail"]


def test_auth_config_without_keycloak_secrets(tmp_path):
    client = make_client(tmp_path)
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    data = response.get_json()
    assert data["provider"] == "keycloak"
    assert data["oidc_keycloak_configurado"] is False


def test_search_products_endpoint_joins_categories(tmp_path):
    client = make_client(tmp_path)
    response = client.get("/api/productos/buscar?q=Comidas&limit=10")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] >= 1
    assert "categoria" in data["data"][0]


def test_logout_invalidates_bearer_token(tmp_path):
    client = make_client(tmp_path)
    login = client.post("/api/auth/demo-login", json={}).get_json()
    token = login["access_token"]

    logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"}, json={})
    assert logout.status_code == 200
    assert logout.get_json()["local_session_closed"] is True

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 401
    assert "Sesión" in me.get_json()["detail"]


def test_keycloak_login_api_returns_pkce_authorization_url(tmp_path):
    db_path = tmp_path / "test_oidc_config.db"
    log_path = tmp_path / "test_oidc_config_logs.jsonl"
    app = create_app({
        "TESTING": True,
        "DATABASE": str(db_path),
        "LOG_PATH": str(log_path),
        "SECRET_KEY": "test-secret",
        "KEYCLOAK_SERVER_URL": "http://localhost:8080",
        "KEYCLOAK_REALM": "estacion-pedidos",
        "KEYCLOAK_CLIENT_ID": "estacion-pedidos-api",
        "KEYCLOAK_CLIENT_SECRET": "secret-test",
        "KEYCLOAK_REDIRECT_URI": "http://localhost:8000/api/auth/oidc/callback",
        "KEYCLOAK_SCOPE": "openid email profile",
    })
    with app.app_context():
        seed_demo(reset=True)
    client = app.test_client()

    response = client.get("/api/auth/oidc/login?mode=api")
    assert response.status_code == 200
    data = response.get_json()
    assert data["provider"] == "keycloak"
    assert "authorization_url" in data
    assert "code_challenge=" in data["authorization_url"]
    assert data["code_challenge_method"] == "S256"
    assert data["code_verifier"]
