from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from app import create_app
from app.seed import seed_demo


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test_estacion.db"
    log_path = tmp_path / "test_logs.jsonl"
    app = create_app({"TESTING": True, "DATABASE": str(db_path), "LOG_PATH": str(log_path)})
    with app.app_context():
        seed_demo(reset=True)
    return app.test_client()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_crud_categoria(client):
    response = client.post("/api/categorias", json={"nombre": "Promociones", "descripcion": "Combos del día"})
    assert response.status_code == 201
    created = response.get_json()
    assert created["nombre"] == "Promociones"

    response = client.patch(f"/api/categorias/{created['id_categoria']}", json={"descripcion": "Combos y ofertas"})
    assert response.status_code == 200
    assert response.get_json()["descripcion"] == "Combos y ofertas"

    response = client.delete(f"/api/categorias/{created['id_categoria']}")
    assert response.status_code == 200
    assert response.get_json()["deleted"] is True


def test_create_order_decrements_stock_and_reports(client):
    before = client.get("/api/inventario/1").get_json()["stock_actual"]
    payload = {
        "id_usuario": 1,
        "id_mesa": 1,
        "metodo_pago": "yape",
        "porcentaje_fondo": 10,
        "items": [{"id_producto": 1, "cantidad": 2}],
    }
    response = client.post("/api/funcionalidad/pedidos", json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data["pedido"]["total"] == 24.0
    assert data["fondo_social"]["monto_aporte"] == 2.4

    after = client.get("/api/inventario/1").get_json()["stock_actual"]
    assert after == before - 2

    report = client.get("/api/reportes/ventas").get_json()
    assert report["ventas_totales"] >= 24.0
    assert report["aporte_ollas_comunes"] >= 2.4


def test_inventory_adjustment(client):
    response = client.post("/api/funcionalidad/inventario/ajuste", json={
        "id_producto": 2,
        "tipo_movimiento": "entrada",
        "cantidad": 5,
        "motivo": "Reposición de prueba",
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data["tipo_movimiento"] == "entrada"
    assert data["stock_nuevo"] == data["stock_anterior"] + 5


def test_future_work_and_logs(client):
    response = client.get("/api/trabajos-futuros")
    assert response.status_code == 200
    assert len(response.get_json()["trabajos_futuros"]) >= 4

    response = client.post("/api/trabajos-futuros/sunat/facturacion/simular", json={"id_pedido": 1})
    assert response.status_code == 200
    assert response.get_json()["origen"] == "SUNAT"

    logs = client.get("/api/logs").get_json()["data"]
    assert any(log["action"] == "FUTURE_WORK_SIMULATION" for log in logs)


def test_sunat_api_emits_and_tracks_document(client):
    response = client.get("/api/sunat/config")
    assert response.status_code == 200
    assert "personal_id_configurado" in response.get_json()

    payload = {
        "tipo_comprobante": "boleta",
        "cliente": {
            "tipo_documento": "1",
            "numero_documento": "00000000",
            "nombre": "Cliente varios",
            "direccion": "Arequipa - Perú",
        },
        "items": [
            {"descripcion": "Menú demo", "cantidad": 1, "precio_unitario": 12, "subtotal": 12}
        ],
        "subtotal": 12,
        "igv": 0,
        "total": 12,
    }
    response = client.post("/api/sunat/comprobantes", json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data["comprobante"]["tipo_comprobante"] == "boleta"
    assert data["comprobante"]["estado_sunat"] == "ACEPTADO_SIMULADO"

    id_comprobante = data["comprobante"]["id_comprobante"]
    response = client.post(f"/api/sunat/comprobantes/{id_comprobante}/consultar", json={})
    assert response.status_code == 200
    assert response.get_json()["comprobante"]["id_comprobante"] == id_comprobante
