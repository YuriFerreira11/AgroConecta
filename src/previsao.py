from db import conn

def por_mes(ano_mes: str):
    """ano_mes no formato AAAA-MM. Somente dados agregados."""
    with conn() as c:
        return c.execute("SELECT cultura, unidade, volume_total FROM vw_previsao_regional"
                         " WHERE to_char(mes,'YYYY-MM')=%s ORDER BY volume_total DESC", (ano_mes,)).fetchall()
