# AgroConecta Local — Etapa 4 (Protótipo Funcional)

Sistema de apoio à agricultura familiar: registro de plantio/colheita, previsão regional de oferta,
vitrine e reserva de produtos. **CSI991 – Projeto Integrador II · UFOP · Yuri Antonio Ferreira Romão (24.2.8116)**

Stack: Python 3.11+ · Flet · PostgreSQL · Docker.

## Estrutura
```
schema.sql            tabelas, CHECKs, view vw_previsao_regional, índices, carga inicial de culturas
docker-compose.yml    serviços db (PostgreSQL) e app (Flet web, porta 8550)
src/auth.py           cadastro/login (bcrypt)             -> RF-01
src/producao.py       plantio, data estimada, colheita    -> RF-02, RF-03, RF-04
src/previsao.py       painel regional                     -> RF-05
src/catalogo.py       publicação e vitrine                -> RF-06
src/reservas.py       reserva c/ SELECT ... FOR UPDATE    -> RF-07, RF-08
src/main.py           interface Flet (desktop e web)      -> RNF-01, RNF-04
tests/test_core.py    testes unitários e de integração
```

## Instalação e execução

### Opção A — tudo em Docker (navegador)
```bash
docker compose up --build
# abrir http://localhost:8550
```

### Opção B — banco em Docker, app local (desktop)
```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DATABASE_URL=postgresql://agro:agro@localhost:5432/agroconecta   # Windows: set ...
python src/main.py            # janela desktop
WEB=1 python src/main.py      # ou no navegador, porta 8550
```
Para recriar o banco do zero: `docker compose down -v && docker compose up -d db`.

## Testes
```bash
pytest -q tests                                   # unitários (sem banco)
DATABASE_URL=postgresql://agro:agro@localhost:5432/agroconecta pytest -q tests   # + integração
```
Cobertura: data estimada de colheita, hash bcrypt com salt, transições de status,
**concorrência de reservas** (6 threads disputando 3 unidades) e devolução de estoque no cancelamento.

## Fluxo de demonstração
1. Criar conta **Produtor** → Plantio: registrar (data de colheita calculada automaticamente).
2. Colheita: registrar volume → publicar na vitrine (preço, quantidade, local).
3. Criar conta **Comprador** → Vitrine: reservar → Minhas reservas.
4. Produtor → Reservas: Concluir ou Cancelar. Painel: previsão regional por mês.

## Requisitos atendidos
Must: RF-01, 02, 04, 05, 06 · Should: RF-03, 07, 08 · RNF-01 a 04.

## Decisões e limitações
- O Flet chama os módulos de serviço diretamente (sem API REST/JWT da Etapa 3); a separação em módulos foi mantida
  e o acesso ao banco só ocorre na camada de serviços, com consultas parametrizadas.
- Cache SQLite offline e sincronização (Etapa 3, seção 4) ficam como **próximos passos**.
- Telefone do produtor só é exibido ao comprador com reserva pendente (LGPD).
- Ciclos médios das culturas são aproximados e devem ser validados com EMATER/associações.
- Senhas mínimas de 6 caracteres; sessão apenas em memória do app.
