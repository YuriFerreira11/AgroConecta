import os
from datetime import date
import flet as ft
import auth, producao, catalogo, reservas, previsao

VERDE, FUNDO = ft.Colors.GREEN_700, "#F3F7F0"
COLS = {"xs": 12, "md": 9, "lg": 6}
EMOJI = {"alface": "🥬", "tomate": "🍅", "couve": "🥬", "cenoura": "🥕", "milho verde": "🌽",
         "quiabo": "🌿", "mandioca": "🍠", "banana": "🍌"}
STATUS = {"pendente": ("Pendente", ft.Colors.ORANGE_800), "concluido": ("Concluído", ft.Colors.GREEN_800),
          "cancelado": ("Cancelado", ft.Colors.RED_700), "ativo": ("Em andamento", ft.Colors.BLUE_700),
          "colhido": ("Colhido", ft.Colors.GREEN_800), "perdido": ("Perdido", ft.Colors.RED_700)}

def emoji(nome): return EMOJI.get(nome.lower(), "🌱")
def fmt(x): return f"{x:g}"
def money(x): return f"R$ {x:.2f}".replace(".", ",")
def num(s): return float(str(s).strip().replace(",", "."))
def shift(ym, d):
    a, m = map(int, ym.split("-")); m += d
    a += (m - 1) // 12; m = (m - 1) % 12 + 1
    return f"{a:04d}-{m:02d}"

def badge(status):
    txt, cor = STATUS[status]
    return ft.Container(ft.Text(txt, size=13, weight="bold", color=cor), padding=ft.padding.symmetric(4, 10),
                        border_radius=20, bgcolor=ft.Colors.with_opacity(0.13, cor))

def titulo(t, sub=None):
    return ft.Column([ft.Text(t, size=24, weight="bold", color=ft.Colors.GREEN_900)] +
                     ([ft.Text(sub, size=15, color=ft.Colors.BLUE_GREY_600)] if sub else []), spacing=2)

def card(*ctrls):
    return ft.Card(ft.Container(ft.Column(list(ctrls), spacing=10), padding=16), elevation=1,
                   color=ft.Colors.WHITE, surface_tint_color=ft.Colors.WHITE)

def vazio(icone, texto):
    return ft.Container(ft.Column([ft.Icon(icone, size=48, color=ft.Colors.BLUE_GREY_200),
                        ft.Text(texto, size=16, color=ft.Colors.BLUE_GREY_500, text_align="center")],
                        horizontal_alignment="center"), padding=30, alignment=ft.alignment.center)

def field(label, icon=None, **k):
    return ft.TextField(label=label, prefix_icon=icon, text_size=17, filled=True, border_radius=12,
                        border_color=ft.Colors.TRANSPARENT, bgcolor=ft.Colors.GREEN_50, **k)

def combo(label, icon=None, **k):
    return ft.Dropdown(label=label, leading_icon=icon, text_size=17, filled=True, border_radius=12,
                       border_color=ft.Colors.TRANSPARENT, bgcolor=ft.Colors.GREEN_50, **k)

def btn(texto, on_click, icon=None, cor=None, **k):
    return ft.FilledButton(texto, icon=icon, on_click=on_click, height=52,
                           style=ft.ButtonStyle(bgcolor=cor or VERDE, shape=ft.RoundedRectangleBorder(radius=12),
                                                text_style=ft.TextStyle(size=17, weight="bold")), **k)

