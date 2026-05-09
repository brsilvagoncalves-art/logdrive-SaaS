from sqlmodel import SQLModel, create_engine, Session

# Nome do arquivo onde os dados de todas as empresas serão salvos
sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

# O argumento 'check_same_thread=False' permite que o FastAPI trabalhe com 
# múltiplas requisições (threads) no SQLite sem travar o banco.
engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})

def create_db_and_tables():
    """
    Esta função importa os modelos e cria as tabelas no banco.
    É chamada pelo main.py assim que o servidor inicia.
    """
    # Importamos os modelos aqui para garantir que o SQLModel os reconheça
    from . import models 
    SQLModel.metadata.create_all(engine)

def get_session():
    """
    Gera uma sessão para cada operação no banco (Injeção de Dependência).
    O 'yield' garante que a conexão seja fechada automaticamente após o uso.
    """
    with Session(engine) as session:
        yield session