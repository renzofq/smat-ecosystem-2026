from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas, auth, database
# Importamos lo necesario para la seguridad
from app.auth import crear_token_acceso, obtener_identidad_actual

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

# --- SEGURIDAD ---
@app.post("/token", tags=["Seguridad"])
async def login_para_obtener_token():
    return {"access_token": crear_token_acceso({"sub": "admin_smat"}), "token_type": "bearer"}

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
@app.post("/lecturas/", status_code=201, tags=["Telemetría de Sensores"], summary="Recibir datos de telemetría")
def registrar_lectura(
    lectura: schemas.LecturaCreate, 
    db: Session = Depends(database.get_db), 
    token: str = Depends(obtener_identidad_actual)
):
    # Validación de Integridad: ¿Existe la estación?
    estacion_db = db.query(models.EstacionDB).filter(models.EstacionDB.id == lectura.estacion_id).first()
    if not estacion_db:
        raise HTTPException(status_code=404, detail="Error de Integridad: La estación no existe.")
    
    nueva_lectura = models.LecturaDB(**lectura.dict())
    db.add(nueva_lectura)
    db.commit()
    db.refresh(nueva_lectura)
    return {"status": "Lectura registrada con éxito", "id": nueva_lectura.id}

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