def main(page: ft.Page):
    page.title = "AgroConecta Local"; page.bgcolor = FUNDO; page.padding = 16
    page.theme_mode = ft.ThemeMode.LIGHT; page.scroll = ft.ScrollMode.AUTO
    page.theme = ft.Theme(color_scheme_seed=VERDE, use_material3=True)

    def msg(t, ok=False):
        page.open(ft.SnackBar(ft.Text(t, size=16, color=ft.Colors.WHITE), bgcolor=VERDE if ok else ft.Colors.RED_700))
    def guard(fn):
        def w(e=None):
            try: fn()
            except Exception as ex: msg(str(ex) or "Algo deu errado. Confira os campos.")
        return w
    def show(*ctrls):
        page.appbar = None; page.navigation_bar = None; page.clean()
        page.add(ft.ResponsiveRow([ft.Column(list(ctrls), col=COLS, spacing=14)], alignment=ft.MainAxisAlignment.CENTER)); page.update()

    # ---------------- login / cadastro ----------------
    def tela_login(_=None):
        email, senha = field("E-mail", ft.Icons.EMAIL), field("Senha", ft.Icons.LOCK, password=True, can_reveal_password=True)
        def entrar(): tela_home(auth.login(email.value, senha.value))
        senha.on_submit = guard(entrar)
        show(ft.Container(height=30),
             ft.Column([ft.Text("🌱", size=64), ft.Text("AgroConecta Local", size=32, weight="bold", color=ft.Colors.GREEN_900),
                        ft.Text("Da roça direto para a feira", size=16, color=ft.Colors.BLUE_GREY_600)], horizontal_alignment="center", spacing=2),
             ft.Container(height=10), card(email, senha, btn("Entrar", guard(entrar), ft.Icons.LOGIN)),
             ft.TextButton("Ainda não tenho conta · Criar conta", on_click=tela_cadastro))

    def tela_cadastro(_=None):
        perfil = ft.SegmentedButton(selected={"produtor"}, allow_multiple_selection=False, show_selected_icon=False,
                    segments=[ft.Segment("produtor", label=ft.Text("🧑‍🌾 Produtor")), ft.Segment("comprador", label=ft.Text("🛒 Comprador"))])
        nome, email, tel = field("Nome", ft.Icons.PERSON), field("E-mail", ft.Icons.EMAIL), field("Telefone", ft.Icons.PHONE)
        senha = field("Senha (mínimo 6)", ft.Icons.LOCK, password=True, can_reveal_password=True)
        prop, mun, uf = field("Nome da propriedade", ft.Icons.HOME_WORK), field("Município", ft.Icons.LOCATION_ON, expand=True), field("UF", max_length=2, width=90)
        extra = ft.Column([prop, ft.Row([mun, uf])], spacing=10)
        def trocar(e): extra.visible = "produtor" in perfil.selected; page.update()
        perfil.on_change = trocar
        def salvar():
            p = next(iter(perfil.selected))
            auth.cadastrar(nome.value, email.value, senha.value, p, tel.value, prop.value, mun.value, uf.value)
            msg("Conta criada! Agora é só entrar.", True); tela_login()
        show(ft.TextButton("← Voltar", on_click=tela_login), titulo("Criar conta", "Leva menos de 1 minuto"),
             card(ft.Text("Eu sou", size=15, weight="bold"), perfil, nome, email, tel, senha, extra, btn("Cadastrar", guard(salvar), ft.Icons.CHECK_CIRCLE)))

    # ---------------- abas ----------------
    def aba_plantio(u):
        cult = {str(c["id"]): c for c in producao.culturas()}
        dd = combo("Cultura", ft.Icons.GRASS, options=[ft.dropdown.Option(k, f'{emoji(c["nome"])} {c["nome"]}') for k, c in cult.items()])
        area, vol = field("Área (hectares)", ft.Icons.LANDSCAPE, keyboard_type="number"), field("Volume esperado (kg ou unidades)", ft.Icons.SCALE, keyboard_type="number")
        dt = field("Data do plantio (AAAA-MM-DD)", ft.Icons.CALENDAR_MONTH, value=str(date.today()))
        est = ft.Text("", size=15, color=ft.Colors.GREEN_800, weight="bold")
        lst = ft.Column(spacing=8)
        def calc(e=None):
            try: est.value = "📅 Colheita estimada: " + producao.data_estimada(date.fromisoformat(dt.value), cult[dd.value]["ciclo_medio_dias"]).strftime("%d/%m/%Y")
            except Exception: est.value = ""
            page.update()
        dd.on_change = calc; dt.on_change = calc
        def refresh(upd=True):
            ps = producao.listar_plantios(u["id"])
            lst.controls = [card(ft.Row([ft.Text(f'{emoji(p["cultura"])} {p["cultura"]}', size=19, weight="bold"), badge(p["status"])], alignment="spaceBetween"),
                                 ft.Text(f'{fmt(p["area_ha"])} ha · {fmt(p["volume_estimado"])} esperados', size=15),
                                 ft.Text(f'Plantado em {p["data_plantio"]:%d/%m/%Y} · colheita ≈ {p["data_colheita_estimada"]:%d/%m/%Y}', size=14, color=ft.Colors.BLUE_GREY_600))
                            for p in ps] or [vazio(ft.Icons.GRASS, "Nenhum plantio ainda.\nRegistre o primeiro acima!")]
            if upd: page.update()
        def salvar():
            if not dd.value: raise ValueError("Escolha a cultura")
            r = producao.registrar_plantio(u["id"], int(dd.value), num(area.value), date.fromisoformat(dt.value), num(vol.value))
            msg(f'Plantio salvo! Colheita estimada: {r["data_colheita_estimada"]:%d/%m/%Y}', True)
            area.value = vol.value = ""; dd.value = None; est.value = ""; refresh()
        refresh(False)
        return ft.Column([titulo("Meus plantios", "Registre o que você plantou"),
                          card(dd, area, vol, dt, est, btn("Registrar plantio", guard(salvar), ft.Icons.ADD_CIRCLE)),
                          ft.Text("Histórico", size=18, weight="bold"), lst], spacing=14)

    def aba_colheita(u):
        pl, vol = combo("Qual plantio?", ft.Icons.GRASS), field("Quanto colheu? (kg ou unidades)", ft.Icons.SCALE, keyboard_type="number")
        co = combo("Qual colheita vender?", ft.Icons.INVENTORY_2)
        preco, qtd, loc = field("Preço por kg/unidade (R$)", ft.Icons.ATTACH_MONEY, keyboard_type="number"), field("Quantidade à venda", ft.Icons.SCALE, keyboard_type="number"), field("Local de retirada (ex.: Feira da Praça)", ft.Icons.PLACE)
        aviso = ft.Text("", size=15, color=ft.Colors.ORANGE_800)
        def carregar():
            ps = [p for p in producao.listar_plantios(u["id"]) if p["status"] == "ativo"]
            pl.options = [ft.dropdown.Option(str(p["id"]), f'{emoji(p["cultura"])} {p["cultura"]} · plantado {p["data_plantio"]:%d/%m}') for p in ps]
            hs = producao.listar_colheitas(u["id"])
            co.options = [ft.dropdown.Option(str(h["id"]), f'{emoji(h["cultura"])} {h["cultura"]} · {fmt(h["volume_real"])} {h["unidade"]}') for h in hs]
            aviso.value = "" if ps else "Você não tem plantio em andamento. Registre um na aba Plantio."
        def colher():
            if not pl.value: raise ValueError("Escolha o plantio")
            producao.registrar_colheita(u["id"], int(pl.value), num(vol.value), date.today())
            msg("Colheita registrada! Agora você pode vender abaixo.", True); vol.value = ""; pl.value = None; carregar(); page.update()
        def publicar():
            if not co.value: raise ValueError("Escolha a colheita")
            catalogo.publicar(u["id"], int(co.value), num(preco.value), num(qtd.value), loc.value)
            msg("Publicado na vitrine! 🎉", True); preco.value = qtd.value = ""; co.value = None; page.update()
        carregar()
        return ft.Column([titulo("Colheita e venda", "Registre o que colheu e coloque na vitrine"),
                          card(ft.Text("1 · Registrar colheita", size=18, weight="bold"), aviso, pl, vol, btn("Salvar colheita", guard(colher), ft.Icons.CHECK_CIRCLE)),
                          card(ft.Text("2 · Vender na vitrine", size=18, weight="bold"), co, preco, qtd, loc, btn("Publicar na vitrine", guard(publicar), ft.Icons.SELL, ft.Colors.ORANGE_800))], spacing=14)

    def aba_painel(_u):
        mes = ft.Text(date.today().strftime("%Y-%m"), size=22, weight="bold"); out = ft.Column(spacing=8)
        def consultar(upd=True):
            rows = previsao.por_mes(mes.value); mx = max([float(r["volume_total"]) for r in rows] or [1]) or 1
            out.controls = [card(ft.Row([ft.Text(f'{emoji(r["cultura"])} {r["cultura"]}', size=18, weight="bold"),
                                         ft.Text(f'{fmt(r["volume_total"])} {r["unidade"]}', size=18, weight="bold", color=VERDE)], alignment="spaceBetween"),
                                 ft.ProgressBar(value=float(r["volume_total"]) / mx, color=VERDE, bgcolor=ft.Colors.GREEN_50, height=10, border_radius=8))
                            for r in rows] or [vazio(ft.Icons.BAR_CHART, "Sem colheitas previstas neste mês.")]
            if upd: page.update()
        def mover(d): return lambda e: (setattr(mes, "value", shift(mes.value, d)), guard(consultar)())
        consultar(False)
        return ft.Column([titulo("Previsão da região", "Quanto vai ser colhido, por cultura. Muito volume = preço pode cair."),
                          card(ft.Row([ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=mover(-1), icon_size=32), mes,
                                       ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=mover(1), icon_size=32)], alignment="spaceBetween")), out], spacing=14)

    def aba_vitrine(u):
        lst = ft.Column(spacing=8)
        def refresh(upd=True):
            cards = []
            for o in catalogo.vitrine():
                q = field("Quantidade", width=150, keyboard_type="number")
                def reservar(_, oid=o["id"], q=q):
                    try: reservas.reservar(oid, u["id"], num(q.value)); msg("Reserva feita! Veja em Minhas reservas.", True); refresh()
                    except Exception as ex: msg(str(ex) or "Confira a quantidade")
                cards.append(card(ft.Row([ft.Text(f'{emoji(o["produto"])} {o["produto"]}', size=20, weight="bold"),
                                          ft.Text(f'{money(o["preco_unitario"])}/{o["unidade"]}', size=20, weight="bold", color=VERDE)], alignment="spaceBetween"),
                                  ft.Text(f'🧑‍🌾 {o["produtor"]} · {o["municipio"]}', size=15), ft.Text(f'📍 {o["local_retirada"]}', size=15),
                                  ft.Text(f'Disponível: {fmt(o["quantidade_disponivel"])} {o["unidade"]}', size=15, color=ft.Colors.BLUE_GREY_600),
                                  ft.Row([q, btn("Reservar", reservar, ft.Icons.SHOPPING_BASKET)], alignment="spaceBetween")))
            lst.controls = cards or [vazio(ft.Icons.STOREFRONT, "Nenhum produto na vitrine agora.\nVolte mais tarde!")]
            if upd: page.update()
        refresh(False)
        return ft.Column([titulo("Vitrine", "Produtos frescos direto do produtor"), lst], spacing=14)

    def aba_reservas(u):
        lst = ft.Column(spacing=8); prod = u["perfil"] == "produtor"
        def refresh(upd=True):
            items = []
            for r in (reservas.do_produtor(u["id"]) if prod else reservas.do_comprador(u["id"])):
                def mudar(novo, rid=r["id"]):
                    def f(_):
                        try: reservas.atualizar_status(rid, novo, u["id"]); msg("Reserva atualizada", True); refresh()
                        except Exception as ex: msg(str(ex))
                    return f
                quem = f'🛒 {r["comprador"]}' if prod else f'🧑‍🌾 {r["produtor"]} · 📞 {r.get("telefone_produtor") or "—"}'
                acoes = []
                if r["status"] == "pendente":
                    if prod: acoes.append(btn("Concluir", mudar("concluido"), ft.Icons.CHECK_CIRCLE))
                    acoes.append(btn("Cancelar", mudar("cancelado"), ft.Icons.CANCEL, ft.Colors.RED_700))
                items.append(card(ft.Row([ft.Text(f'{emoji(r["produto"])} {r["produto"]} · {fmt(r["quantidade"])} {r["unidade"]}', size=18, weight="bold"), badge(r["status"])], alignment="spaceBetween"),
                                  ft.Text(quem, size=15), ft.Row(acoes, wrap=True)))
            lst.controls = items or [vazio(ft.Icons.RECEIPT_LONG, "Nenhuma reserva por enquanto.")]
            if upd: page.update()
        refresh(False)
        return ft.Column([titulo("Reservas"), lst], spacing=14)

    def tela_home(u):
        P, C = ft.Icons, None
        abas = {"produtor": [("Plantio", P.GRASS, aba_plantio), ("Colheita", P.INVENTORY_2, aba_colheita), ("Painel", P.BAR_CHART, aba_painel), ("Reservas", P.RECEIPT_LONG, aba_reservas)],
                "comprador": [("Vitrine", P.STOREFRONT, aba_vitrine), ("Reservas", P.RECEIPT_LONG, aba_reservas)],
                "gestor": [("Painel", P.BAR_CHART, aba_painel)]}[u["perfil"]]
        body = ft.Container(padding=ft.padding.only(bottom=24))
        def ir(i):
            try: body.content = abas[i][2](u)
            except Exception as ex: body.content = vazio(ft.Icons.INFO_OUTLINE, f"Não foi possível carregar.\n{ex}")
            page.update()
        def sair(_): tela_login()
        page.clean()
        page.appbar = ft.AppBar(title=ft.Text("🌱 AgroConecta", weight="bold", color=ft.Colors.WHITE), center_title=False, bgcolor=VERDE,
                                actions=[ft.Text(u["nome"].split()[0], color=ft.Colors.WHITE, size=16), ft.IconButton(ft.Icons.LOGOUT, icon_color=ft.Colors.WHITE, tooltip="Sair", on_click=sair)])
        page.navigation_bar = ft.NavigationBar(destinations=[ft.NavigationBarDestination(icon=ic, label=lb) for lb, ic, _ in abas],
                                               on_change=lambda e: ir(e.control.selected_index), bgcolor=ft.Colors.WHITE) if len(abas) > 1 else None
        page.add(ft.ResponsiveRow([ft.Column([body], col=COLS)], alignment=ft.MainAxisAlignment.CENTER)); ir(0)
    tela_login()

if __name__ == "__main__":
    if os.getenv("WEB"):
        ft.app(target=main, view=ft.AppView.WEB_BROWSER, port=8550, host="0.0.0.0")
    else:
        ft.app(target=main)
