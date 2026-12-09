"""
Gera a planilha de fechamento das leituras de energia.

Fonte: dados/historico.json
Saída: planilha/Leituras_Energia.xlsx

Uso: python tools/gerar_planilha.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "dados" / "historico.json"
SAIDA = RAIZ / "planilha" / "Leituras_Energia.xlsx"

MESES_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

INK = "16150F"
INK_SUAVE = "55524A"
LINHA = "E2DED2"
ZEBRA = "FAF8F3"
DESTAQUE = "E8F0EA"
VERMELHO = "A3271A"
AMBAR = "FDF3D7"

MOEDA = 'R$ #,##0.00'
NUMERO = "#,##0"

fina = Side(style="thin", color=LINHA)
BORDA = Border(left=fina, right=fina, top=fina, bottom=fina)


def nome_mes(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES_PT[int(mes) - 1].capitalize()} de {ano}"


def nome_curto(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES_PT[int(mes) - 1][:3]}/{ano}"


def chave_de(d: date) -> str:
    return d.strftime("%Y-%m")


def somar_mes(chave: str, delta: int) -> str:
    ano, mes = map(int, chave.split("-"))
    total = ano * 12 + (mes - 1) + delta
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def titulo(ws, texto: str, subtitulo: str):
    ws["A1"] = texto
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=INK)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 26

    ws["A2"] = subtitulo
    ws["A2"].font = Font(name="Calibri", size=10, color=INK_SUAVE)
    ws.row_dimensions[2].height = 16


def cabecalho(ws, linha: int, colunas: list[tuple[str, int, str]]):
    for i, (texto, largura, alinhamento) in enumerate(colunas, start=1):
        c = ws.cell(row=linha, column=i, value=texto)
        c.font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=INK)
        c.alignment = Alignment(horizontal=alinhamento, vertical="center")
        c.border = BORDA
        ws.column_dimensions[get_column_letter(i)].width = largura
    ws.row_dimensions[linha].height = 24


def main() -> None:
    dados = json.loads(ENTRADA.read_text(encoding="utf-8"))

    tarifa = float(dados.get("tarifa", 0.95))
    aptos: list[int] = dados["apartamentos"]
    seriais: dict[str, str] = dados.get("seriais", {})
    meses: dict[str, dict[str, int]] = dados["meses"]

    chaves = sorted(meses.keys())
    if not chaves:
        raise SystemExit("Sem dados em dados/historico.json")

    ultimo = chaves[-1]
    hoje = chave_de(date.today())

    # meses em aberto: do mês seguinte ao último lançado até o mês corrente
    abertos: list[str] = []
    m = somar_mes(ultimo, 1)
    while m <= hoje:
        abertos.append(m)
        m = somar_mes(m, 1)
    if ultimo == hoje:
        abertos = []

    # meses sem dado dentro do período já coberto
    lacunas: list[str] = []
    m = somar_mes(chaves[0], 1)
    while m < ultimo:
        if m not in meses:
            lacunas.append(m)
        m = somar_mes(m, 1)

    todos = chaves + abertos

    def anterior_de(chave: str, apto: int):
        """Última leitura conhecida antes do mês informado."""
        m = somar_mes(chave, -1)
        while m >= chaves[0]:
            v = meses.get(m, {}).get(str(apto))
            if v is not None:
                return v
            m = somar_mes(m, -1)
        return None

    def base_de(chave: str):
        """Mês usado como base de comparação (o último com leitura antes de chave)."""
        m = somar_mes(chave, -1)
        while m >= chaves[0]:
            if meses.get(m):
                return m
            m = somar_mes(m, -1)
        return None

    wb = Workbook()

    # ============================================================
    # Resumo
    # ============================================================
    ws = wb.active
    ws.title = "Resumo"
    ws.sheet_view.showGridLines = False

    titulo(
        ws,
        "Leituras de Energia — fechamento por mês",
        f"Tarifa R$ {tarifa:.2f}/kWh  ·  consumo = leitura atual − leitura anterior  ·  "
        f"gerado em {date.today().strftime('%d/%m/%Y')}",
    )

    linha = 4
    cabecalho(ws, linha, [
        ("Mês", 24, "left"),
        ("Aptos", 9, "center"),
        ("Consumo (kWh)", 15, "right"),
        ("Valor (R$)", 15, "right"),
        ("Situação", 46, "left"),
    ])

    linha += 1
    total_kwh = 0
    total_reais = 0.0

    for i, chave in enumerate(todos):
        leituras = meses.get(chave, {})
        n = len(leituras)

        kwh = 0
        reais = 0.0
        contados = 0
        for a in aptos:
            atual = leituras.get(str(a))
            anterior = anterior_de(chave, a)
            if atual is not None and anterior is not None:
                consumo = atual - anterior
                kwh += consumo
                reais += consumo * tarifa
                contados += 1

        if n == 0:
            situacao = "Em aberto — nenhuma leitura lançada ainda"
            nivel = AMBAR
        elif contados == 0:
            situacao = "Primeira leitura registrada (sem base anterior)"
            nivel = None
        elif n < len(aptos):
            situacao = f"Parcial — faltam {len(aptos) - n} apartamento(s)"
            nivel = AMBAR
        else:
            situacao = "Fechado"
            nivel = None

        base = base_de(chave)
        if contados and base and base != somar_mes(chave, -1):
            meses_de_gap = 0
            m = somar_mes(chave, -1)
            while m > base:
                meses_de_gap += 1
                m = somar_mes(m, -1)
            situacao += f" · acumula {meses_de_gap + 1} meses desde {nome_curto(base)}"

        valores = [
            nome_mes(chave),
            n if n else "—",
            kwh if contados else "—",
            reais if contados else "—",
            situacao,
        ]

        for col, v in enumerate(valores, start=1):
            c = ws.cell(row=linha, column=col, value=v)
            c.border = BORDA
            c.font = Font(name="Calibri", size=10, color=INK)
            c.alignment = Alignment(
                horizontal=["left", "center", "right", "right", "left"][col - 1],
                vertical="center",
            )
            if i % 2 == 1 and not nivel:
                c.fill = PatternFill("solid", fgColor=ZEBRA)
            if nivel and col == 5:
                c.fill = PatternFill("solid", fgColor=nivel)

        ws.cell(row=linha, column=3).number_format = NUMERO
        ws.cell(row=linha, column=4).number_format = MOEDA
        ws.row_dimensions[linha].height = 20

        total_kwh += kwh if contados else 0
        total_reais += reais if contados else 0
        linha += 1

    # total
    ws.cell(row=linha, column=1, value="TOTAL no período")
    ws.cell(row=linha, column=3, value=total_kwh)
    ws.cell(row=linha, column=4, value=total_reais)
    for col in range(1, 6):
        c = ws.cell(row=linha, column=col)
        c.font = Font(name="Calibri", size=11, bold=True, color=INK)
        c.fill = PatternFill("solid", fgColor=DESTAQUE)
        c.border = BORDA
        c.alignment = Alignment(horizontal="left" if col == 1 else "right",
                                vertical="center")
    ws.cell(row=linha, column=3).number_format = NUMERO
    ws.cell(row=linha, column=4).number_format = MOEDA
    ws.row_dimensions[linha].height = 24

    linha += 2
    notas = [
        f"Período coberto: {nome_mes(chaves[0])} a {nome_mes(todos[-1])}.",
        f"Meses com leitura lançada: {len(chaves)}.",
    ]
    if lacunas:
        notas.append("Meses sem nenhuma leitura no arquivo: " +
                     ", ".join(nome_mes(x) for x in lacunas) + ".")
    if abertos:
        notas.append("Meses aguardando leitura: " +
                     ", ".join(nome_mes(x) for x in abertos) + ".")
    notas.append("O consumo de um mês usa sempre a última leitura conhecida anterior, "
                 "então meses sem lançamento acumulam no mês seguinte.")

    for n in notas:
        c = ws.cell(row=linha, column=1, value=n)
        c.font = Font(name="Calibri", size=9, color=INK_SUAVE)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=5)
        ws.row_dimensions[linha].height = 28
        linha += 1

    ws.freeze_panes = "A5"

    # ============================================================
    # Histórico (matriz de leituras)
    # ============================================================
    hw = wb.create_sheet("Histórico")
    hw.sheet_view.showGridLines = False
    titulo(
        hw,
        "Leituras registradas no display, por apartamento",
        "Cada célula é o número lido no medidor. Célula vazia = mês não lançado.",
    )

    linha = 4
    colunas = [("Apto", 7, "center"), ("Serial", 13, "left")]
    for chave in todos:
        colunas.append((nome_curto(chave), 10, "center"))
    cabecalho(hw, linha, colunas)

    linha += 1
    for i, a in enumerate(aptos):
        c = hw.cell(row=linha, column=1, value=a)
        c.alignment = Alignment(horizontal="center")
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)

        s = hw.cell(row=linha, column=2, value=seriais.get(str(a), ""))
        s.font = Font(name="Calibri", size=9, color=INK_SUAVE)

        for j, chave in enumerate(todos, start=3):
            v = meses.get(chave, {}).get(str(a))
            cc = hw.cell(row=linha, column=j, value=v)
            cc.number_format = NUMERO
            cc.alignment = Alignment(horizontal="right")
            if v is None:
                cc.fill = PatternFill(
                    "solid",
                    fgColor="FDF3D7" if chave in abertos else "FBECEB",
                )

        for col in range(1, len(colunas) + 1):
            cc = hw.cell(row=linha, column=col)
            cc.border = BORDA
            if i % 2 == 1 and cc.fill.fgColor.rgb in (None, "00000000"):
                cc.fill = PatternFill("solid", fgColor=ZEBRA)
        hw.row_dimensions[linha].height = 18
        linha += 1

    hw.freeze_panes = "C5"

    # ============================================================
    # Consumo (matriz de kWh)
    # ============================================================
    cw = wb.create_sheet("Consumo")
    cw.sheet_view.showGridLines = False
    titulo(
        cw,
        "Consumo em kWh por apartamento",
        f"consumo = leitura do mês − última leitura conhecida  ·  valor = kWh × R$ {tarifa:.2f}",
    )

    linha = 4
    colunas = [("Apto", 7, "center"), ("Serial", 13, "left")]
    for chave in chaves:
        colunas.append((nome_curto(chave), 10, "center"))
    cabecalho(cw, linha, colunas)

    primeira_linha_dados = 5
    linha += 1
    for i, a in enumerate(aptos):
        c = cw.cell(row=linha, column=1, value=a)
        c.alignment = Alignment(horizontal="center")
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)

        s = cw.cell(row=linha, column=2, value=seriais.get(str(a), ""))
        s.font = Font(name="Calibri", size=9, color=INK_SUAVE)

        for j, chave in enumerate(chaves, start=3):
            atual = meses[chave].get(str(a))
            anterior = anterior_de(chave, a)
            valor = atual - anterior if atual is not None and anterior is not None else None

            cc = cw.cell(row=linha, column=j, value=valor)
            cc.number_format = NUMERO
            cc.alignment = Alignment(horizontal="right")
            if valor is not None and valor < 0:
                cc.font = Font(name="Calibri", size=10, bold=True, color=VERMELHO)
                cc.fill = PatternFill("solid", fgColor="FBECEB")

        for col in range(1, len(colunas) + 1):
            cc = cw.cell(row=linha, column=col)
            cc.border = BORDA
            if i % 2 == 1 and cc.fill.fgColor.rgb in (None, "00000000"):
                cc.fill = PatternFill("solid", fgColor=ZEBRA)
        cw.row_dimensions[linha].height = 18
        linha += 1

    ultima_linha_dados = linha - 1
    cw.cell(row=linha, column=1, value="TOTAL")
    cw.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=2)
    for j in range(3, len(colunas) + 1):
        col = get_column_letter(j)
        cw.cell(row=linha, column=j,
                value=f"=SUM({col}{primeira_linha_dados}:{col}{ultima_linha_dados})"
                ).number_format = NUMERO
    for col in range(1, len(colunas) + 1):
        c = cw.cell(row=linha, column=col)
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)
        c.fill = PatternFill("solid", fgColor=DESTAQUE)
        c.border = BORDA
        c.alignment = Alignment(horizontal="right")
    cw.row_dimensions[linha].height = 22
    cw.freeze_panes = "C5"

    # ============================================================
    # Uma aba por mês
    # ============================================================
    for chave in todos:
        leituras = meses.get(chave, {})

        mw = wb.create_sheet(chave.replace("-", " ")[:31])
        mw.sheet_view.showGridLines = False

        titulo(
            mw,
            f"Leituras — {nome_mes(chave)}",
            f"consumo = leitura atual − leitura anterior  ·  valor = kWh × R$ {tarifa:.2f}",
        )

        linha = 4
        cabecalho(mw, linha, [
            ("Apto", 7, "center"),
            ("Serial", 13, "left"),
            ("Anterior", 11, "right"),
            ("Atual", 11, "right"),
            ("Consumo (kWh)", 14, "right"),
            ("Valor (R$)", 13, "right"),
            ("Situação", 26, "left"),
        ])

        linha += 1
        soma_kwh = 0
        soma_reais = 0.0
        n = 0

        for i, a in enumerate(aptos):
            atual = leituras.get(str(a))
            anterior = anterior_de(chave, a)
            consumo = atual - anterior if atual is not None and anterior is not None else None
            valor = consumo * tarifa if consumo is not None else None

            base = ""
            if anterior is not None:
                mm = somar_mes(chave, -1)
                while mm >= chaves[0] and meses.get(mm, {}).get(str(a)) is None:
                    mm = somar_mes(mm, -1)
                base = f" (base {nome_curto(mm)})" if mm != chave and mm in meses and chave in abertos else ""

            if atual is None:
                situacao = "—"
            elif anterior is None:
                situacao = "Sem base anterior"
            elif consumo is not None and consumo < 0:
                situacao = "Leitura menor que a anterior"
            else:
                situacao = ""

            if chave in abertos:
                situacao = "" if atual is None else situacao

            valores = [a, seriais.get(str(a), ""), anterior, atual, consumo, valor,
                       (situacao + base).strip()]
            for col, v in enumerate(valores, start=1):
                c = mw.cell(row=linha, column=col, value=v)
                c.border = BORDA
                c.font = Font(name="Calibri", size=10, color=INK)
                c.alignment = Alignment(
                    horizontal=["center", "left", "right", "right", "right", "right", "left"][col - 1],
                    vertical="center",
                )
                if i % 2 == 1:
                    c.fill = PatternFill("solid", fgColor=ZEBRA)
                if situacao and col == 7:
                    c.font = Font(name="Calibri", size=10, color=VERMELHO, bold=True)
                    c.fill = PatternFill("solid", fgColor="FBECEB")

            mw.cell(row=linha, column=3).number_format = NUMERO
            mw.cell(row=linha, column=4).number_format = NUMERO
            mw.cell(row=linha, column=5).number_format = NUMERO
            mw.cell(row=linha, column=6).number_format = MOEDA
            mw.row_dimensions[linha].height = 19

            if consumo is not None:
                soma_kwh += consumo
                soma_reais += valor
                n += 1
            linha += 1

        # total
        mw.cell(row=linha, column=1, value=f"TOTAL — {n} de {len(aptos)} apartamentos")
        mw.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=3)
        mw.cell(row=linha, column=4, value=soma_kwh)
        mw.cell(row=linha, column=5, value=soma_reais)
        for col in range(1, 8):
            c = mw.cell(row=linha, column=col)
            c.font = Font(name="Calibri", size=11, bold=True, color=INK)
            c.fill = PatternFill("solid", fgColor=DESTAQUE)
            c.border = BORDA
            c.alignment = Alignment(horizontal="left" if col <= 3 else "right")
        mw.cell(row=linha, column=4).number_format = NUMERO
        mw.cell(row=linha, column=5).number_format = MOEDA
        mw.row_dimensions[linha].height = 24

        linha += 2
        nota = f"Tarifa: R$ {tarifa:.2f}/kWh"
        if chave in abertos:
            nota += "  ·  Mês em aberto: preencha a coluna Atual com as leituras do display."
        mw.cell(row=linha, column=1, value=nota).font = Font(name="Calibri", size=9, color=INK_SUAVE)

        mw.freeze_panes = "A5"

    # ============================================================
    # Apartamentos
    # ============================================================
    aw = wb.create_sheet("Apartamentos")
    aw.sheet_view.showGridLines = False
    titulo(aw, "Apartamentos e medidores",
           "19 unidades. Não existem os apartamentos 15 e 16.")

    cabecalho(aw, 4, [("Apto", 8, "center"), ("Serial", 15, "left"),
                      ("Meses com leitura", 18, "center"), ("Modelo", 28, "left")])

    modelos = {
        4: "Eletra Cronos 6021-NG", 14: "Eletra Cronos 6021-NG",
        18: "Eletra Cronos 6021-NG", 17: "ELO ELO2101A (mecânico)",
        11: "Wasion (medidor de cima)", 12: "Wasion (medidor de baixo)",
    }

    for i, a in enumerate(aptos):
        tem = sum(1 for ch in chaves if meses[ch].get(str(a)) is not None)
        valores = [a, seriais.get(str(a), ""), f"{tem} de {len(chaves)}",
                   modelos.get(a, "Wasion DOW1110LA")]
        for col, v in enumerate(valores, start=1):
            c = aw.cell(row=5 + i, column=col, value=v)
            c.border = BORDA
            c.font = Font(name="Calibri", size=10, color=INK)
            c.alignment = Alignment(
                horizontal=["center", "left", "center", "left"][col - 1]
            )
            if i % 2 == 1:
                c.fill = PatternFill("solid", fgColor=ZEBRA)
        aw.row_dimensions[5 + i].height = 18

    aw.freeze_panes = "A5"

    # ============================================================
    # Conferir (leituras descartadas)
    # ============================================================
    duvidosos = dados.get("duvidosos") or []
    if duvidosos:
        dw = wb.create_sheet("Conferir")
        dw.sheet_view.showGridLines = False
        titulo(
            dw,
            "Leituras descartadas — conferir na foto",
            "Estas leituras foram lidas nas fotos mas não entram na conta: "
            "dariam consumo negativo ou absurdo. Confirme no medidor e corrija no app.",
        )

        cabecalho(dw, 4, [
            ("Mês", 16, "left"),
            ("Apto", 7, "center"),
            ("Lido", 10, "right"),
            ("Provável", 11, "right"),
            ("Arquivo da foto", 26, "left"),
            ("Por quê", 78, "left"),
        ])

        for i, d in enumerate(duvidosos):
            valores = [
                nome_mes(d.get("mes", "")) if d.get("mes") else "",
                d.get("apto"),
                d.get("lido"),
                d.get("provavel"),
                d.get("arquivo", ""),
                d.get("motivo", ""),
            ]
            for col, v in enumerate(valores, start=1):
                c = dw.cell(row=5 + i, column=col, value=v)
                c.border = BORDA
                c.font = Font(name="Calibri", size=10, color=INK)
                c.alignment = Alignment(
                    horizontal=["left", "center", "right", "right", "left", "left"][col - 1],
                    vertical="top",
                    wrap_text=col == 6,
                )
                if i % 2 == 1:
                    c.fill = PatternFill("solid", fgColor=ZEBRA)
            dw.cell(row=5 + i, column=3).number_format = NUMERO
            dw.cell(row=5 + i, column=4).number_format = NUMERO
            dw.row_dimensions[5 + i].height = 44

        dw.freeze_panes = "A5"

    for col, largura in zip("ABCDE", [24, 9, 15, 15, 46]):
        ws.column_dimensions[col].width = largura

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SAIDA)

    def brl(v: float) -> str:
        return f"R$ {v:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")

    print(f"Planilha gerada: {SAIDA}")
    print(f"Meses com dados: {len(chaves)}  ·  meses em aberto: {len(abertos)}  ·  "
          f"apartamentos: {len(aptos)}  ·  tarifa: R$ {tarifa:.2f}")
    print(f"Total do período: {brl(total_kwh).replace('R$ ', '')} kWh · {brl(total_reais)}")
    if lacunas:
        print("Meses sem dados no arquivo:", ", ".join(nome_mes(x) for x in lacunas))
    if abertos:
        print("Meses em aberto:", ", ".join(nome_mes(x) for x in abertos))


if __name__ == "__main__":
    main()
