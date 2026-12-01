import os
from datetime import date
import flet as ft
import auth, producao, catalogo, reservas, previsao

def main(page: ft.Page):
    page.title = "AgroConecta Local"; page.padding = 20; page.scroll = ft.ScrollMode.AUTO

    def msg(t): page.open(ft.SnackBar(ft.Text(t, size=18)))
    def tf(label, **k): return ft.TextField(label=label, text_size=18, **k)
    def btn(t, f): return ft.ElevatedButton(t, on_click=f, height=56, style=ft.ButtonStyle(text_style=ft.TextStyle(size=18)))
    def guard(fn):  # mostra erros de forma amigável
        def w(e=None):
            try: fn()
            except Exception as ex: msg(str(ex) or "Erro inesperado")
        return w
    def show(*ctrls): page.clean(); page.add(*ctrls); page.update()

    # ---------- login / cadastro ----------
    def tela_login(_=None):
        email, senha = tf("E-mail"), tf("Senha", password=True, can_reveal_password=True)
        def entrar(): tela_home(auth.login(email.value, senha.value))
        show(ft.Text("🌱 AgroConecta Local", size=32, weight="bold"), email, senha,
             btn("Entrar", guard(entrar)), ft.TextButton("Criar conta", on_click=tela_cadastro))

    def tela_cadastro(_=None):
        nome, email, tel = tf("Nome"), tf("E-mail"), tf("Telefone")
        senha = tf("Senha (mín. 6)", password=True)
        perfil = ft.Dropdown(label="Sou", value="produtor", text_size=18,
                             options=[ft.dropdown.Option("produtor", "Produtor"), ft.dropdown.Option("comprador", "Comprador")])
        prop, mun, uf = tf("Nome da propriedade"), tf("Município"), tf("UF", max_length=2)
        def salvar():
            auth.cadastrar(nome.value, email.value, senha.value, perfil.value, tel.value, prop.value, mun.value, uf.value)
            msg("Conta criada! Faça login."); tela_login()
        show(ft.Text("Criar conta", size=28, weight="bold"), perfil, nome, email, tel, senha, prop, mun, uf,
             btn("Cadastrar", guard(salvar)), ft.TextButton("Voltar", on_click=tela_login))

    # ---------- abas ----------
    def aba_plantio(u):
        cult = producao.culturas()
        dd = ft.Dropdown(label="Cultura", text_size=18, options=[ft.dropdown.Option(str(c["id"]), c["nome"]) for c in cult])
        area, dt, vol = tf("Área (ha)"), tf("Data do plantio (AAAA-MM-DD)", value=str(date.today())), tf("Volume estimado")
        lst = ft.Column()
        def refresh():
            lst.controls = [ft.ListTile(title=ft.Text(f'{p["cultura"]} · {p["area_ha"]} ha · {p["status"]}', size=18),
                            subtitle=ft.Text(f'Colheita estimada: {p["data_colheita_estimada"]} · {p["volume_estimado"]}')) for p in producao.listar_plantios(u["id"])]
            page.update()
        def salvar():
            r = producao.registrar_plantio(u["id"], int(dd.value), float(area.value.replace(",", ".")),
                                           date.fromisoformat(dt.value), float(vol.value.replace(",", ".")))
            msg(f'Plantio salvo. Colheita estimada: {r["data_colheita_estimada"]}'); refresh()
        refresh()
        return ft.Column([dd, area, dt, vol, btn("Registrar plantio", guard(salvar)), lst])

    def aba_colheita(u):
        pl, vol = ft.Dropdown(label="Plantio", text_size=18), tf("Volume colhido")
        co, preco, qtd, loc = ft.Dropdown(label="Colheita a vender", text_size=18), tf("Preço por unidade/kg"), tf("Quantidade à venda"), tf("Local de retirada")
        def refresh():
            pl.options = [ft.dropdown.Option(str(p["id"]), f'{p["cultura"]} ({p["data_plantio"]})') for p in producao.listar_plantios(u["id"]) if p["status"] == "ativo"]
            co.options = [ft.dropdown.Option(str(h["id"]), f'{h["cultura"]} · {h["volume_real"]} {h["unidade"]}') for h in producao.listar_colheitas(u["id"])]
            page.update()
        def colher():
            producao.registrar_colheita(u["id"], int(pl.value), float(vol.value.replace(",", ".")), date.today()); msg("Colheita registrada"); refresh()
        def publicar():
            catalogo.publicar(u["id"], int(co.value), float(preco.value.replace(",", ".")), float(qtd.value.replace(",", ".")), loc.value); msg("Publicado na vitrine!")
        refresh()
        return ft.Column([ft.Text("Registrar colheita", size=22), pl, vol, btn("Salvar colheita", guard(colher)),
                          ft.Divider(), ft.Text("Publicar na vitrine", size=22), co, preco, qtd, loc, btn("Publicar", guard(publicar))])

    def aba_painel(_u):
        mes = tf("Mês (AAAA-MM)", value=date.today().strftime("%Y-%m")); out = ft.Column()
        def consultar():
            rows = previsao.por_mes(mes.value)
            out.controls = [ft.ListTile(title=ft.Text(r["cultura"], size=18), trailing=ft.Text(f'{r["volume_total"]} {r["unidade"]}', size=18, weight="bold")) for r in rows] \
                or [ft.Text("Sem estimativas para este mês.", size=18)]
            page.update()
        return ft.Column([mes, btn("Ver previsão regional", guard(consultar)), out])

    def aba_vitrine(u):
        lst = ft.Column()
        def refresh():
            cards = []
            for o in catalogo.vitrine():
                q = tf("Qtd", width=110)
                def reservar(_, oid=o["id"], q=q):
                    try: reservas.reservar(oid, u["id"], float(q.value.replace(",", "."))); msg("Reserva feita!"); refresh()
                    except Exception as ex: msg(str(ex))
                cards.append(ft.Card(ft.Container(ft.Column([
                    ft.Text(f'{o["produto"]} · R$ {o["preco_unitario"]}/{o["unidade"]}', size=20, weight="bold"),
                    ft.Text(f'{o["produtor"]} ({o["municipio"]}) · retirada: {o["local_retirada"]} · disp.: {o["quantidade_disponivel"]}', size=16),
                    ft.Row([q, btn("Reservar", reservar)])]), padding=12)))
            lst.controls = cards or [ft.Text("Nenhum produto disponível.", size=18)]; page.update()
        refresh(); return lst

    def aba_reservas(u):
        lst = ft.Column(); prod = u["perfil"] == "produtor"
        def refresh():
            rows = reservas.do_produtor(u["id"]) if prod else reservas.do_comprador(u["id"]); items = []
            for r in rows:
                def mudar(novo, rid=r["id"]):
                    def f(_):
                        try: reservas.atualizar_status(rid, novo, u["id"]); refresh()
                        except Exception as ex: msg(str(ex))
                    return f
                who = r["comprador"] if prod else f'{r["produtor"]} · tel: {r.get("telefone_produtor") or "—"}'
                acoes = []
                if r["status"] == "pendente":
                    if prod: acoes.append(btn("Concluir", mudar("concluido")))
                    acoes.append(btn("Cancelar", mudar("cancelado")))
                items.append(ft.Card(ft.Container(ft.Column([
                    ft.Text(f'{r["produto"]} · {r["quantidade"]} {r["unidade"]} · {r["status"].upper()}', size=18, weight="bold"),
                    ft.Text(who, size=16), ft.Row(acoes)]), padding=12)))
            lst.controls = items or [ft.Text("Nenhuma reserva.", size=18)]; page.update()
        refresh(); return lst

    def tela_home(u):
        abas = {"produtor": [("Plantio", aba_plantio), ("Colheita", aba_colheita), ("Painel", aba_painel), ("Reservas", aba_reservas)],
                "comprador": [("Vitrine", aba_vitrine), ("Minhas reservas", aba_reservas)],
                "gestor": [("Painel", aba_painel)]}[u["perfil"]]
        show(ft.Row([ft.Text(f'Olá, {u["nome"]}', size=24, weight="bold"), ft.TextButton("Sair", on_click=tela_login)], alignment="spaceBetween"),
             ft.Tabs(tabs=[ft.Tab(text=n, content=ft.Container(f(u), padding=10)) for n, f in abas], height=900))
    tela_login()

if __name__ == "__main__":
    if os.getenv("WEB"):
        ft.app(target=main, view=ft.AppView.WEB_BROWSER, port=8550, host="0.0.0.0")
    else:
        ft.app(target=main)
