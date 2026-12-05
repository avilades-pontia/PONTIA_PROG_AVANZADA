from datetime import date, datetime, timezone
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

app = FastAPI(title="Task Management API", version="1.0.0")


# Manejador global para devolver 400 en errores de tipo/formato de Pydantic (ej. enviar null o int en title)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Datos de entrada inválidos o tipos incorrectos", "errors": exc.errors()},
    )


# --- MODELOS PYDANTIC ---
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, description="Título de la tarea")
    content: str = Field(..., min_length=1, description="Contenido de la tarea")
    deadline: date = Field(..., description="Fecha de vencimiento")

    @field_validator("title", mode="after")
    @classmethod
    def validate_title(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El título es obligatorio y no puede estar vacío",
            )
        if len(cleaned) > 20:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El título no puede tener más de 20 caracteres",
            )
        return cleaned

    @field_validator("content", mode="after")
    @classmethod
    def validate_content(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El contenido es obligatorio y no puede estar vacío",
            )
        if len(cleaned) > 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El contenido no puede tener más de 200 caracteres",
            )
        return cleaned

    @field_validator("deadline", mode="after")
    @classmethod
    def validate_deadline(cls, v: date) -> date:
        if v < date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El deadline no puede ser una fecha pasada",
            )
        return v


class TaskResponse(BaseModel):
    id: int
    title: str
    content: str
    deadline: date
    completed: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- BASE DE DATOS ---
DATABASE_URL = "sqlite:///./tasks.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class TaskDB(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    deadline = Column(Date, nullable=False)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- CAPA DE REPOSITORIO (Acceso a datos encapsulado) ---
class TaskRepository:
    def __init__(self, db: Session):
        self._db = db

    def get_by_id(self, task_id: int) -> TaskDB | None:
        return self._db.query(TaskDB).filter(TaskDB.id == task_id).first()

    def get_all(self) -> List[TaskDB]:
        return self._db.query(TaskDB).all()

    def create(self, task_data: TaskCreate) -> TaskDB:
        new_task = TaskDB(
            title=task_data.title,
            content=task_data.content,
            deadline=task_data.deadline,
            completed=False,
            created_at=datetime.now(timezone.utc),
        )
        self._db.add(new_task)
        self._db.commit()
        self._db.refresh(new_task)
        return new_task

    def update_completed(self, task: TaskDB, completed: bool = True) -> TaskDB:
        task.completed = completed
        self._db.commit()
        self._db.refresh(task)
        return task

    def get_expired(self, reference_date: date) -> List[TaskDB]:
        return self._db.query(TaskDB).filter(TaskDB.deadline < reference_date).all()

    def delete(self, task: TaskDB) -> None:
        self._db.delete(task)
        self._db.commit()


# --- CAPA DE SERVICIO (Lógica de negocio) ---
class TaskManager:
    def __init__(self, db_session: Session):
        self._repository = TaskRepository(db_session)

    def create_task(self, task_create: TaskCreate) -> TaskDB:
        return self._repository.create(task_create)

    def get_task(self, task_id: int) -> TaskDB:
        task = self._repository.get_by_id(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        return task

    def list_tasks(self) -> List[TaskDB]:
        return self._repository.get_all()

    def mark_task_as_completed(self, task_id: int) -> TaskDB:
        task = self.get_task(task_id)  # Reutiliza la comprobación de 404
        return self._repository.update_completed(task, completed=True)

    def get_expired_tasks(self) -> List[TaskDB]:
        # Devuelve lista vacía (200 OK) si no hay resultados, estándar REST para colecciones
        return self._repository.get_expired(date.today())

    def delete_task(self, task_id: int) -> dict:
        task = self.get_task(task_id)  # Reutiliza la comprobación de 404
        self._repository.delete(task)
        return {"message": "Tarea eliminada exitosamente"}


# --- ENDPOINTS ---
def get_task_manager(db: Session = Depends(get_db)) -> TaskManager:
    return TaskManager(db)


@app.post("/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, manager: TaskManager = Depends(get_task_manager)):
    return manager.create_task(task)


@app.get("/tasks/", response_model=List[TaskResponse])
def list_tasks(manager: TaskManager = Depends(get_task_manager)):
    return manager.list_tasks()


@app.get("/tasks/caducadas", response_model=List[TaskResponse])
def obtener_tareas_caducadas(manager: TaskManager = Depends(get_task_manager)):
    return manager.get_expired_tasks()


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def obtener_tarea(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    return manager.get_task(task_id)


@app.put("/tasks/{task_id}/completar", response_model=TaskResponse)
def mark_task_as_completed(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    return manager.mark_task_as_completed(task_id)


@app.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    return manager.delete_task(task_id)


@app.get("/")
def root():
    return {"message": "Task Management API"}