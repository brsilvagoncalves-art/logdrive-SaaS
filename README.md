🚀 LogDrive - Sistema SaaS de Logística
O LogDrive é uma plataforma de gerenciamento de entregas desenvolvida para modernizar a logística de transportadoras. O sistema opera no modelo SaaS (Software as a Service) com arquitetura Multi-tenant, permitindo que múltiplas empresas gerenciem suas operações de forma totalmente isolada e segura.

Este projeto representa um marco na minha transição de carreira do planejamento industrial para o desenvolvimento de software, aplicando conceitos avançados de ADS.

🛠️ Tecnologias Utilizadas
Backend: Python com FastAPI (Alta performance e tipagem rápida).

Banco de Dados: SQLModel (ORM moderno integrando SQLAlchemy e Pydantic).

Frontend: HTML5, CSS3 (Bootstrap 5) e JavaScript Vanila.

Geolocalização: Leaflet.js para mapas em tempo real.

BI & Dashboards: Chart.js para análise visual de performance.

Segurança: Autenticação OAuth2 com JWT (JSON Web Tokens).

✨ Funcionalidades Principais
Arquitetura Multi-tenant: Isolamento completo de dados por empresa. Cada cliente possui seus próprios usuários, motoristas e registros de entrega.

Rastreio em Tempo Real: Visualização ao vivo da posição do motorista no mapa através da API de Geolocalização do navegador.

Torre de Controle (Admin): Dashboard com gráficos de performance (Entregas x Falhas) e gestão de ordens de serviço.

Comunicação Integrada: Geração automática de links de rastreio para envio via WhatsApp para clientes e motoristas.

Segurança de Dados: Rota protegida para visualização de evidências de entrega, garantindo que fotos e documentos sejam acessados apenas pela empresa proprietária.

Relatórios Profissionais: Exportação de histórico de entregas em formato PDF.

📂Estrutura do Projeto

logdrive/
├── app/
│   ├── main.py          # Lógica central, rotas e segurança
│   ├── models.py        # Definição das tabelas (SaaS Multi-tenant)
│   ├── database.py      # Conexão e sessão do banco de dados
│   └── static/          # Telas (Admin, Rastreio, Entrega, Login)
├── uploads/             # Armazenamento protegido de evidências
└── README.md            # Documentação do projeto

🚀 Como Executar

pip install fastapi sqlmodel uvicorn python-multipart fpdf python-jose[cryptography] passlib[bcrypt]
    ```
3.  Inicie o servidor:
    uvicorn app.main:app --reload
    
4.  Acesse `http://localhost:8000/static/cadastro.html` para registrar sua primeira empresa.