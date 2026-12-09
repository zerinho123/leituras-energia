# Leituras de Energia

Calculadora de leituras dos medidores do prédio. Faz uma coisa só:

```
consumo (kWh) = leitura atual − leitura anterior
valor (R$)    = consumo × tarifa por kWh   (padrão: R$ 0,95)
```

Feito para usar no celular, em pé na escada, com uma mão.

## Como usar

1. Abra o endereço do GitHub Pages no celular.
2. No menu do navegador, escolha **Adicionar à tela de início**. Passa a abrir como app.
3. Escolha o mês no topo (ex.: dezembro de 2026).
4. Digite só a **leitura atual** de cada apartamento. A anterior já vem preenchida
   a partir do mês anterior e aparece na coluna *Anterior*.
5. O consumo e o valor são calculados na hora. O total do prédio fica fixo no rodapé.
6. No fim, use **Copiar p/ WhatsApp** (manda as 19 mensagens prontas) ou **CSV**
   (abre no Excel / Google Planilhas).

Tudo é salvo no próprio aparelho (localStorage). Não precisa de internet depois do
primeiro acesso — o app funciona offline.

## Robusto contra mês faltando

Se um mês não foi lançado, o app usa a **última leitura existente** daquele
apartamento como base e mostra de onde ela veio (ex.: `de out/2026`). Assim
dezembro continua calculável mesmo sem novembro lançado — o consumo vem acumulado,
e o app avisa.

## Apartamentos e medidores

19 unidades. Não existem os apartamentos 15 e 16.

| Apto | Serial do medidor | Modelo |
|-----:|-------------------|--------|
| 1  | 1987504  | Wasion DOW1110LA |
| 2  | 1987497  | Wasion |
| 3  | 1987501  | Wasion |
| 4  | 01799166 | Eletra Cronos 6021-NG |
| 5  | 1987499  | Wasion |
| 6  | 1987500  | Wasion |
| 7  | 1987496  | Wasion |
| 8  | 1987502  | Wasion |
| 9  | 1987503  | Wasion |
| 10 | 2010011  | Wasion |
| 11 | 2009993  | Wasion (medidor de cima) |
| 12 | 2009992  | Wasion (medidor de baixo) |
| 13 | 2010013  | Wasion |
| 14 | 01757692 | Eletra Cronos 6021-NG |
| 17 | 901178620 | ELO ELO2101A (mecânico) |
| 18 | 01757693 | Eletra Cronos 6021-NG |
| 19 | 2010003  | Wasion |
| 20 | 2010001  | Wasion |
| 21 | 2009998  | Wasion |

Nos medidores Eletra Cronos, ler só o bloco de kWh do display (ignorar o prefixo `03`).

## Situação dos meses

| Mês | Fonte | Situação |
|-----|-------|----------|
| nov/2025 | fotos | 18 de 19 aptos (falta o 17) |
| dez/2025 | — | **sem dados** |
| jan/2026 | fotos | 18 de 19 aptos (falta o 17) |
| fev/2026 | fotos | 18 de 19 aptos (falta o 17) |
| mar/2026 | — | **sem dados** |
| abr/2026 | fotos | 16 de 19 aptos (3 leituras descartadas — ver abaixo) |
| mai/2026 | fotos | fechado |
| jun/2026 | fotos + planilha | fechado |
| jul/2026 | fotos + planilha | fechado |
| ago/2026 | — | **sem dados** |
| set/2026 | fotos + planilha | fechado |
| out/2026 | fotos + planilha | fechado |
| nov/2026 | — | **sem dados, nem fotos** |
| dez/2026 | — | mês aberto, aguardando as leituras no app |

### Leituras descartadas (aba `Conferir` da planilha)

Três leituras de abril/2026 vieram das fotos com valor impossível (menor que a do mês
anterior). Ficaram fora dos totais para não gerar cobrança errada e estão listadas na
aba **Conferir**, com o valor provável e a foto para checar:

| Apto | Lido | Provável | Por quê |
|-----:|-----:|---------:|---------|
| 1 | 358 | 3580 | display `03958`; 358 seria menor que fev (3407) |
| 3 | 416 | 1616 | foto desfocada; 416 seria menor que fev (1476) |
| 20 | 7199 | 719 | mai marca 848; provável dígito fantasma no display |

Apto 17 (ELO mecânico) não aparece nas fotos de nov/2025, jan/2026 e fev/2026 — o
medidor só entra a partir de abril/2026.

## Ferramentas de manutenção

```bash
# refaz assets/seed.js e dados/historico.json a partir das extrações das fotos
node tools/build_dados.mjs pasta/com/os/json

# refaz a planilha a partir de dados/historico.json
python tools/gerar_planilha.py
```

As leituras descartadas ficam em `dados/duvidosos.json` — para reincluir uma, apague
a entrada e rode os dois comandos acima.

## Estrutura

```
index.html                 tela única do app
assets/app.css             estilo
assets/app.js              cálculo, salvamento, exportação
assets/seed.js             histórico inicial (só leitura por mês, por apto)
assets/icon*.png|svg       ícones do app
manifest.webmanifest       instalável na tela de início
sw.js                      cache offline
planilha/                  planilha .xlsx com o fechamento por mês
dados/historico.json       mesmo histórico em JSON, para conferência
.github/workflows/deploy.yml   publica no GitHub Pages a cada push na main
```

Para corrigir uma leitura antiga, edite `assets/seed.js` (chave `"AAAA-MM"` →
`{ "apto": leitura }`) e faça commit. Depois de aberto no celular, é mais fácil
corrigir pelo painel de ajustes (⚙) ou restaurando um backup `.json`.
