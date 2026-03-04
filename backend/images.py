from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from .database import get_db
from .models import Image, Project, User
from .schemas import ImageResponse
from .auth import get_current_user

router = APIRouter()
UPLOAD_DIR = "storage/projects"

@router.post("/upload/{project_id}", response_model=ImageResponse)
def upload_image(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project_dir = os.path.join(UPLOAD_DIR, str(project_id))
    os.makedirs(project_dir, exist_ok=True)
    filepath = os.path.join(project_dir, file.filename)
    
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    db_image = Image(filename=file.filename, filepath=filepath, project_id=project_id)
    db.add(db_image)
    db.commit()
    db.refresh(db_image)
    return db_image

@router.get("/{project_id}", response_model=List[ImageResponse])
def list_images(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    images = db.query(Image).filter(Image.project_id == project_id).all()
    return images

@router.delete("/{image_id}")
def delete_image(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    
    project = db.query(Project).filter(Project.id == image.project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    try:
        if os.path.exists(image.filepath):
            os.remove(image.filepath)
        else:
            print(f"Debug: File {image.filepath} not found, removing from DB only")
    except Exception as e:
        print(f"Debug: Error deleting file {image.filepath}: {e}")
    
    db.delete(image)
    db.commit()
    return {"message": "Image deleted"}
    
    os.remove(image.filepath)
    db.delete(image)
    db.commit()
    return {"message": "Image deleted"}