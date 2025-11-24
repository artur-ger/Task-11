from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from database_operations import StudentDB

app = FastAPI()
db = StudentDB()

# Добавляем схему аутентификации
security = HTTPBearer()

# Модели
class StudentCreate(BaseModel):
    last_name: str
    first_name: str
    faculty: str
    subject: str
    score: float

class StudentUpdate(BaseModel):
    last_name: str = None
    first_name: str = None
    faculty: str = None
    subject: str = None
    score: float = None

class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

# Функция для получения текущего пользователя по токену из заголовка
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials  # Это токен из заголовка Authorization
    user = db.get_user_by_session_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

# Эндпоинты аутентификации
@app.post("/auth/register")
def register_user(user: UserCreate):
    try:
        db.create_user(username=user.username, password=user.password)
        return {"message": "User registered successfully"}
    except ValueError:
        raise HTTPException(status_code=400, detail="Username already exists")

@app.post("/auth/login")
def login_user(user: UserLogin):
    authenticated_user = db.authenticate_user(user.username, user.password)
    if not authenticated_user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = db.create_session(authenticated_user.id)
    return {"message": "Logged in successfully", "token": token}

@app.post("/auth/logout")
def logout_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if db.logout_user(token):
        return {"message": "Logged out successfully"}
    raise HTTPException(status_code=401, detail="Invalid session")

# CRUD-эндпоинты (теперь требуют аутентификации)
@app.post("/students/")
def create_student(student: StudentCreate, user=Depends(get_current_user)):
    return db.create_student(
        last_name=student.last_name,
        first_name=student.first_name,
        faculty=student.faculty,
        subject=student.subject,
        score=student.score
    )

@app.get("/students/")
def read_all_students(user=Depends(get_current_user)):
    return db.get_all_students()

@app.get("/students/{student_id}")
def read_student(student_id: int, user=Depends(get_current_user)):
    student = db.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student

@app.put("/students/{student_id}")
def update_student(student_id: int, student: StudentUpdate, user=Depends(get_current_user)):
    updated = db.update_student(
        student_id,
        last_name=student.last_name,
        first_name=student.first_name,
        faculty=student.faculty,
        subject=student.subject,
        score=student.score
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return updated

@app.delete("/students/{student_id}")
def delete_student(student_id: int, user=Depends(get_current_user)):
    deleted = db.delete_student(student_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student deleted successfully"}