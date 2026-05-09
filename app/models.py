from datetime import datetime
from typing import Optional, List
from uuid import uuid4, UUID
from sqlmodel import SQLModel, Field, Relationship

class Empresa(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome_fantasia: str
    cnpj: str = Field(unique=True, index=True)
    usuarios: List["Usuario"] = Relationship(back_populates="empresa")
    ordens: List["OrdemServico"] = Relationship(back_populates="empresa")

class Usuario(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    senha_hash: str
    role: str = Field(default="admin")
    empresa_id: int = Field(foreign_key="empresa.id")
    empresa: Empresa = Relationship(back_populates="usuarios")

class OrdemServico(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    token_rastreio: UUID = Field(default_factory=uuid4, index=True, unique=True)
    empresa_id: int = Field(foreign_key="empresa.id")
    empresa: Empresa = Relationship(back_populates="ordens")
    cliente_nome: str
    cliente_telefone: Optional[str] = None
    endereco_destino: str
    cep: str
    status: str = Field(default="pendente")
    motivo_ocorrencia: Optional[str] = None
    lat_atual: Optional[float] = None
    lon_atual: Optional[float] = None
    data_criacao: datetime = Field(default_factory=datetime.utcnow)
    data_entrega: Optional[datetime] = None
    evidencias: List["Evidencia"] = Relationship(back_populates="ordem")

class Evidencia(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    arquivo_path: str
    ordem_id: int = Field(foreign_key="ordemservico.id")
    ordem: OrdemServico = Relationship(back_populates="evidencias")