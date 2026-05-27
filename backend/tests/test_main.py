import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_dashboard_stats_logic():
    # 1. Insertar datos de prueba (Simulación)
    # Nota: En un entorno real de TDD usarías una base de datos en memoria (sqlite:///:memory:)
    
    # 2. Ejecutar la petición al nuevo endpoint
    response = client.get("/estaciones/stats")
    
    # 3. Validaciones (Assertions)
    assert response.status_code == 200
    data = response.json()
    
    assert "total_estaciones" in data
    assert "total_lecturas_procesadas" in data
    assert "punto_critico_maximo" in data
    
    print("✅ Prueba de Auditoría Exitosa")