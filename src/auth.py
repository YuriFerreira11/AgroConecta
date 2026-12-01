import bcrypt
from db import conn

def hash_senha(s: str) -> str:
    return bcrypt.hashpw(s.encode(), bcrypt.gensalt()).decode()

def confere_senha(s: str, h: str) -> bool:
    return bcrypt.checkpw(s.encode(), h.encode())

def cadastrar(nome, email, senha, perfil, telefone="", propriedade="", municipio="", uf=""):
    if perfil not in ("produtor", "comprador"):
        raise ValueError("Perfil inválido")
    if len(senha) < 6:
        raise ValueError("Senha deve ter ao menos 6 caracteres")
    with conn() as c:
        uid = c.execute(
            "INSERT INTO usuario(nome,email,senha_hash,perfil,telefone) VALUES(%s,%s,%s,%s,%s) RETURNING id",
            (nome, email.strip().lower(), hash_senha(senha), perfil, telefone)).fetchone()["id"]
        if perfil == "produtor":
            c.execute("INSERT INTO produtor(usuario_id,nome_propriedade,municipio,uf) VALUES(%s,%s,%s,%s)",
                      (uid, propriedade, municipio, uf.upper()[:2]))
    return uid

def login(email, senha):
    with conn() as c:
        u = c.execute("SELECT id,nome,perfil,senha_hash FROM usuario WHERE email=%s AND ativo",
                      (email.strip().lower(),)).fetchone()
    if not u or not confere_senha(senha, u["senha_hash"]):
        raise PermissionError("E-mail ou senha incorretos")
    u.pop("senha_hash")
    return u
