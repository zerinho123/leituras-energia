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
from openpyxl.worksheet.table import Table, TableStyleInfo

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
VERDE = "1F6F43"
VERMELHO = "A3271A"
AMBAR = "FDF3D7"

MOEDA = 'R$ #,##0.00'
NUMERO = "#,##0"
NUMERO_DEC = "#,##0.00"

fina = Side(style="thin", color=LINHA)
BORDA = Border(left=fina, right=fina, top=fina, bottom=fina)


def nome_mes(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES_PT[int(mes) - 1].capitalize()} de {ano}"


def nome_curto(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES_PT[int(mes) - 1][:3]}/{ano}"


def titulo(ws, texto: str, subtitulo: str, largura: int):
    ws["A1"] = texto
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=INK)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 26

    ws["A2"] = subtitulo
    ws["A2"].font = Font(name="Calibri", size=10, color=INK_SUAVE)
    ws.row_dimensions[2].height = 16

    for col in range(1, largura + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14


def cabecalho(ws, linha: int, colunas: list[tuple[str, int, str]]):
    """colunas: (título, largura, alinhamento)"""
    for i, (texto, largura, alinhamento) in enumerate(colunas, start=1):
        c = ws.cell(row=linha, column=i, value=texto)
        c.font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=INK)
        c.alignment = Alignment(horizontal=alinhamento, vertical="center")
        c.border = BORDA
        ws.column_dimensions[get_column_letter(i)].width = largura
    ws.row_dimensions[linha].height = 24


def total_linha(ws, linha: int, rotulo: str, kwh: float, reais: float, n: int, largura: int):
    ws.cell(row=linha, column=1, value=rotulo)
    ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=3)
    ws.cell(row=linha, column=4, value=kwh)
    ws.cell(row=linha, column=5, value=reais)

    for col in range(1, largura + 1):
        c = ws.cell(row=linha, column=col)
        c.font = Font(name="Calibri", size=11, bold=True, color=INK)
        c.fill = PatternFill("solid", fgColor=DESTAQUE)
        c.border = BORDA
        c.alignment = Alignment(
            horizontal="left" if col <= 3 else "right", vertical="center"
        )
    ws.cell(row=linha, column=4).number_format = NUMERO
    ws.cell(row=linha, column=5).number_format = MOEDA
    ws.row_dimensions[linha].height = 24


