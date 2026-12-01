from db import conn

class EstoqueInsuficiente(Exception):
    pass

TRANSICOES = {"pendente": {"concluido", "cancelado"}}

def transicao_valida(atual: str, novo: str) -> bool:
    return novo in TRANSICOES.get(atual, set())

def reservar(oferta_id, comprador_id, qtd):
    if qtd <= 0:
        raise ValueError("Quantidade inválida")
    with conn() as c:  # transação única; FOR UPDATE serializa reservas da mesma oferta
        o = c.execute("SELECT quantidade_disponivel q FROM oferta WHERE id=%s AND ativa FOR UPDATE", (oferta_id,)).fetchone()
        if not o:
            raise LookupError("Oferta indisponível")
        if o["q"] < qtd:
            raise EstoqueInsuficiente("Estoque insuficiente")
        rid = c.execute("INSERT INTO reserva(oferta_id,comprador_id,quantidade) VALUES(%s,%s,%s) RETURNING id",
                        (oferta_id, comprador_id, qtd)).fetchone()["id"]
        c.execute("UPDATE oferta SET quantidade_disponivel=quantidade_disponivel-%s WHERE id=%s", (qtd, oferta_id))
    return rid

def atualizar_status(reserva_id, novo, ator_id):
    with conn() as c:
        r = c.execute("SELECT r.*, o.produtor_id FROM reserva r JOIN oferta o ON o.id=r.oferta_id"
                      " WHERE r.id=%s FOR UPDATE OF r", (reserva_id,)).fetchone()
        if not r or ator_id not in (r["comprador_id"], r["produtor_id"]):
            raise PermissionError("Sem permissão")
        if novo == "concluido" and ator_id != r["produtor_id"]:
            raise PermissionError("Só o produtor conclui a reserva")
        if not transicao_valida(r["status"], novo):
            raise ValueError("Transição de status inválida")
        c.execute("UPDATE reserva SET status=%s, atualizada_em=now() WHERE id=%s", (novo, reserva_id))
        if novo == "cancelado":
            c.execute("UPDATE oferta SET quantidade_disponivel=quantidade_disponivel+%s WHERE id=%s",
                      (r["quantidade"], r["oferta_id"]))

def do_comprador(uid):
    with conn() as c:  # telefone do produtor só aparece com reserva pendente
        return c.execute("SELECT r.id, r.quantidade, r.status, cu.nome AS produto, o.unidade, o.local_retirada, u.nome AS produtor,"
                         " CASE WHEN r.status='pendente' THEN u.telefone END AS telefone_produtor FROM reserva r"
                         " JOIN oferta o ON o.id=r.oferta_id JOIN colheita h ON h.id=o.colheita_id"
                         " JOIN plantio p ON p.id=h.plantio_id JOIN cultura cu ON cu.id=p.cultura_id"
                         " JOIN usuario u ON u.id=o.produtor_id WHERE r.comprador_id=%s ORDER BY r.criada_em DESC", (uid,)).fetchall()

def do_produtor(uid):
    with conn() as c:
        return c.execute("SELECT r.id, r.quantidade, r.status, cu.nome AS produto, o.unidade, u.nome AS comprador FROM reserva r"
                         " JOIN oferta o ON o.id=r.oferta_id JOIN colheita h ON h.id=o.colheita_id"
                         " JOIN plantio p ON p.id=h.plantio_id JOIN cultura cu ON cu.id=p.cultura_id"
                         " JOIN usuario u ON u.id=r.comprador_id WHERE o.produtor_id=%s ORDER BY r.criada_em DESC", (uid,)).fetchall()
