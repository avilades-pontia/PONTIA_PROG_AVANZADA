import requests
import json
from datetime import datetime, date, timedelta

BASE_URL = "http://localhost:8000"


def test_crear_tarea(title, content, deadline):
    data = {
        "title": title,
        "content": content,
        "deadline": deadline,
    }

    response = requests.post(url=f"{BASE_URL}/tasks/", json=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")


def test_obtener_tarea():
    task_id = 1  # Cambia esto al ID de la tarea que deseas obtener
    response = requests.get(url=f"{BASE_URL}/tasks/{task_id}")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")


def test_marcar_completada(taskid):
    task_id = taskid  # Cambia esto al ID de la tarea que deseas obtener
    response = requests.put(url=f"{BASE_URL}/tasks/{task_id}/completar")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

def test_obtener_tareas_caducadas():
    response = requests.get(url=f"{BASE_URL}/tasks/caducadas")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

def test_borrar_tarea(taskid):
    task_id = taskid  # Cambia esto al ID de la tarea que deseas obtener
    response = requests.delete(url=f"{BASE_URL}/tasks/{task_id}")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")


def test_datos_incorrectos():
    
    print("\nCreando tarea con título vacío...")
    test_crear_tarea(title="", content="Contenido de prueba", deadline="2026-12-02")
    print("\nCreando tarea con contenido vacío...")
    test_crear_tarea(title="TAREA_005", content="", deadline="2026-12-02")
    print("\nCreando tarea con deadline pasado...")
    test_crear_tarea(title="TAREA_006", content="Contenido de prueba", deadline="2020-11-30")
    pass


if __name__ == "__main__":
    print("Ejecutando tests...")

    print("\nCreando tarea...")
    test_crear_tarea(title="TAREA_004", content="Tarea avanzada creada desde test_python.py", deadline="2026-12-02")

    print("\nObteniendo tarea...")
    test_obtener_tarea()

    print("\nMarcando tarea como completada...")
    test_marcar_completada(taskid=1)
    
    print ("\nObteniendo tareas caducadas...")
    test_obtener_tareas_caducadas()

    print("\nBorrando una tarea")
    test_borrar_tarea(taskid=1)

    print("\nLlamando a test_datos_incorrectos()")
    test_datos_incorrectos()

    print("\nTests completados")
