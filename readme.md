Aquí tienes un `README.md` claro, directo y listo para copiar y pegar en tu repositorio:

```markdown
# Task Management API

API REST desarrollada con **FastAPI** y **SQLite** (SQLAlchemy) para la gestión de tareas con validación de reglas de negocio y persistencia local.

## Requisitos e Instalación

1. Instala las dependencias necesarias:
   ```bash
   pip install fastapi uvicorn sqlalchemy pydantic

```

2. Ejecuta el servidor en modo desarrollo:
```bash
uvicorn main:app --reload

```


*(Asegúrate de reemplazar `main` por el nombre de tu archivo Python).*
3. Accede a la documentación interactiva autogenerada en:
* **Swagger UI:** `http://127.0.0.1:8000/docs`
* **ReDoc:** `http://127.0.0.1:8000/redoc`



---

## Endpoints

| Método | Ruta | Descripción | Código Éxito |
| --- | --- | --- | --- |
| `GET` | `/` | Verifica que la API esté activa. | `200` |
| `POST` | `/tasks/` | Crea una nueva tarea. | `201` |
| `GET` | `/tasks/` | Lista todas las tareas registradas. | `200` |
| `GET` | `/tasks/caducadas` | Obtiene las tareas cuya fecha límite (`deadline`) ya pasó. | `200` |
| `GET` | `/tasks/{task_id}` | Obtiene el detalle de una tarea específica por su ID. | `200` |
| `PUT` | `/tasks/{task_id}/completar` | Marca una tarea existente como completada (`completed: true`). | `200` |
| `DELETE` | `/tasks/{task_id}` | Elimina una tarea existente por su ID. | `204` (o `200`) |
---

## Detalle y Ejemplos de Uso

### 1. Estado de la API

* **`GET /`**
* **Respuesta (`200 OK`):**
```json
{
  "message": "Task Management API"
}

```



### 2. Crear una tarea

* **`POST /tasks/`**
* **Reglas de validación:**
* `title`: Obligatorio, sin espacios vacíos, máximo **20 caracteres**.
* `content`: Obligatorio, sin espacios vacíos, máximo **200 caracteres**.
* `deadline`: Formato `YYYY-MM-DD`. No puede ser una fecha anterior al día actual.


* **Cuerpo de la petición (JSON):**
```json
{
  "title": "Entregar proyecto",
  "content": "Subir el repositorio final y actualizar el README",
  "deadline": "2026-12-15"
}

```


* **Respuesta (`201 Created`):**
```json
{
  "id": 1,
  "title": "Entregar proyecto",
  "content": "Subir el repositorio final y actualizar el README",
  "deadline": "2026-12-15",
  "completed": false,
  "created_at": "2026-12-01T18:00:00.123456"
}

```


* **Errores:** Devuelve `400 Bad Request` si no cumple las reglas de longitud, campos vacíos o fecha pasada.

### 3. Listar todas las tareas

* **`GET /tasks/`**
* **Respuesta (`200 OK`):** Devuelve una lista de objetos de tarea.
* **Errores:** Devuelve `404 Not Found` si no hay tareas registradas en la base de datos.

### 4. Listar tareas caducadas

* **`GET /tasks/caducadas`**
* **Descripción:** Filtra las tareas cuyo `deadline` es estrictamente anterior a la fecha actual.
* **Respuesta (`200 OK`):** Devuelve una lista con las tareas vencidas.
* **Errores:** Devuelve `404 Not Found` si no existen tareas caducadas.

### 5. Obtener una tarea por ID

* **`GET /tasks/{task_id}`**
* **Parámetros de ruta:** `task_id` (entero).
* **Respuesta (`200 OK`):** Devuelve el objeto de la tarea solicitada.
* **Errores:** Devuelve `404 Not Found` si el ID no existe.

### 6. Marcar tarea como completada

* **`PUT /tasks/{task_id}/completar`**
* **Parámetros de ruta:** `task_id` (entero).
* **Respuesta (`200 OK`):** Devuelve la tarea actualizada con `"completed": true`.
* **Errores:** Devuelve `404 Not Found` si el ID no existe.

### 7. Eliminar una tarea
* **`DELETE /tasks/{task_id}`**
* **Parámetros de ruta:** `task_id` (entero).
* **Respuesta (`204 No Content`):** La tarea se elimina y no devuelve contenido en el cuerpo.
* **Errores:** Devuelve `404 Not Found` si el ID no existe.