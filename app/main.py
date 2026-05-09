import os
import shutil
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4, UUID

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Response, Form
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import FileResponse
from sqlmodel import Session, select
from pydantic import BaseModel
from jose import jwt, JWTError
from passlib.context import CryptContext
from fpdf import FPDF

from .database import get_session, create_db_and_tables
from .models import Empresa, Usuario, OrdemServico, Evidencia

# Configurações de Segurança
app = FastAPI(title="LogDrive SaaS API")
SECRET_KEY = "logdrive_saas_2026_ads_secret"
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Diretório de Uploads Protegido
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# Montagem de arquivos estáticos (Exceto uploads para segurança)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# --- UTILITÁRIOS DE SEGURANÇA ---
def hash_p(s): return pwd_context.hash(s)
def verify_p(s, h): return pwd_context.verify(s, h)

async def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(status_code=401, detail="Sessão expirada")
    
    user = session.exec(select(Usuario).where(Usuario.username == username)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    return user

# --- ROTAS DE AUTENTICAÇÃO E REGISTRO ---
class EmpresaRegistro(BaseModel):
    nome_fantasia: str
    cnpj: str
    admin_username: str
    admin_password: str

@app.post("/registrar-empresa")
async def registrar_empresa(d: EmpresaRegistro, session: Session = Depends(get_session)):
    if session.exec(select(Empresa).where(Empresa.cnpj == d.cnpj)).first():
        raise HTTPException(400, "CNPJ já cadastrado.")
    
    nova_empresa = Empresa(nome_fantasia=d.nome_fantasia, cnpj=d.cnpj)
    session.add(nova_empresa)
    session.commit()
    session.refresh(nova_empresa)

    novo_admin = Usuario(
        username=d.admin_username,
        senha_hash=hash_p(d.admin_password),
        role="admin",
        empresa_id=nova_empresa.id
    )
    session.add(novo_admin)
    session.commit()
    return {"msg": "SaaS ativado para sua empresa!"}

@app.post("/token")
async def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    u = session.exec(select(Usuario).where(Usuario.username == form.username)).first()
    if not u or not verify_p(form.password, u.senha_hash):
        raise HTTPException(400, "Usuário ou senha incorretos")
    
    token_data = {
        "sub": u.username, 
        "empresa_id": u.empresa_id, 
        "exp": datetime.utcnow() + timedelta(days=1)
    }
    return {"access_token": jwt.encode(token_data, SECRET_KEY, ALGORITHM), "token_type": "bearer"}

# --- GESTÃO DE ORDENS (MULTI-TENANT) ---
class OrdemCreate(BaseModel):
    cliente_nome: str
    cliente_telefone: str
    endereco_destino: str
    cep: str

@app.post("/ordens/")
def criar_ordem(d: OrdemCreate, user: Usuario = Depends(get_current_user), session: Session = Depends(get_session)):
    o = OrdemServico(**d.model_dump(), empresa_id=user.empresa_id)
    session.add(o)
    session.commit()
    session.refresh(o)
    return o

@app.get("/ordens/")
def listar_ordens(user: Usuario = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(
        select(OrdemServico)
        .where(OrdemServico.empresa_id == user.empresa_id)
        .order_by(OrdemServico.id.desc())
    ).all()

# --- RASTREIO E GPS (TEMPO REAL) ---
@app.get("/rastreio/{token}")
def consultar_rastreio(token: UUID, session: Session = Depends(get_session)):
    o = session.exec(select(OrdemServico).where(OrdemServico.token_rastreio == token)).first()
    if not o: raise HTTPException(404, "Rastreio não encontrado")
    return {
        "id": o.id, "cliente": o.cliente_nome, "status": o.status, 
        "endereco": o.endereco_destino, "motivo": o.motivo_ocorrencia,
        "lat_atual": o.lat_atual, "lon_atual": o.lon_atual
    }

@app.post("/ordens/{id}/posicao")
async def atualizar_posicao(id: int, lat: float = Form(...), lon: float = Form(...), session: Session = Depends(get_session)):
    o = session.get(OrdemServico, id)
    if o:
        o.lat_atual, o.lon_atual = lat, lon
        session.commit()
    return {"ok": True}

@app.post("/ordens/{id}/finalizar")
async def finalizar_entrega(
    id: int, 
    status: str, 
    motivo: Optional[str] = Form(None), 
    arquivo: Optional[UploadFile] = File(None), 
    session: Session = Depends(get_session)
):
    o = session.get(OrdemServico, id)
    if not o: raise HTTPException(404)
    
    o.status = status
    if status == "entregue" and arquivo:
        path = f"{UPLOAD_DIR}/{uuid4()}_{arquivo.filename}"
        with open(path, "wb") as buffer:
            shutil.copyfileobj(arquivo.file, buffer)
        session.add(Evidencia(arquivo_path=path, ordem_id=id))
        o.data_entrega = datetime.utcnow()
    elif status == "falha":
        o.motivo_ocorrencia = motivo
    
    session.commit()
    return {"ok": True}

# --- RELATÓRIOS E SEGURANÇA DE ARQUIVOS ---
@app.get("/relatorio-pdf")
def gerar_relatorio_pdf(user: Usuario = Depends(get_current_user), session: Session = Depends(get_session)):
    ordens = session.exec(select(OrdemServico).where(OrdemServico.empresa_id == user.empresa_id)).all()
    if not ordens: raise HTTPException(404, "Sem dados para o PDF")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(190, 10, f"LogDrive - {user.empresa.nome_fantasia}".encode('latin-1', 'ignore').decode('latin-1'), ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", size=10)
    for o in ordens:
        txt = f"ID: {o.id} | Cliente: {o.cliente_nome} | Status: {o.status.upper()}"
        pdf.cell(190, 8, txt.encode('latin-1', 'ignore').decode('latin-1'), border=1, ln=True)

    return Response(content=bytes(pdf.output()), media_type="application/pdf")

@app.get("/evidencia/{arquivo_nome}")
async def ver_foto(arquivo_nome: str, user: Usuario = Depends(get_current_user), session: Session = Depends(get_session)):
    path = f"{UPLOAD_DIR}/{arquivo_nome}"
    evidencia = session.exec(select(Evidencia).where(Evidencia.arquivo_path == path)).first()
    if not evidencia: raise HTTPException(404)
    
    ordem = session.get(OrdemServico, evidencia.ordem_id)
    if ordem.empresa_id != user.empresa_id:
        raise HTTPException(403, "Acesso negado à evidência de outra empresa")
    
    return FileResponse(path)

# --- SUPER ADMIN (VISÃO GLOBAL) ---
@app.get("/super-admin/dashboard")
async def dashboard_global(user: Usuario = Depends(get_current_user), session: Session = Depends(get_session)):
    if user.username != "admin": raise HTTPException(403)
    empresas = session.exec(select(Empresa)).all()
    return [{"id": e.id, "nome": e.nome_fantasia, "total_ordens": len(e.ordens)} for e in empresas]

@app.get("/setup-comercial")
def setup_inicial(session: Session = Depends(get_session)):
    if not session.exec(select(Empresa)).first():
        e = Empresa(nome_fantasia="LogDrive Matriz", cnpj="00.000.000/0001-00")
        session.add(e); session.commit(); session.refresh(e)
        u = Usuario(username="admin", senha_hash=hash_p("123456"), empresa_id=e.id, role="admin")
        session.add(u); session.commit()
    return {"msg": "Admin mestre criado com sucesso!"}