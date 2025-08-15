# database.py

import os
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from datetime import datetime

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")

Base = declarative_base()

class Folder(Base):
    __tablename__ = 'folders'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    tasks = relationship("Task", back_populates="folder_obj")

class Task(Base):
    __tablename__ = 'tasks'
    id = Column(Integer, primary_key=True, index=True)
    description = Column(String)
    due_date = Column(DateTime)
    completed = Column(Boolean, default=False)
    folder_id = Column(Integer, ForeignKey('folders.id'))
    folder_obj = relationship("Folder", back_populates="tasks")

engine = create_engine(DATABASE_URL)
Base.metadata.create_all(bind=engine)
Session = sessionmaker(autoflush=False, autocommit=False, bind=engine)

def get_or_create_folder(session, folder_name):
    folder = session.query(Folder).filter_by(name=folder_name).first()
    if not folder:
        folder = Folder(name=folder_name)
        session.add(folder)
        session.commit()
    return folder

def create_default_folder(session):
    # Esto asegura que siempre haya una carpeta "Sin Carpeta"
    default_folder = session.query(Folder).filter_by(name="Sin Carpeta").first()
    if not default_folder:
        default_folder = Folder(name="Sin Carpeta")
        session.add(default_folder)
        session.commit()
        
def initialize_database():
    session = Session()
    create_default_folder(session)
    session.close()

# Llamar a la inicialización para crear la carpeta por defecto al inicio
initialize_database()