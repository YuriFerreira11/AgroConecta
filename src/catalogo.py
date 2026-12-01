from db import conn

def publicar(produtor_id, colheita_id, preco, quantidade, local):
    if preco < 0 or quantidade <= 0 or not local.strip():
        raise ValueError("Preço, quantidade e local de retirada são obrigatórios")
    with conn() as c:
        h = c.execute("SELECT h.unidade FROM colheita h JOIN plantio p ON p.id=h.plantio_id"
                      " WHERE h.id=%s AND p.produtor_id=%s", (colheita_id, produtor_id)).fetchone()
        if not h:
            raise PermissionError("Colheita não pertence ao produtor")
        return c.execute("INSERT INTO oferta(colheita_id,produtor_id,preco_unitario,unidade,quantidade_disponivel,local_retirada)"
                         " VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
                         (colheita_id, produtor_id, preco, h["unidade"], quantidade, local)).fetchone()["id"]

def vitrine():
    """Telefone do produtor NAO e exposto aqui (LGPD)."""
    with conn() as c:
        return c.execute("SELECT o.id, cu.nome AS produto, u.nome AS produtor, pr.municipio, o.preco_unitario,"
                         " o.unidade, o.quantidade_disponivel, o.local_retirada FROM oferta o"
                         " JOIN colheita h ON h.id=o.colheita_id JOIN plantio p ON p.id=h.plantio_id"
                         " JOIN cultura cu ON cu.id=p.cultura_id JOIN usuario u ON u.id=o.produtor_id"
                         " JOIN produtor pr ON pr.usuario_id=o.produtor_id"
                         " WHERE o.ativa AND o.quantidade_disponivel>0 ORDER BY o.publicada_em DESC").fetchall()