def main() -> None:
    dados = json.loads(ENTRADA.read_text(encoding="utf-8"))

    tarifa = float(dados.get("tarifa", 0.95))
    aptos: list[int] = dados["apartamentos"]
    seriais: dict[str, str] = dados.get("seriais", {})
    meses: dict[str, dict[str, int]] = dados["meses"]

    chaves = sorted(meses.keys())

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
        f"Tarifa aplicada: R$ {tarifa:.2f} por kWh  ·  "
        f"consumo = leitura atual − leitura anterior  ·  "
        f"gerado em {date.today().strftime('%d/%m/%Y')}",
        6,
    )

    linha = 4
    cabecalho(ws, linha, [
        ("Mês", 22, "left"),
        ("Aptos lidos", 12, "center"),
        ("Consumo (kWh)", 15, "right"),
        ("Valor (R$)", 15, "right"),
        ("R$/kWh", 10, "right"),
        ("Observação", 52, "left"),
    ])

    linha += 1
    totais_gerais = [0, 0.0, 0.0]
    cobertura: list[str] = []

    for i, chave in enumerate(chaves):
        leituras = meses[chave]
        n = len(leituras)

        anterior_chave = None
        idx = chaves.index(chave)
        if idx > 0:
            anterior_chave = chaves[idx - 1]

        kwh = 0
        reais = 0.0
        contados = 0
        for a in aptos:
            valor = leituras.get(str(a))
            anterior = meses[anterior_chave].get(str(a)) if anterior_chave else None
            if valor is not None and anterior is not None:
                consumo = valor - anterior
                kwh += consumo
                reais += consumo * tarifa
                contados += 1

        if contados == 0:
            obs = "Sem mês anterior para comparar (primeira leitura registrada)."
        elif n < len(aptos):
            obs = f"Faltam {len(aptos) - n} apartamento(s) nesta leitura."
            cobertura.append(chave)
        else:
            obs = "Mês completo."
            if anterior_chave and len(meses[anterior_chave]) < len(aptos):
                obs = "Mês completo (base anterior incompleta)."

        valores = [nome_mes(chave), n, kwh if contados else None,
                   reais if contados else None, tarifa, obs]

        for col, v in enumerate(valores, start=1):
            c = ws.cell(row=linha, column=col, value=v)
            c.border = BORDA
            c.font = Font(name="Calibri", size=10, color=INK)
            c.alignment = Alignment(
                horizontal=["left", "center", "right", "right", "right", "left"][col - 1],
                vertical="center",
            )
            if i % 2 == 1:
                c.fill = PatternFill("solid", fgColor=ZEBRA)

        ws.cell(row=linha, column=3).number_format = NUMERO
        ws.cell(row=linha, column=4).number_format = MOEDA
        ws.cell(row=linha, column=5).number_format = MOEDA
        ws.row_dimensions[linha].height = 20

        totais_gerais[0] += kwh if contados else 0
        totais_gerais[1] += reais if contados else 0
        totais_gerais[2] += n
        linha += 1

    total_linha(ws, linha, "TOTAL", totais_gerais[0], totais_gerais[1],
                int(totais_gerais[2]), 6)

    linha += 2
    ws.cell(row=linha, column=1, value="Meses sem nenhum dado no arquivo").font = Font(
        name="Calibri", size=10, bold=True, color=VERMELHO
    )
    linha += 1

    faltantes = []
    ano_ini, mes_ini = map(int, chaves[0].split("-"))
    ano_fim, mes_fim = map(int, chaves[-1].split("-"))
    cursor = date(ano_ini, mes_ini, 1)
    fim = date(ano_fim, mes_fim, 1)
    while cursor <= fim:
        chave = cursor.strftime("%Y-%m")
        if chave not in meses:
            faltantes.append(nome_mes(chave))
        mes = cursor.month + 1
        ano = cursor.year + (1 if mes > 12 else 0)
        cursor = date(ano, 1 if mes > 12 else mes, 1)

    if not faltantes:
        ws.cell(row=linha, column=1, value="Nenhum — todos os meses do período têm leitura.")
    else:
        for f in faltantes:
            c = ws.cell(row=linha, column=1, value="• " + f)
            c.fill = PatternFill("solid", fgColor="FBECEB")
            c.font = Font(name="Calibri", size=10, color=VERMELHO)
            ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=6)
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
        "Cada célula é o número lido no medidor no mês. Célula vazia = mês não lançado.",
        3 + len(chaves),
    )

    linha = 4
    colunas = [("Apto", 8, "center"), ("Serial", 13, "left")]
    for chave in chaves:
        colunas.append((nome_curto(chave), 10, "center"))
    cabecalho(hw, linha, colunas)

    linha += 1
    for i, a in enumerate(aptos):
        c = hw.cell(row=linha, column=1, value=a)
        c.alignment = Alignment(horizontal="center")
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)

        s = hw.cell(row=linha, column=2, value=seriais.get(str(a), ""))
        s.font = Font(name="Calibri", size=9, color=INK_SUAVE)

        for j, chave in enumerate(chaves, start=3):
            v = meses[chave].get(str(a))
            cc = hw.cell(row=linha, column=j, value=v)
            cc.number_format = NUMERO
            cc.alignment = Alignment(horizontal="right")
            if v is None:
                cc.fill = PatternFill("solid", fgColor="FBECEB")

        for col in range(1, len(colunas) + 1):
            hw.cell(row=linha, column=col).border = BORDA
            if i % 2 == 1 and hw.cell(row=linha, column=col).fill.fgColor.rgb in (None, "00000000"):
                hw.cell(row=linha, column=col).fill = PatternFill("solid", fgColor=ZEBRA)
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
        f"Consumo = leitura do mês − leitura do mês anterior  ·  valor = kWh × R$ {tarifa:.2f}",
        3 + len(chaves),
    )

    linha = 4
    colunas = [("Apto", 8, "center"), ("Serial", 13, "left")]
    for chave in chaves:
        colunas.append((nome_curto(chave), 10, "center"))
    cabecalho(cw, linha, colunas)

    linha += 1
    for i, a in enumerate(aptos):
        c = cw.cell(row=linha, column=1, value=a)
        c.alignment = Alignment(horizontal="center")
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)

        s = cw.cell(row=linha, column=2, value=seriais.get(str(a), ""))
        s.font = Font(name="Calibri", size=9, color=INK_SUAVE)

        for j, chave in enumerate(chaves, start=3):
            idx = chaves.index(chave)
            atual = meses[chave].get(str(a))
            anterior = meses[chaves[idx - 1]].get(str(a)) if idx > 0 else None
            valor = None
            if atual is not None and anterior is not None:
                valor = atual - anterior

            cc = cw.cell(row=linha, column=j, value=valor)
            cc.number_format = NUMERO
            cc.alignment = Alignment(horizontal="right")
            if valor is not None and valor < 0:
                cc.font = Font(name="Calibri", size=10, bold=True, color=VERMELHO)
                cc.fill = PatternFill("solid", fgColor="FBECEB")

        for col in range(1, len(colunas) + 1):
            cw.cell(row=linha, column=col).border = BORDA
            if i % 2 == 1 and cw.cell(row=linha, column=col).fill.fgColor.rgb in (None, "00000000"):
                cw.cell(row=linha, column=col).fill = PatternFill("solid", fgColor=ZEBRA)
        cw.row_dimensions[linha].height = 18
        linha += 1

    # linha de total
    linha_total = linha
    cw.cell(row=linha_total, column=1, value="TOTAL")
    cw.merge_cells(start_row=linha_total, start_column=1, end_row=linha_total, end_column=2)
    for j in range(3, len(colunas) + 1):
        col = get_column_letter(j)
        primeiro = 5
        ultimo = linha_total - 1
        cw.cell(row=linha_total, column=j,
                value=f"=SUM({col}{primeiro}:{col}{ultimo})").number_format = NUMERO
    for col in range(1, len(colunas) + 1):
        c = cw.cell(row=linha_total, column=col)
        c.font = Font(name="Calibri", size=10, bold=True, color=INK)
        c.fill = PatternFill("solid", fgColor=DESTAQUE)
        c.border = BORDA
        c.alignment = Alignment(horizontal="right")
    cw.row_dimensions[linha_total].height = 22
    cw.freeze_panes = "C5"

    # ============================================================
    # Uma aba por mês
    # ============================================================
    for idx, chave in enumerate(chaves):
        leituras = meses[chave]
        if not leituras:
            continue

        ant = chaves[idx - 1] if idx > 0 else None
        mw = wb.create_sheet(chave.replace("-", " ")[:31])
        mw.sheet_view.showGridLines = False

        titulo(
            mw,
            f"Leituras — {nome_mes(chave)}",
            f"Consumo = leitura atual − leitura anterior  ·  valor = kWh × R$ {tarifa:.2f}",
            7,
        )

        linha = 4
        cabecalho(mw, linha, [
            ("Apto", 7, "center"),
            ("Serial", 13, "left"),
            ("Anterior", 11, "right"),
            ("Atual", 11, "right"),
            ("Consumo (kWh)", 14, "right"),
            ("Valor (R$)", 13, "right"),
            ("Status", 22, "left"),
        ])

        linha += 1
        soma_kwh = 0
        soma_reais = 0.0
        n = 0

        for i, a in enumerate(aptos):
            atual = leituras.get(str(a))
            anterior = meses[ant].get(str(a)) if ant else None
            consumo = atual - anterior if atual is not None and anterior is not None else None
            valor = consumo * tarifa if consumo is not None else None

            if atual is None:
                status = "Não lido"
            elif anterior is None:
                status = "Sem leitura anterior"
            elif consumo is not None and consumo < 0:
                status = "Leitura menor que a anterior"
            else:
                status = "OK"
                soma_kwh += consumo
                soma_reais += valor
                n += 1

            valores = [a, seriais.get(str(a), ""), anterior, atual, consumo, valor, status]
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
                if status != "OK" and col == 7:
                    c.font = Font(name="Calibri", size=10, color=VERMELHO, bold=True)
                    c.fill = PatternFill("solid", fgColor="FBECEB")

            mw.cell(row=linha, column=3).number_format = NUMERO
            mw.cell(row=linha, column=4).number_format = NUMERO
            mw.cell(row=linha, column=5).number_format = NUMERO
            mw.cell(row=linha, column=6).number_format = MOEDA
            mw.row_dimensions[linha].height = 19
            linha += 1

        total_linha(mw, linha, f"TOTAL — {n} de {len(aptos)} apartamentos",
                    soma_kwh, soma_reais, n, 7)

        linha += 2
        mw.cell(row=linha, column=1, value=f"Tarifa: R$ {tarifa:.2f}/kWh").font = Font(
            name="Calibri", size=9, color=INK_SUAVE
        )

        mw.freeze_panes = "A5"

    # ============================================================
    # Apartamentos
    # ============================================================
    aw = wb.create_sheet("Apartamentos")
    aw.sheet_view.showGridLines = False
    titulo(aw, "Apartamentos e medidores",
           "19 unidades. Não existem os apartamentos 15 e 16.", 4)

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

    # largura automática das colunas do Resumo
    for col, largura in zip("ABCDEF", [22, 12, 15, 15, 10, 52]):
        ws.column_dimensions[col].width = largura

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SAIDA)

    print(f"Planilha gerada: {SAIDA}")
    print(f"Meses: {len(chaves)}  ·  apartamentos: {len(aptos)}  ·  tarifa: R$ {tarifa:.2f}")
    print(f"Total do período: {totais_gerais[0]:,.0f} kWh · R$ {totais_gerais[1]:,.2f}".replace(",", "."))
    if faltantes:
        print("Meses sem dados:", ", ".join(faltantes))


if __name__ == "__main__":
    main()
