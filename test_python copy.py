import requests
from datetime import date, timedelta

BASE_URL = "http://localhost:8000"
FECHA_FUTURA = (date.today() + timedelta(days=5)).isoformat()
FECHA_PASADA = (date.today() - timedelta(days=1)).isoformat()


def test_crear_tarea(title, content, deadline, expected_status=201):
    data = {"title": title, "content": content, "deadline": deadline}
    response = requests.post(url=f"{BASE_URL}/tasks/", json=data)
    print(f"POST /tasks/ -> {response.status_code}: {response.json()}")
    assert response.status_code == expected_status
    return response.json().get("id")


def test_listar_tareas():
    response = requests.get(url=f"{BASE_URL}/tasks/")
    print(f"GET /tasks/ -> {response.status_code}: {len(response.json())} tareas")
    assert response.status_code == 200


def test_obtener_tarea(task_id):
    response = requests.get(url=f"{BASE_URL}/tasks/{task_id}")
    print(f"GET /tasks/{task_id} -> {response.status_code}: {response.json()}")
    assert response.status_code == 200


def test_marcar_completada(task_id):
    response = requests.put(url=f"{BASE_URL}/tasks/{task_id}/completar")
    print(f"PUT /tasks/{task_id}/completar -> {response.status_code}: {response.json()}")
    assert response.status_code == 200
    assert response.json()["completed"] is True


def test_obtener_tareas_caducadas():
    response = requests.get(url=f"{BASE_URL}/tasks/caducadas")
    print(f"GET /tasks/caducadas -> {response.status_code}: {response.json()}")
    assert response.status_code in (200, 404)


def test_borrar_tarea(task_id):
    response = requests.delete(url=f"{BASE_URL}/tasks/{task_id}")
    print(f"DELETE /tasks/{task_id} -> {response.status_code}: {response.json()}")
    assert response.status_code == 200


def test_datos_incorrectos():
    print("\n--- Probando validaciones (esperando 400) ---")
    test_crear_tarea(title="", content="Contenido válido", deadline=FECHA_FUTURA, expected_status=400)
    test_crear_tarea(title="   ", content="Contenido válido", deadline=FECHA_FUTURA, expected_status=400)
    test_crear_tarea(title="TAREA_005", content="", deadline=FECHA_FUTURA, expected_status=400)
    test_crear_tarea(title="T" * 21, content="Título muy largo", deadline=FECHA_FUTURA, expected_status=400)
    test_crear_tarea(title="TAREA_006", content="Deadline pasado", deadline=FECHA_PASADA, expected_status=400)


if __name__ == "__main__":
    print("Ejecutando tests...")

    nuevo_id = test_crear_tarea(
        title="TAREA_004",
        content="Tarea avanzada creada desde test_python.py",
        deadline=FECHA_FUTURA,
    )
    test_listar_tareas()
    test_obtener_tarea(nuevo_id)
    test_marcar_completada(nuevo_id)
    test_obtener_tareas_caducadas()
    test_borrar_tarea(nuevo_id)
    test_datos_incorrectos()

    print("\nTodos los tests pasaron correctamente.")