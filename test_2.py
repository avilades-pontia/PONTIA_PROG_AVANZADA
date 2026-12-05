from datetime import date, timedelta
import requests

BASE_URL = "http://localhost:8000"


def test_flujo_completo_tarea():
    """Prueba creación, lectura, actualización y borrado usando el ID dinámico."""
    fecha_futura = (date.today() + timedelta(days=5)).isoformat()
    payload = {
        "title": "TAREA_TEST",
        "content": "Contenido validado automáticamente",
        "deadline": fecha_futura,
    }

    # 1. Crear tarea (POST -> 201)
    res_create = requests.post(f"{BASE_URL}/tasks/", json=payload)
    assert res_create.status_code == 201, f"Esperado 201, obtenido {res_create.status_code}: {res_create.text}"
    created_data = res_create.json()
    assert created_data["title"] == payload["title"]
    assert created_data["content"] == payload["content"]
    assert created_data["completed"] is False
    assert "id" in created_data

    task_id = created_data["id"]
    print(f"[OK] Tarea creada con ID dinámico: {task_id}")

    # 2. Obtener tarea creada (GET -> 200)
    res_get = requests.get(f"{BASE_URL}/tasks/{task_id}")
    assert res_get.status_code == 200, f"Esperado 200, obtenido {res_get.status_code}"
    assert res_get.json()["id"] == task_id
    print(f"[OK] Tarea {task_id} recuperada correctamente")

    # 3. Marcar como completada (PUT -> 200)
    res_put = requests.put(f"{BASE_URL}/tasks/{task_id}/completar")
    assert res_put.status_code == 200, f"Esperado 200, obtenido {res_put.status_code}"
    assert res_put.json()["completed"] is True
    print(f"[OK] Tarea {task_id} marcada como completada")

    # 4. Listar tareas caducadas (GET -> 200 y lista)
    res_expired = requests.get(f"{BASE_URL}/tasks/caducadas")
    assert res_expired.status_code == 200, f"Esperado 200, obtenido {res_expired.status_code}"
    assert isinstance(res_expired.json(), list)
    print(f"[OK] Endpoint de caducadas devuelve lista válida ({len(res_expired.json())} elementos)")

    # 5. Borrar tarea (DELETE -> 200) y comprobar que ya no existe (GET -> 404)
    res_del = requests.delete(f"{BASE_URL}/tasks/{task_id}")
    assert res_del.status_code == 200, f"Esperado 200, obtenido {res_del.status_code}"
    assert "eliminada" in res_del.json().get("message", "").lower()

    res_get_deleted = requests.get(f"{BASE_URL}/tasks/{task_id}")
    assert res_get_deleted.status_code == 404, "La tarea borrada debería devolver 404"
    print(f"[OK] Tarea {task_id} eliminada y verificada con 404")


def test_datos_incorrectos():
    """Verifica que las entradas inválidas o malformadas devuelven HTTP 400."""
    fecha_futura = (date.today() + timedelta(days=1)).isoformat()
    fecha_pasada = (date.today() - timedelta(days=1)).isoformat()

    casos_invalidos = [
        ("Título vacío", {"title": "   ", "content": "Válido", "deadline": fecha_futura}),
        ("Contenido vacío", {"title": "Válido", "content": "", "deadline": fecha_futura}),
        ("Título > 20 chars", {"title": "A" * 21, "content": "Válido", "deadline": fecha_futura}),
        ("Deadline pasado", {"title": "Válido", "content": "Válido", "deadline": fecha_pasada}),
        ("Title nulo (tipo erróneo)", {"title": None, "content": "Válido", "deadline": fecha_futura}),
        ("Title numérico (tipo erróneo)", {"title": 12345, "content": "Válido", "deadline": fecha_futura}),
        ("Fecha malformada", {"title": "Válido", "content": "Válido", "deadline": "no-es-fecha"}),
    ]

    for nombre_caso, payload in casos_invalidos:
        res = requests.post(f"{BASE_URL}/tasks/", json=payload)
        assert res.status_code == 400, (
            f"Fallo en '{nombre_caso}': se esperaba 400, se obtuvo {res.status_code} ({res.text})"
        )
        assert "detail" in res.json()
        print(f"[OK] Caso inválido '{nombre_caso}' rechazado correctamente con 400")


def test_recurso_inexistente():
    """Verifica 404 al operar sobre IDs que no existen."""
    id_inexistente = 999999
    assert requests.get(f"{BASE_URL}/tasks/{id_inexistente}").status_code == 404
    assert requests.put(f"{BASE_URL}/tasks/{id_inexistente}/completar").status_code == 404
    assert requests.delete(f"{BASE_URL}/tasks/{id_inexistente}").status_code == 404
    print("[OK] Operaciones sobre ID inexistente devuelven 404")


if __name__ == "__main__":
    print("=== INICIANDO SUITE DE PRUEBAS AUTOMATIZADAS ===")
    test_flujo_completo_tarea()
    test_datos_incorrectos()
    test_recurso_inexistente()
    print("=== TODAS LAS ASERCIONES SUPERADAS CON ÉXITO ===")