from datetime import date, timedelta
from db import conn

def data_estimada(data_plantio: date, ciclo_dias: int) -> date:
    return data_plantio + timedelta(days=ciclo_dias)

def culturas():
    with conn() as c:
        return c.execute("SELECT * FROM cultura ORDER BY nome").fetchall()

def registrar_plantio(produtor_id, cultura_id, area_ha, data_plantio, volume_estimado, colheita_estimada=None):
    if area_ha <= 0 or volume_estimado < 0:
        raise ValueError("Área deve ser maior que zero e volume não pode ser negativo")
    with conn() as c:
        ciclo = c.execute("SELECT ciclo_medio_dias FROM cultura WHERE id=%s", (cultura_id,)).fetchone()["ciclo_medio_dias"]
        est = colheita_estimada or data_estimada(data_plantio, ciclo)
        return c.execute(
            "INSERT INTO plantio(produtor_id,cultura_id,area_ha,data_plantio,data_colheita_estimada,volume_estimado)"
            " VALUES(%s,%s,%s,%s,%s,%s) RETURNING id, data_colheita_estimada",
            (produtor_id, cultura_id, area_ha, data_plantio, est, volume_estimado)).fetchone()

def listar_plantios(produtor_id):
    with conn() as c:
        return c.execute("SELECT p.*, c.nome AS cultura FROM plantio p JOIN cultura c ON c.id=p.cultura_id"
                         " WHERE produtor_id=%s ORDER BY data_plantio DESC", (produtor_id,)).fetchall()

def registrar_colheita(produtor_id, plantio_id, volume_real, data_colheita):
    if volume_real < 0:
        raise ValueError("Volume não pode ser negativo")
    with conn() as c:
        p = c.execute("SELECT c.unidade_padrao u FROM plantio p JOIN cultura c ON c.id=p.cultura_id"
                      " WHERE p.id=%s AND p.produtor_id=%s", (plantio_id, produtor_id)).fetchone()
        if not p:
            raise PermissionError("Plantio não pertence ao produtor")
        c.execute("UPDATE plantio SET status='colhido' WHERE id=%s", (plantio_id,))
        return c.execute("INSERT INTO colheita(plantio_id,data_colheita,volume_real,unidade) VALUES(%s,%s,%s,%s) RETURNING id",
                         (plantio_id, data_colheita, volume_real, p["u"])).fetchone()["id"]

def listar_colheitas(produtor_id):
    with conn() as c:
        return c.execute("SELECT h.*, cu.nome AS cultura FROM colheita h JOIN plantio p ON p.id=h.plantio_id"
                         " JOIN cultura cu ON cu.id=p.cultura_id WHERE p.produtor_id=%s ORDER BY h.data_colheita DESC",
                         (produtor_id,)).fetchall()
