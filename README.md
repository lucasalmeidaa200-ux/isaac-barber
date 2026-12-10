# ✂️ Isaac Barber — Sistema de agendamento para barbearia

Aplicativo web (PWA responsivo) para clientes agendarem horários na barbearia do Isaac, sem ligações nem mensagens. Projeto de portfólio, desenvolvido em etapas: **wireframes → front-end → banco de dados → back-end (API) → integração**.

<p align="center">
  <img src="docs/screenshots/1-login.png" width="230" alt="Tela de login">
  <img src="docs/screenshots/2-agendamento.png" width="230" alt="Tela de agendamento">
  <img src="docs/screenshots/3-concluido.png" width="230" alt="Agendamento concluído">
</p>

## Funcionalidades

- Cadastro com validação de CPF, endereço preenchido pelo CEP (ViaCEP) e senha forte
- Login com e-mail e senha (e com Google, em desenvolvimento); a sessão dura 15 dias
- Agendamento de serviço, data e horário, para 1 ou 2 pessoas
- Cancelamento com confirmação; o horário volta a ficar livre
- Notificações de agendamento e cancelamento

## Regras de negócio

| Regra | Detalhe |
|---|---|
| Funcionamento | Terça a sexta, 10h às 19h (almoço 12h–13h). Sábado, 10h às 15h. Fechado segunda, domingo e feriados |
| Duração | Cada atendimento ocupa 1 hora; **2 pessoas ocupam 2 horas seguidas** |
| Limites | 2 pessoas não podem invadir o almoço nem passar do fechamento (último horário só para 1 pessoa) |
| Por dia | No máximo **1 agendamento por cliente por dia** |
| Antecedência | Agenda de hoje até 60 dias à frente; horários que já começaram ficam bloqueados |
| Feriados | Nacionais, via [BrasilAPI](https://brasilapi.com.br), com cópia no banco |

As regras de horário valem **no back-end e também no banco de dados** (restrições do PostgreSQL), então nenhuma falha do app consegue gerar horários duplicados.

## Tecnologias

- **Front-end:** HTML, CSS e JavaScript puro
- **Back-end:** Python + FastAPI, autenticação com JWT e senhas com bcrypt
- **Banco de dados:** PostgreSQL
- **APIs externas:** ViaCEP (endereço) e BrasilAPI (feriados)

## Estrutura

```
isaac-barber/
├── frontend/    # telas do aplicativo (index.html, css/, js/)
├── backend/     # API FastAPI (app/, tests/)
├── database/    # schema.sql e testes.sql
└── docs/        # imagens do README
```

## Como rodar

### 1. Banco de dados
1. Instale o PostgreSQL e crie um banco chamado `isaac_barber`.
2. Execute o arquivo `database/schema.sql` (por exemplo, no Query Tool do pgAdmin).

### 2. Back-end
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
```
Copie `.env.example` para `.env` e preencha `DB_PASSWORD` e `JWT_SECRET`
(gere a chave com `python -c "import secrets; print(secrets.token_hex(32))"`). Depois:
```bash
uvicorn app.main:app --reload
```
A documentação interativa da API fica em http://127.0.0.1:8000/docs

Testes das regras de horário:
```bash
python -m unittest tests.test_regras -v
```

### 3. Front-end
Abra a pasta `frontend` no VS Code e use a extensão **Live Server** (clique direito em `index.html` > *Open with Live Server*).

## API

| Método | Rota | Função |
|---|---|---|
| POST | `/auth/cadastro` | Cria a conta |
| POST | `/auth/login` | Entra e recebe o token |
| GET | `/auth/eu` | Dados de quem está logado |
| GET | `/servicos` | Serviços e preços |
| GET | `/horarios?data=AAAA-MM-DD&pessoas=1` | Grade de horários do dia |
| POST | `/agendamentos` | Cria um agendamento |
| GET | `/agendamentos/meus` | Agendamentos futuros do cliente |
| GET | `/agendamentos/{id}` | Detalhes de um agendamento |
| DELETE | `/agendamentos/{id}` | Cancela e libera o horário |

## Status do projeto

- [x] Wireframes das telas
- [x] Front-end (protótipo funcional com dados no navegador)
- [x] Banco de dados PostgreSQL com regras de horário
- [x] API: cadastro, login, horários, agendar e cancelar
- [ ] Conectar o front-end à API
- [ ] Login com Google
- [ ] Recuperação de senha
- [ ] Painel do barbeiro (agenda do dia, dias fechados e avisos)
- [ ] Notificações push e publicação (deploy)

## Fluxo de trabalho

Cada novidade é desenvolvida em uma branch própria (`feature/nome-da-funcionalidade`) e entra na `main` por Pull Request. Mensagens de commit seguem o padrão `feat:`, `fix:` e `docs:`.
