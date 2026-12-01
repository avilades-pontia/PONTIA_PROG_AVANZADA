from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from datetime import datetime, date, timezone
from typing import List

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, create_engine, values
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

app = FastAPI(title="Task Management API", version="1.0.0")


# Modelos Pydantic
# class TaskCreate(BaseModel):
#     title: str = Field(min_length=1, description="Título de la tarea")
#     content: str = Field(min_length=1, description="Contenido de la tarea")
#     deadline: date = Field(description="Fecha de vencimiento")

class TaskCreate(BaseModel):
    """
    Payload esperado al crear una tarea nueva (POST /tasks/).
    Los Fields con min_length garantizan que no se acepten cadenas vacías.
    """

    title: str = Field(min_length=1, description="Título de la tarea")
    content: str = Field(min_length=1, description="Contenido de la tarea")
    deadline: date = Field(description="Fecha de vencimiento")

    @model_validator(mode="before")
    def title_no_vacio(cls, values: dict) -> dict:
        """
        Validación de negocio: no se puede crear una tarea con título vacío.
        Devuelve ValueError que Pydantic convierte en 422.
        """
        if not values.get("title", "").strip():
            raise ValueError("El título es obligatorio")
        
        if not values.get("content", "").strip():
            raise ValueError("El contenido es obligatorio")

        if len(values.get("title")) > 20:
            raise ValueError("El título no puede tener más de 20 caracteres")
        return values

        if len(values.get("content")) > 200:
            raise ValueError("El contenido no puede tener más de 200 caracteres")
        return values

    @field_validator("deadline")
    def deadline_no_puede_ser_pasado(cls, v: date) -> date:
        """
        Validación de negocio: no se puede crear una tarea cuyo deadline
        ya haya pasado. Devuelve ValueError que Pydantic convierte en 422.
        """
        if v < date.today():
            raise ValueError("El deadline no puede ser una fecha pasada")
        return v


class TaskUpdate(BaseModel):
    completed: bool = Field(description="Estado de completado")


class TaskResponse(BaseModel):
    id: int
    title: str
    content: str
    deadline: date
    completed: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Persistencia en SQLite
# DATABASE_URL = "sqlite:///./tasks.db"
db_path = "./tasks.db"

DATABASE_URL = f"sqlite:///{db_path}"

# TODO: Configurar la conexión a la base de datos y definir el modelo de la tabla de tareas
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Clase para la tabla de tareas
class TaskDB(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    deadline = Column(Date, nullable=False)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

Base.metadata.create_all(bind=engine)

# TODO: Implementar clase TaskManager con lógica de negocio
class NoteManager:
    def __init__(self, db_session):
        self.db_session = db_session

    def create_task(self, task_create: TaskCreate) -> TaskResponse:
        new_task = TaskDB(
            title=task_create.title,
            content=task_create.content,
            deadline=task_create.deadline,
            completed=False,
            created_at=datetime.now(timezone.utc),
        )
        self.db_session.add(new_task)
        self.db_session.commit()
        self.db_session.refresh(new_task)
        return new_task

    def get_task(self, task_id: int) -> TaskResponse:
        task = self.db_session.query(TaskDB).filter(TaskDB.id == task_id).first()
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        return task

    def list_tasks(self) -> List[TaskDB]:
        if not self.db_session:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error de conexión a la base de datos",
            )
        if not self.db_session.query(TaskDB).count():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No hay tareas disponibles",
            )
        return self.db_session.query(TaskDB).all()

    def mark_task_as_completed(self, task_id: int) -> TaskResponse:
        task = self.db_session.query(TaskDB).filter(TaskDB.id == task_id).first()
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        task.completed = True
        self.db_session.commit()
        self.db_session.refresh(task)
        return task

    def get_expired_tasks(self) -> List[TaskDB]:
        today_now = date.today()
        expired_tasks = (
            self.db_session.query(TaskDB).filter(TaskDB.deadline < today_now).all()
        )
        if not expired_tasks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="No hay tareas caducadas"
            )
        return expired_tasks

    def delete_task(self, task_id: int):
        task = self.db_session.query(TaskDB).filter(TaskDB.id == task_id).first()
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        self.db_session.delete(task)
        self.db_session.commit()
        return {"message": "Tarea eliminada exitosamente"}


# TODO: Devolver 400 cuando los datos de entrada no sean válidos



# TODO: Implementar endpoints
@app.post("/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate):
    task_manager = NoteManager(SessionLocal())
    return task_manager.create_task(task)

@app.get("/tasks/", response_model=List[TaskResponse])
def list_tasks():
    task_manager = NoteManager(SessionLocal())
    return task_manager.list_tasks()

#     ...

# /tasks/caducadas tiene que declararse antes que /tasks/{task_id};
# si no, FastAPI intentaría interpretar "caducadas" como un id
@app.get("/tasks/caducadas", response_model=List[TaskResponse])
def obtener_tareas_caducadas():
    task_manager = NoteManager(SessionLocal())
    return task_manager.get_expired_tasks()

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def obtener_tarea(task_id: int):
    task_manager = NoteManager(SessionLocal())
    return task_manager.get_task(task_id)

@app.put("/tasks/{task_id}/completar", response_model=TaskResponse)
def mark_task_as_completed(task_id: int):
    task_manager = NoteManager(SessionLocal())
    return task_manager.mark_task_as_completed(task_id)


@app.get("/")
def root():
    return {"message": "Task Management API"}
