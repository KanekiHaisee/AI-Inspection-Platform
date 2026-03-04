from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from . import projects, images  # Removed 'auth' import since no router exists
from .auth import get_current_user
from .models import User
from .schemas import UserCreate, Token, UserLogin  # Added UserLogin import
from sqlalchemy.orm import Session
from .database import get_db
from fastapi import Depends, HTTPException
from .auth import authenticate_user, create_access_token, get_password_hash
from datetime import timedelta
from fastapi import Form
Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
  )

# Removed: app.include_router(auth.router)  # auth.py has no router, endpoints are inline
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(images.router, prefix="/images", tags=["images"])

@app.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user.password)
    db_user = User(username=user.username, password_hash=hashed_password)
    db.add(db_user)
    try:
        db.commit()  # Added try-except for commit
        db.refresh(db_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}
@app.post("/token", response_model=Token)
def login_for_access_token(user: UserLogin, db: Session = Depends(get_db)):
    user_auth = authenticate_user(db, user.username, user.password)
    if not user_auth:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(data={"sub": user_auth.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}