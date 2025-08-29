from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import secrets
import hashlib
from pydantic import BaseModel, constr


logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

app = FastAPI(
    title="Sistema de Notas",
    description="Sistema de gestión de notas personal con características de seguridad y confiabilidad",
    version="1.0.0"
)


templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


security = HTTPBasic()
SECRET_KEY = "your-secret-key-here"  # En producción, usar variables de entorno

class Note(BaseModel):
    id: int
    title: constr(min_length=1, max_length=100)
    content: constr(min_length=1)
    created_at: str
    category: Optional[str] = None
    is_important: bool = False


NOTES_FILE = "notes.json"
BACKUP_FILE = "notes_backup.json"

def load_notes():
    try:
        with open(NOTES_FILE, "r") as f:
            notes = json.load(f)
            
            with open(BACKUP_FILE, "w") as backup:
                json.dump(notes, backup)
            return notes
    except FileNotFoundError:
       
        try:
            with open(BACKUP_FILE, "r") as backup:
                return json.load(backup)
        except FileNotFoundError:
            return []
    except json.JSONDecodeError:
        logging.error("Error al decodificar el archivo de notas")
        return []

def save_notes(notes: List[dict]):
    try:
        with open(NOTES_FILE, "w") as f:
            json.dump(notes, f, indent=2)
      
        with open(BACKUP_FILE, "w") as backup:
            json.dump(notes, backup, indent=2)
    except Exception as e:
        logging.error(f"Error al guardar notas: {str(e)}")
        raise HTTPException(status_code=500, detail="Error al guardar la nota")

def get_current_user(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(credentials.username, "admin")
    correct_password = secrets.compare_digest(
        hashlib.sha256(credentials.password.encode()).hexdigest(),
        hashlib.sha256("password".encode()).hexdigest()
    )
    if not (correct_username and correct_password):
        logging.warning(f"Intento de acceso fallido para el usuario: {credentials.username}")
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/", response_class=HTMLResponse)
async def read_root(
    request: Request,
    current_user: str = Depends(get_current_user)
):
    try:
        notes = load_notes()
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "notes": notes,
                "username": current_user,
                "categories": sorted(set(note.get("category", "") for note in notes))
            }
        )
    except Exception as e:
        logging.error(f"Error en read_root: {str(e)}")
        raise HTTPException(status_code=500, detail="Error al cargar las notas")

@app.post("/add-note")
async def add_note(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    category: str = Form(None),
    is_important: bool = Form(False),
    current_user: str = Depends(get_current_user)
):
    try:
        # Validaciones
        if not title.strip() or not content.strip():
            return templates.TemplateResponse(
                "index.html",
                {
                    "request": request,
                    "error": "El título y contenido son requeridos",
                    "notes": load_notes()
                },
                status_code=400
            )
        
        notes = load_notes()
        new_note = {
            "id": len(notes) + 1,
            "title": title.strip(),
            "content": content.strip(),
            "category": category.strip() if category else None,
            "is_important": is_important,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "created_by": current_user
        }
        
        notes.append(new_note)
        save_notes(notes)
        logging.info(f"Nota creada por {current_user}: ID {new_note['id']}")
        return RedirectResponse(url="/", status_code=303)
    
    except Exception as e:
        logging.error(f"Error al crear nota: {str(e)}")
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "error": "Error al crear la nota",
                "notes": load_notes()
            },
            status_code=500
        )

@app.post("/delete-note/{note_id}")
async def delete_note(
    note_id: int,
    current_user: str = Depends(get_current_user)
):
    try:
        notes = load_notes()
        note_to_delete = next((note for note in notes if note["id"] == note_id), None)
        
        if not note_to_delete:
            raise HTTPException(status_code=404, detail="Nota no encontrada")
            
        notes = [note for note in notes if note["id"] != note_id]
        save_notes(notes)
        logging.info(f"Nota {note_id} eliminada por {current_user}")
        return RedirectResponse(url="/", status_code=303)
    
    except Exception as e:
        logging.error(f"Error al eliminar nota {note_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Error al eliminar la nota")

@app.get("/api/notes", response_model=List[dict])
async def get_notes(
    category: Optional[str] = None,
    current_user: str = Depends(get_current_user)
):
    try:
        notes = load_notes()
        if category:
            notes = [note for note in notes if note.get("category") == category]
        return notes
    except Exception as e:
        logging.error(f"Error al obtener notas: {str(e)}")
        raise HTTPException(status_code=500, detail="Error al obtener las notas")

@app.get("/health")
async def health_check():
    try:
        # Verificar acceso a archivos
        Path(NOTES_FILE).touch(exist_ok=True)
        Path(BACKUP_FILE).touch(exist_ok=True)
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logging.error(f"Error en health check: {str(e)}")
        raise HTTPException(status_code=500, detail="Sistema no saludable")

if __name__ == "__main__":
    import uvicorn
    
    # Verificar si los archivos existen, si no, crearlos
    if not Path(NOTES_FILE).exists():
        save_notes([])
    
    # Configurar el servidor
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
