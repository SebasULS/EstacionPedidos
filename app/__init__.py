import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, send_from_directory
from flask_cors import CORS

from app.db import init_db
from app.errors import ApiError
from app.seed import seed_demo

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
load_dotenv(BASE_DIR / ".env")


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.getenv("DATABASE_URL", str(BASE_DIR / "data" / "estacion_pedidos.db")),
        LOG_PATH=os.getenv("LOG_PATH", str(BASE_DIR / "data" / "logs_nosql.jsonl")),
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-secret-change-me"),
        KEYCLOAK_SERVER_URL=os.getenv("KEYCLOAK_SERVER_URL", "http://localhost:8080"),
        KEYCLOAK_REALM=os.getenv("KEYCLOAK_REALM"),
        KEYCLOAK_CLIENT_ID=os.getenv("KEYCLOAK_CLIENT_ID"),
        KEYCLOAK_CLIENT_SECRET=os.getenv("KEYCLOAK_CLIENT_SECRET"),
        KEYCLOAK_REDIRECT_URI=os.getenv("KEYCLOAK_REDIRECT_URI", "http://localhost:8000/api/auth/oidc/callback"),
        KEYCLOAK_SCOPE=os.getenv("KEYCLOAK_SCOPE", "openid email profile"),
        ACCESS_TOKEN_EXPIRES_SECONDS=int(os.getenv("ACCESS_TOKEN_EXPIRES_SECONDS", "86400")),
        OAUTH_DEFAULT_ROLE_ID=int(os.getenv("OAUTH_DEFAULT_ROLE_ID", "2")),
        ALLOW_DEMO_AUTH=os.getenv("ALLOW_DEMO_AUTH", "true").lower() == "true",
        SUNAT_API_REAL=os.getenv("SUNAT_API_REAL", "false"),
        SUNAT_API_ENV=os.getenv("SUNAT_API_ENV", "DESARROLLO"),
        SUNAT_API_BASE_URL=os.getenv("SUNAT_API_BASE_URL", "https://api.sunat.example/desarrollo"),
        SUNAT_PERSONAL_ID=os.getenv("SUNAT_PERSONAL_ID"),
        SUNAT_PERSONA_TOKEN=os.getenv("SUNAT_PERSONA_TOKEN"),
        SUNAT_EMITIR_PATH=os.getenv("SUNAT_EMITIR_PATH", "/api/rest/documentos"),
        SUNAT_CONSULTAR_PATH=os.getenv("SUNAT_CONSULTAR_PATH", "/api/rest/documentos/consultar"),
        SUNAT_ANULAR_PATH=os.getenv("SUNAT_ANULAR_PATH", "/api/rest/documentos/anular"),
        SUNAT_SERIE_BOLETA=os.getenv("SUNAT_SERIE_BOLETA", "B001"),
        SUNAT_SERIE_FACTURA=os.getenv("SUNAT_SERIE_FACTURA", "F001"),
        SUNAT_TIMEOUT_SECONDS=os.getenv("SUNAT_TIMEOUT_SECONDS", "20"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        JSON_AS_ASCII=False,
    )
    if test_config:
        app.config.update(test_config)

    CORS(app, supports_credentials=True)

    with app.app_context():
        init_db()
        if not app.config.get("TESTING"):
            seed_demo(reset=False)

    from app.routes.crud import crud_bp
    from app.routes.functional import functional_bp
    from app.routes.reports import reports_bp
    from app.routes.future import future_bp
    from app.routes.logs import logs_bp
    from app.routes.sunat import sunat_bp
    from app.routes.pedidosya import pedidosya_bp
    from app.routes.auth import auth_bp

    app.register_blueprint(crud_bp)
    app.register_blueprint(functional_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(future_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(sunat_bp)
    app.register_blueprint(pedidosya_bp)
    app.register_blueprint(auth_bp)

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify({"error": True, "detail": error.detail}), error.status_code

    @app.errorhandler(404)
    def handle_404(error):
        return jsonify({"error": True, "detail": "Ruta no encontrada"}), 404

    @app.errorhandler(500)
    def handle_500(error):
        return jsonify({"error": True, "detail": "Error interno del servidor"}), 500

    @app.get("/health")
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "stack": "Flask + SQLite + JSONL NoSQL Log + Keycloak OIDC + SUNAT API REST"})

    @app.get("/")
    def root():
        # La entrada web principal redirige primero a la pantalla de login Keycloak de Vue.
        return redirect("/app")

    @app.get("/api")
    def api_root():
        return jsonify({
            "nombre": "Estación de Pedidos API",
            "framework": "Flask",
            "frontend": "/app",
            "api_base": "/api",
            "auth": "/api/auth/config",
            "nota": "El frontend solicita autenticación con Keycloak antes de mostrar el panel operativo.",
            "documentacion": "Ver README.md y colección Postman",
        })

    @app.get("/app")
    def frontend_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/frontend/<path:filename>")
    def frontend_assets(filename: str):
        return send_from_directory(FRONTEND_DIR, filename)

    return app
