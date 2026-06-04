import os
import shutil
from typing import List

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from read_files import ReadFiles

UPLOADS_DIR = "./facturas/uploads"
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}

app = FastAPI(title="Invoice Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(UPLOADS_DIR, exist_ok=True)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "mensaje": "API funcionando correctamente",
    }


@app.post("/api/documentos")
async def subir_documentos(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No se recibieron archivos.")

    guardados = []
    rechazados = []

    for archivo in files:
        extension = os.path.splitext(archivo.filename)[1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            rechazados.append({
                "archivo": archivo.filename,
                "motivo": f"Extensión no soportada ({extension}). Permitidas: pdf, png, jpg, jpeg.",
            })
            continue

        destino = os.path.join(UPLOADS_DIR, archivo.filename)
        with open(destino, "wb") as f:
            shutil.copyfileobj(archivo.file, f)
        guardados.append(archivo.filename)

    return {
        "mensaje": "Carga completada.",
        "guardados": guardados,
        "rechazados": rechazados,
        "total_documentos_disponibles": _contar_documentos(),
    }


@app.post("/api/procesar")
async def procesar_documentos():
    if _contar_documentos() == 0:
        return JSONResponse(
            status_code=400,
            content={
                "alerta": "No hay documentos cargados. Sube facturas antes de ejecutar el procesamiento.",
            },
        )

    reader = ReadFiles(uploads_dir=UPLOADS_DIR)
    resultado = reader.read_documents()
    return resultado


def _contar_documentos() -> int:
    if not os.path.isdir(UPLOADS_DIR):
        return 0
    return sum(
        1 for f in os.listdir(UPLOADS_DIR)
        if os.path.isfile(os.path.join(UPLOADS_DIR, f))
        and os.path.splitext(f)[1].lower() in ALLOWED_EXTENSIONS
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
