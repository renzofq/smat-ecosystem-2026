from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

#ESQUEMAS DE LECTURAS

class LecturaBase(BaseModel):
    valor: float
    estacion_id: int

class LecturaCreate(LecturaBase):
    fecha: Optional[datetime] = None

class Lectura(LecturaBase):
    id: int
    fecha: datetime

    class Config:
        from_attributes = True


#ESQUEMAS DE ESTACIONES
class EstacionBase(BaseModel):
    nombre: str
    ubicacion: str

class EstacionCreate(EstacionBase):
    pass

class Estacion(EstacionBase):
    id: int
    lecturas: List[Lectura] = [] 

    class Config:
        from_attributes = True

#ESQUEMAS DE USUARIOS

class UsuarioCreate(BaseModel):
    username: str
    password: str  # Texto plano

class UsuarioResponse(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True