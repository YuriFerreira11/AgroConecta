import os, sys, threading, uuid
from datetime import date
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import auth, producao, reservas

# ---- unitários (sem banco) ----
def test_data_estimada():
    assert producao.data_estimada(date(2026, 10, 20), 70) == date(2026, 12, 29)  # exemplo da Etapa 3

def test_hash_bcrypt():
    h = auth.hash_senha("segredo123")
    assert h != "segredo123" and h.startswith("$2") and auth.confere_senha("segredo123", h)
    assert not auth.confere_senha("errada", h)
    assert auth.hash_senha("segredo123") != h  # salt individual

def test_transicoes():
    assert reservas.transicao_valida("pendente", "concluido")
    assert reservas.transicao_valida("pendente", "cancelado")
    assert not reservas.transicao_valida("concluido", "cancelado")
    assert not reservas.transicao_valida("cancelado", "pendente")

# ---- integração (requer PostgreSQL com schema.sql; rode: DATABASE_URL=... pytest) ----
db = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL não definido")

@pytest.fixture
def oferta():
    from datetime import date as d
    from db import conn
    import catalogo
    s = uuid.uuid4().hex[:8]
    pid = auth.cadastrar("Prod", f"p{s}@t.com", "123456", "produtor", municipio="GV", uf="MG")
    cid = auth.cadastrar("Comp", f"c{s}@t.com", "123456", "comprador")
    pl = producao.registrar_plantio(pid, producao.culturas()[0]["id"], 1, d.today(), 10)["id"]
    h = producao.registrar_colheita(pid, pl, 10, d.today())
    return pid, cid, catalogo.publicar(pid, h, 5, 3, "Feira")

@db
def test_concorrencia_nao_vende_alem_do_estoque(oferta):
    _, cid, of = oferta
    ok, falhas = [], []
    def t():
        try: ok.append(reservas.reservar(of, cid, 1))
        except reservas.EstoqueInsuficiente: falhas.append(1)
    ths = [threading.Thread(target=t) for _ in range(6)]
    [x.start() for x in ths]; [x.join() for x in ths]
    assert len(ok) == 3 and len(falhas) == 3

@db
def test_cancelamento_devolve_estoque(oferta):
    from db import conn
    pid, cid, of = oferta
    r = reservas.reservar(of, cid, 2)
    reservas.atualizar_status(r, "cancelado", cid)
    with conn() as c:
        assert c.execute("SELECT quantidade_disponivel q FROM oferta WHERE id=%s", (of,)).fetchone()["q"] == 3
