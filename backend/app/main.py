from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas, auth, database
# Importamos lo necesario para la seguridad
from app.auth import crear_token_acceso, obtener_identidad_actual
from fastapi.security import OAuth2PasswordRequestForm
from typing import List
# Inicialización de la base de datos
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="SMAT API - Unidad I")

# Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/usuarios/", response_model=schemas.UsuarioResponse, status_code=201, tags=["Seguridad"], summary="Crear un nuevo usuario administrador/sensor")
def registrar_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(database.get_db)):
    # Verificar si ya existe
    existe_usuario = db.query(models.UsuarioDB).filter(models.UsuarioDB.username == usuario.username).first()
    if existe_usuario:
        raise HTTPException(status_code=400, detail="El usuario ya existe")

    # Guardamos la contraseña EXACTAMENTE como vino
    nuevo_usuario = models.UsuarioDB(
        username=usuario.username,
        password=usuario.password  
    )
    
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario
# Endpoint para obtener el Token (Simulación de Login)
# --- SEGURIDAD ---
@app.post("/token", tags=["Seguridad"])
async def login_para_obtener_token(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(database.get_db)
):
    # 1. Buscamos al usuario en la DB
    usuario_db = db.query(models.UsuarioDB).filter(models.UsuarioDB.username == form_data.username).first()
    
    # 2. COMPARACIÓN TRADICIONAL: Comparamos texto plano directo con '=='
    if not usuario_db or usuario_db.password != form_data.password:
        raise HTTPException(status_code=400, detail="Usuario o contraseña incorrectos")
    
    # 3. Generamos el token de acceso
    token_acceso = crear_token_acceso(data={"sub": usuario_db.username})
    return {"access_token": token_acceso, "token_type": "bearer"}

# --- GESTIÓN DE ESTACIONES ---
@app.post("/estaciones/", status_code=201, tags=["Gestión de Infraestructura"], summary="Registrar una nueva estación")
async def crear_estacion(estacion: schemas.EstacionCreate, db: Session = Depends(database.get_db)):
    # Nota: Usamos schemas.EstacionCreate para validar la entrada
    nueva_estacion = models.EstacionDB(nombre=estacion.nombre, ubicacion=estacion.ubicacion)
    db.add(nueva_estacion)
    db.commit()
    db.refresh(nueva_estacion)
    return {"msj": "Estación guardada en DB", "data": nueva_estacion}

@app.get("/estaciones/", response_model=list[schemas.Estacion], tags=["SMAT"])
def listar_estaciones(db: Session = Depends(database.get_db)):
    return db.query(models.EstacionDB).all()

# --- TELEMETRÍA (LECTURAS) ---
@app.post("/lecturas", status_code=201, tags=["Telemetría de Sensores"], summary="Recibir datos de telemetría")
def crear_lectura(lectura: schemas.LecturaCreate, db: Session = Depends(database.get_db)):
    # Primero verificamos si la estación que manda el sensor realmente existe en SQLite
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == lectura.estacion_id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="La estación no existe")
    
    # Creamos el registro en la base de datos
    nueva_lectura = models.LecturaDB(
        valor=lectura.valor,
        estacion_id=lectura.estacion_id
    )
    db.add(nueva_lectura)
    db.commit()
    db.refresh(nueva_lectura)
    return nueva_lectura
@app.get("/lecturas", response_model=List[schemas.Lectura], tags=["Lecturas"], summary="Obtener el historial de todas las lecturas")
def obtener_todas_las_lecturas(db: Session = Depends(database.get_db)):
    # Trae todas las lecturas almacenadas en la base de datos SQLite
    lecturas = db.query(models.LecturaDB).all()
    return lecturas

# --- ANÁLISIS DE RIESGO ---
@app.get("/estaciones/{id}/riesgo", tags=["Análisis de Riesgo"], summary="Evaluar nivel de peligro actual")
def obtener_riesgo(id: int, db: Session = Depends(database.get_db)):
    # 1. Validar existencia en SQLite (No en listas temporales)
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    # 2. Obtener la última lectura de esta estación
    ultima_lectura = db.query(models.LecturaDB).filter(models.LecturaDB.estacion_id == id).order_by(models.LecturaDB.id.desc()).first()
    
    if not ultima_lectura:
        return {"id": id, "nivel": "SIN DATOS", "valor": 0}
    
    # 3. Motor de Reglas
    valor = ultima_lectura.valor
    if valor > 20.0:
        nivel = "PELIGRO"
    elif valor > 10.0:
        nivel = "ALERTA"
    else:
        nivel = "NORMAL"
        
    return {"id": id, "estacion": estacion.nombre, "valor": valor, "nivel": nivel}

# --- AUDITORÍA ---
@app.get("/estaciones/stats", tags=["Auditoría"])
def obtener_estadisticas(db: Session = Depends(database.get_db)):
    total_estaciones = db.query(models.EstacionDB).count()
    total_lecturas = db.query(models.LecturaDB).count()
    
    lectura_maxima = db.query(models.LecturaDB).order_by(models.LecturaDB.valor.desc()).first()
    
    punto_critico = None
    if lectura_maxima:
        estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == lectura_maxima.estacion_id).first()
        punto_critico = {
            "estacion": estacion.nombre if estacion else "Desconocida",
            "valor_maximo": lectura_maxima.valor
        }

    return {
        "total_estaciones": total_estaciones,
        "total_lecturas_procesadas": total_lecturas,
        "punto_critico_maximo": punto_critico or "Sin datos"
    }