"""
Monta a pasta de entrega: tudo que é preciso para a leitura de amanhã
e para outra IA trabalhar com os dados.

Saída: entrega/

Uso: python tools/gerar_entrega.py
"""

from __future__ import annotations

import csv
import json
import shutil
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FOTOS = Path(r"G:\Temp\opencode\leituras-extract")
ENTREGA = RAIZ / "entrega"

MESES_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

MES_COBRANCA = "Dezembro"          # rótulo usado nas mensagens
MES_REFERENCIA = "2026-10"         # última leitura lançada

PASTAS_FOTOS = {
    "2025/novembro 2025": "2025-11",
    "2025/dezembro": "2025-12",
    "2026/janeiro 2026": "2026-01",
    "2026/fevereiro 2026": "2026-02",
    "2026/abril": "2026-04",
    "2026/maio": "2026-05",
    "2026/Junho 2026": "2026-06",
    "2026/Julho 2026": "2026-07",
    "2026/Setembro 2026": "2026-09",
    "2026/Outubro 2026": "2026-10",
}


def brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")


def num(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def nome_mes(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES_PT[int(mes) - 1].capitalize()} de {ano}"


def main() -> None:
    dados = json.loads((RAIZ / "dados" / "historico.json").read_text(encoding="utf-8"))
    tarifa = float(dados["tarifa"])
    aptos = dados["apartamentos"]
    seriais = dados["seriais"]
    meses = dados["meses"]

    anterior = {a: meses[MES_REFERENCIA][str(a)] for a in aptos}
    tarifa_txt = f"{tarifa:.2f}".replace(".", ",")

    if ENTREGA.exists():
        shutil.rmtree(ENTREGA)
    ENTREGA.mkdir(parents=True)

    # ---------- planilha ----------
    (ENTREGA / "planilha").mkdir()
    origem_xlsx = RAIZ / "planilha" / "Leituras_Energia.xlsx"
    if origem_xlsx.exists():
        shutil.copy2(origem_xlsx, ENTREGA / "planilha" / origem_xlsx.name)

    # ---------- fotos ----------
    destino_fotos = ENTREGA / "fotos"
    destino_fotos.mkdir()
    copiadas = 0
    for rel in PASTAS_FOTOS:
        origem = FOTOS / rel
        if not origem.exists():
            continue
        alvo = destino_fotos / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(origem, alvo, dirs_exist_ok=True)
        copiadas += len([f for f in alvo.rglob("*") if f.suffix.lower() in (".jpg", ".jpeg")])

    # ---------- índice de fotos ----------
    with (ENTREGA / "5-indice-fotos.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["Mes", "Pasta", "Arquivo", "Apartamento pelo nome", "Observacao"])
        for rel, chave in PASTAS_FOTOS.items():
            pasta = destino_fotos / rel
            if not pasta.exists():
                continue
            for foto in sorted(pasta.iterdir()):
                if foto.suffix.lower() not in (".jpg", ".jpeg"):
                    continue
                nome = foto.stem
                apto = ""
                if nome.lower().startswith("apto_"):
                    apto = nome.split("_")[1]
                elif nome.startswith("orig_"):
                    apto = ""
                elif nome.isdigit() and 1 <= int(nome) <= 21:
                    apto = nome
                obs = ""
                if apto in ("15", "16"):
                    obs = "número inexistente — conferir pelo serial"
                elif not apto:
                    obs = "identificar pelo serial do medidor"
                w.writerow([chave, rel, foto.name, apto, obs])

    # ---------- leituras anteriores ----------
    with (ENTREGA / "2-leituras-anteriores.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow([
            "Apartamento", "Serial", "Ultima leitura", "Mes da ultima leitura",
            "Tarifa (R$/kWh)", "Leitura atual", "Consumo (kWh)", "Valor (R$)",
        ])
        for a in aptos:
            w.writerow([a, seriais[str(a)], anterior[a], MES_REFERENCIA, f"{tarifa:.2f}", "", "", ""])

    # ---------- mensagens ----------
    linhas = [
        f"# Mensagens para os grupos — {MES_COBRANCA}",
        "",
        f"Tarifa: R$ {tarifa_txt} por kWh  ·  base: leitura de {nome_mes(MES_REFERENCIA)}",
        "",
        "> A última leitura lançada é de **outubro**. Não existe leitura de novembro,",
        "> então o consumo de amanhã vem **acumulado de dois meses**.",
        "> Troque `Dezembro` pelo mês que você quer na mensagem, se preferir.",
        "",
        "Substitua `{{ATUAL}}` pela leitura que você vai fazer no medidor.",
        "",
        "---",
        "",
    ]

    for a in aptos:
        ant = anterior[a]
        linhas += [
            f"### Apto {a} — {seriais[str(a)]}",
            "",
            "```",
            f"Apto {a} — Energia {MES_COBRANCA}",
            "Leitura atual: {{ATUAL}} | Anterior: " + num(ant),
            "Conta: ({{ATUAL}} - " + num(ant) + ") = {{CONSUMO}} kWh × "
            + f"{tarifa:.2f}".replace(".", ",") + " = {{VALOR}}",
            "```",
            "",
        ]

    linhas += [
        "---",
        "",
        "## Exemplo já calculado (outubro, para conferência)",
        "",
        "```",
        "Apto 1 — Energia Outubro",
        "Leitura atual: 3909 | Anterior: 3850",
        "Conta: (3909 - 3850) = 59 kWh × 0,95 = R$ 56,05",
        "```",
        "",
    ]

    (ENTREGA / "3-mensagens-whatsapp.md").write_text("\n".join(linhas), encoding="utf-8")

    # ---------- ficha de campo ----------
    total_anterior = sum(anterior.values())
    linhas_html = []
    for a in aptos:
        linhas_html.append(
            "<tr>"
            f'<td class="apto">{a}</td>'
            f'<td class="serial">{seriais[str(a)]}</td>'
            f'<td class="num">{num(anterior[a])}</td>'
            '<td class="escrever"></td>'
            '<td class="escrever"></td>'
            '<td class="escrever"></td>'
            "</tr>"
        )

    html = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ficha de campo — {MES_COBRANCA}</title>
<style>
  @page {{ size: A4; margin: 12mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px 16px 40px;
    font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
    color: #16150f; background: #fff; font-size: 13px;
  }}
  header {{ border-bottom: 2px solid #16150f; padding-bottom: 10px; margin-bottom: 16px; }}
  h1 {{ font-size: 19px; margin: 0 0 4px; letter-spacing: -.01em; }}
  .sub {{ font-size: 11.5px; color: #55524a; line-height: 1.5; }}
  .regra {{ margin-top: 8px; font-size: 12px; font-weight: 600; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 14px; }}
  th {{
    font-size: 9px; text-transform: uppercase; letter-spacing: .07em;
    text-align: left; padding: 6px 6px; border-bottom: 1.5px solid #16150f;
    color: #55524a;
  }}
  td {{ padding: 7px 6px; border-bottom: 1px solid #d8d3c6; }}
  tr:nth-child(even) td {{ background: #faf8f3; }}
  .apto {{ font-weight: 700; font-size: 13px; width: 44px; }}
  .serial {{ font-size: 10px; color: #55524a; font-variant-numeric: tabular-nums; width: 92px; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; width: 92px; white-space: nowrap; }}
  .escrever {{ width: 84px; border-left: 1px solid #d8d3c6; }}
  th.num, th.escrever {{ text-align: right; }}
  tfoot td {{ border-top: 2px solid #16150f; border-bottom: 0; font-weight: 700; padding-top: 9px; }}
  .obs {{ margin-top: 18px; font-size: 11px; color: #55524a; line-height: 1.6; }}
  .obs b {{ color: #16150f; }}
  .assin {{ margin-top: 22px; display: flex; gap: 28px; font-size: 11px; color: #55524a; }}
  .assin span {{ flex: 1; border-top: 1px solid #8b877c; padding-top: 4px; }}
  @media print {{ body {{ padding: 0; }} }}
</style>
</head>
<body>
<header>
  <h1>Ficha de campo — leitura de {MES_COBRANCA} de {date.today().year}</h1>
  <div class="sub">
    Última leitura lançada: <b>{nome_mes(MES_REFERENCIA)}</b> · tarifa R$ {tarifa_txt}/kWh ·
    {len(aptos)} apartamentos
  </div>
  <div class="regra">Consumo = atual − anterior &nbsp;·&nbsp; Valor = consumo × {tarifa_txt}</div>
</header>

<table>
  <thead>
    <tr>
      <th>Apto</th>
      <th>Serial</th>
      <th class="num">Anterior</th>
      <th class="escrever">Leitura</th>
      <th class="escrever">Consumo</th>
      <th class="escrever">Valor</th>
    </tr>
  </thead>
  <tbody>
    {''.join(linhas_html)}
  </tbody>
  <tfoot>
    <tr>
      <td colspan="2">TOTAL</td>
      <td class="num"></td>
      <td class="escrever"></td>
      <td class="escrever"></td>
      <td class="escrever"></td>
    </tr>
  </tfoot>
</table>

<div class="obs">
  <b>Cronos (aptos 4, 14, 18):</b> ler só o bloco de kWh, ignorar o prefixo (00, 01, 03).<br>
  <b>ELO mecânico (apto 17):</b> roda de dígitos, 5 a 6 algarismos.<br>
  <b>Se a leitura vier menor que a anterior, errou a leitura</b> — conferir a foto de novo.
</div>

<div class="assin">
  <span>data da leitura</span>
  <span>responsável</span>
</div>
</body>
</html>
"""

    (ENTREGA / "1-ficha-de-campo.html").write_text(html, encoding="utf-8")

    # ---------- briefing para a outra IA ----------
    tabela = "\n".join(
        f"| {a} | {seriais[str(a)]} | {num(anterior[a])} |" for a in aptos
    )

    briefing = f"""# Briefing — leituras de energia do prédio

Documento para outra IA (ou para quem for continuar o serviço). Contém tudo:
regra de cálculo, mapa dos medidores, leitura de base e o estado de cada mês.

## Regra única

```
consumo (kWh) = leitura atual − leitura anterior
valor (R$)    = consumo × {tarifa_txt}
```

Arredondar o valor em 2 casas. Não existe outra tarifa nem taxa.

## Apartamentos e medidores

São **19 unidades**. **Não existem os apartamentos 15 e 16.**

| Apartamento | Serial do medidor | Leitura em {nome_mes(MES_REFERENCIA)} (kWh) |
|---:|---|---:|
{tabela}

Identificar o apartamento **pelo serial impresso no corpo do medidor**, nunca pelo
nome do arquivo de foto: há nomes ambíguos (`112.jpg`, `13ou14.jpg`) e em alguns meses
a numeração do arquivo não corresponde ao apartamento.

## Como ler cada modelo

| Modelo | Apartamentos | Como ler |
|---|---|---|
| Wasion DOW1110LA | a maioria | display de 5 dígitos, ex.: `03909` |
| Eletra Cronos 6021-NG | 4, 14, 18 | display tem prefixo (`00`, `01`, `03`) antes do kWh — ler **só o bloco de kWh** |
| ELO ELO2101A | 17 | mecânico, roda de dígitos, 5 a 6 algarismos, ex.: `54163` |

Leitura sempre inteira. Se der menor que a anterior, é erro de leitura — conferir a foto.

## Estado do histórico

Meses com leitura lançada: nov/2025, dez/2025, jan/2026, fev/2026, abr/2026, mai/2026,
jun/2026, jul/2026, set/2026 e out/2026.

Meses **sem nenhuma leitura**: **março/2026**, **agosto/2026** e **novembro/2026**.
Quando um mês falta, o consumo do mês seguinte vem acumulado — é assim que a conta
fecha, não é erro.

Leituras descartadas por serem impossíveis (estão na aba `Conferir` da planilha):

| Mês | Apto | Lido | Provável |
|---|---|---:|---:|
| 2026-04 | 1 | 358 | 3580 |
| 2026-04 | 3 | 416 | 1616 |
| 2026-04 | 20 | 7199 | 719 |

## O que falta fazer

A leitura de {MES_COBRANCA} ainda **não foi feita**. A base é
{nome_mes(MES_REFERENCIA)} para todos os 19 apartamentos, conforme a tabela acima.
O consumo vai cobrir o intervalo out/2026 → {MES_COBRANCA}/2026.

## Arquivos desta pasta

| Arquivo | O que é |
|---|---|
| `1-ficha-de-campo.html` | folha para levar no campo e anotar as leituras |
| `2-leituras-anteriores.csv` | base por apartamento, pronta para receber a leitura nova |
| `3-mensagens-whatsapp.md` | 19 mensagens prontas, com `{{{{ATUAL}}}}` para substituir |
| `5-indice-fotos.csv` | índice das fotos: mês, arquivo e apartamento |
| `planilha/Leituras_Energia.xlsx` | fechamento completo, com uma aba por mês |
| `fotos/` | todas as fotos originais dos medidores, por ano e mês |

## Fotos

As fotos estão em `fotos/`, organizadas por ano e mês (`2025/`, `2026/`). O ano vem
da pasta. As imagens não têm EXIF (vieram do WhatsApp/Drive).
"""

    (ENTREGA / "4-BRIEFING-IA.md").write_text(briefing, encoding="utf-8")

    # ---------- comece aqui ----------
    inicio = f"""# Entrega — leitura de {MES_COBRANCA}

Pasta com tudo para a leitura de amanhã e para passar para a outra IA.

## Para amanhã, no celular

1. Abra `1-ficha-de-campo.html` (ou o app: https://zerinho123.github.io/leituras-energia/).
2. Anote a leitura de cada um dos 19 apartamentos.
3. O consumo e o valor saem de: **(atual − anterior) × {tarifa_txt}**.
4. As 19 mensagens para os grupos estão em `3-mensagens-whatsapp.md`.

A **anterior** de cada apartamento é a de {nome_mes(MES_REFERENCIA)} e está na
`2-leituras-anteriores.csv` e na ficha.

> Não existe leitura de novembro. A conta de amanhã vem acumulada de dois meses
> (out → {MES_COBRANCA}). Isso está certo, não é erro.

## Para a outra IA

Mande a pasta inteira. O arquivo `4-BRIEFING-IA.md` explica a regra de cálculo,
o serial de cada medidor, como ler cada modelo e o que está faltando.

## O que tem aqui

| Arquivo | Serve para |
|---|---|
| `1-ficha-de-campo.html` | imprimir/abrir no celular e anotar as leituras |
| `2-leituras-anteriores.csv` | base de cada apartamento (abre no Excel) |
| `3-mensagens-whatsapp.md` | as 19 mensagens prontas para os grupos |
| `4-BRIEFING-IA.md` | manual completo para a outra IA |
| `5-indice-fotos.csv` | qual foto é de qual mês e apartamento |
| `planilha/Leituras_Energia.xlsx` | fechamento mês a mês |
| `fotos/` | {copiadas} fotos originais dos medidores |
"""

    (ENTREGA / "00-COMECE-AQUI.md").write_text(inicio, encoding="utf-8")

    # ---------- resumo ----------
    total = sum(p.stat().st_size for p in ENTREGA.rglob("*") if p.is_file())
    print(f"Pasta criada: {ENTREGA}")
    print(f"Arquivos: {len([p for p in ENTREGA.rglob('*') if p.is_file()])}  ·  "
          f"tamanho: {total / 1024 / 1024:.1f} MB  ·  fotos: {copiadas}")
    for p in sorted(ENTREGA.iterdir()):
        print("  " + p.name)


if __name__ == "__main__":
    main()
