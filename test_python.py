import requests
import json
from datetime import datetime, date, timedelta

BASE_URL = "http://localhost:8000"


def test_crear_tarea():
    data = {
        "title": "TAREA_003",
        "content": "Tarea avanzada creada desde test_python.py",
        "deadline": "2026-11-30",
    }

    response = requests.post(url=f"{BASE_URL}/tasks/", json=data)
    print(response.status_code)
    print(response.json())


def test_obtener_tarea():
    task_id = 1  # Cambia esto al ID de la tarea que deseas obtener
    response = requests.get(url=f"{BASE_URL}/tasks/{task_id}")
    print(response.status_code)
    print(response.json())


def test_marcar_completada():
    task_id = 1  # Cambia esto al ID de la tarea que deseas obtener
    response = requests.put(url=f"{BASE_URL}/tasks/{task_id}/completar")
    print(response.status_code)
    print(response.json())

def test_obtener_tareas_caducadas():
    """TODO: Implementar test para obtener tareas caducadas"""
    pass


def test_datos_incorrectos():
    """TODO: Implementar test con datos incorrectos que debe devolver 400"""
    pass


if __name__ == "__main__":
    print("Ejecutando tests...")
    # test_crear_tarea()
    test_obtener_tarea()
    test_marcar_completada()
    # TODO: Llamar a las funciones de test y validar resultados
    print("Tests completados")
