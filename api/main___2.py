from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from datetime import datetime, date, timezone
from typing import List

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, create_engine, values
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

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
            raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El título es obligatorio",
                )
        
        if not values.get("content", "").strip():
            raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El contenido es obligatorio",
                )

        if len(values.get("title")) > 20:
            raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El título no puede tener más de 20 caracteres",
                )

        if len(values.get("content")) > 200:
            raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El contenido no puede tener más de 200 caracteres",
                )
        return values

    @field_validator("deadline")
    def deadline_no_puede_ser_pasado(cls, v: date) -> date:
        """
        Validación de negocio: no se puede crear una tarea cuyo deadline
        ya haya pasado. Devuelve ValueError que Pydantic convierte en 422.
        """
        if v < date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El deadline no puede ser una fecha pasada"
            )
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

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# class db_session:
#     def __init__(self):
#         self.db = SessionLocal()

#     def __enter__(self):
#         return self.db

#     def __exit__(self, exc_type, exc_value, traceback):
#         self.db.close()

class db_query:
    def __init__(self, db):
        self.db = db

    def get_task(self, task_id: int) -> TaskDB:
        return self.db.query(TaskDB).filter(TaskDB.id == task_id).first()

    def list_tasks(self) -> List[TaskDB]:
        return self.db.query(TaskDB).all()

    def create_task(self, task_create: TaskCreate) -> TaskDB:
        new_task = TaskDB(
            title=task_create.title,
            content=task_create.content,
            deadline=task_create.deadline,
            completed=False,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(new_task)
        self.db.commit()
        self.db.refresh(new_task)
        return new_task

    def mark_task_as_completed(self, task_id: int) -> TaskDB:
        task = self.get_task(task_id)
        if task:
            task.completed = True
            self.db.commit()
            self.db.refresh(task)
        return task

    def get_expired_tasks(self) -> List[TaskDB]:
        today_now = date.today()
        return self.db.query(TaskDB).filter(TaskDB.deadline < today_now).all()

    def delete_task(self, task_id: int):
        task = self.get_task(task_id)
        if task:
            self.db.delete(task)
            self.db.commit()

# TODO: Implementar clase TaskManager con lógica de negocio
class NoteManager:
    def __init__(self, db_session):
        self.db_session = db_session

    def create_task(self, task_create: TaskCreate) -> TaskResponse:
        new_task = db_query(self.db_session).create_task(task_create)
        return new_task

    def get_task(self, task_id: int) -> TaskResponse:
        task = db_query(self.db_session).get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        return task

    def list_tasks(self) -> List[TaskDB]:
        return db_query(self.db_session).list_tasks()

    def mark_task_as_completed(self, task_id: int) -> TaskResponse:
        task = db_query(self.db_session).mark_task_as_completed(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada"
            )
        return task

    def get_expired_tasks(self) -> List[TaskDB]:
        today_now = date.today()
        expired_tasks = db_query(self.db_session).get_expired_tasks()
        if not expired_tasks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="No hay tareas caducadas"
            )
        return expired_tasks

    def delete_task(self, task_id: int):
        task = db_query(self.db_session).get_task(task_id)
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
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    task_manager = NoteManager(db)
    return task_manager.create_task(task)

@app.get("/tasks/", response_model=List[TaskResponse])
def list_tasks(db: Session = Depends(get_db)):
    task_manager = NoteManager(db)
    return task_manager.list_tasks()

#     ...

# /tasks/caducadas tiene que declararse antes que /tasks/{task_id};
# si no, FastAPI intentaría interpretar "caducadas" como un id
@app.get("/tasks/caducadas", response_model=List[TaskResponse])
def obtener_tareas_caducadas(db: Session = Depends(get_db)): 
    task_manager = NoteManager(db)
    return task_manager.get_expired_tasks()

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def obtener_tarea(task_id: int, db: Session = Depends(get_db)):
    task_manager = NoteManager(db)
    return task_manager.get_task(task_id)

@app.put("/tasks/{task_id}/completar", response_model=TaskResponse)
def mark_task_as_completed(task_id: int, db: Session = Depends(get_db)):
    task_manager = NoteManager(db)
    return task_manager.mark_task_as_completed(task_id)

@app.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task_manager = NoteManager(db)
    return task_manager.delete_task(task_id)


@app.get("/")
def root():
    return {"message": "Task Management API"}
