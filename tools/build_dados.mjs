/*
 * Consolida o histórico de leituras.
 *
 * Lê assets/seed.js (fonte principal) e mescla os arquivos JSON que ficam em
 * _extracted/ (extrações das fotos dos medidores). Grava:
 *   - assets/seed.js          -> histórico completo, já pronto para o app
 *   - dados/historico.json    -> mesmo histórico, para conferência e planilha
 *
 * Uso: node tools/build_dados.mjs [pasta-de-extracao]
 */

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const pastaExtracao = process.argv[2] || path.join(raiz, "..", "_extracted");

const APTOS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21];

/* ---------- lê o seed atual ---------- */

const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(raiz, "assets", "seed.js"), "utf8"), ctx);

const seed = ctx.window.LEITURAS_SEED;
const meses = {};
for (const [mes, leituras] of Object.entries(seed.meses)) {
  meses[mes] = { ...leituras };
}

/* ---------- mescla as extrações ---------- */

const avisos = [];

if (fs.existsSync(pastaExtracao)) {
  const arquivos = fs.readdirSync(pastaExtracao).filter((f) => f.endsWith(".json")).sort();

  for (const arquivo of arquivos) {
    const dados = JSON.parse(fs.readFileSync(path.join(pastaExtracao, arquivo), "utf8"));
    if (!dados || !/^\d{4}-\d{2}$/.test(dados.mes || "")) {
      avisos.push(`${arquivo}: mês inválido, ignorado`);
      continue;
    }

    const jaTinha = meses[dados.mes] ? Object.keys(meses[dados.mes]).length : 0;
    const mes = (meses[dados.mes] = meses[dados.mes] || {});

    let adicionados = 0;
    for (const item of dados.itens || []) {
      const apto = Number(item.apto);
      if (!APTOS.includes(apto)) { avisos.push(`${arquivo}: apto ${item.apto} não existe`); continue; }
      if (!Number.isInteger(item.leitura) || item.leitura <= 0) {
        avisos.push(`${arquivo}: leitura inválida no apto ${apto}`);
        continue;
      }
      if (mes[apto] === undefined) { mes[apto] = item.leitura; adicionados++; }
      else if (mes[apto] !== item.leitura) {
        avisos.push(`${arquivo}: apto ${apto} — seed ${mes[apto]} x foto ${item.leitura} (mantido o seed)`);
      }
    }

    console.log(
      `${dados.mes}: ${Object.keys(mes).length}/${APTOS.length} aptos` +
      ` (seed ${jaTinha}, novos ${adicionados})`
    );
  }
}

/* ---------- aplica exclusões de leituras duvidosas ---------- */

const caminhoDuvidosos = path.join(raiz, "dados", "duvidosos.json");
const duvidosos = fs.existsSync(caminhoDuvidosos)
  ? JSON.parse(fs.readFileSync(caminhoDuvidosos, "utf8"))
  : [];

for (const d of duvidosos) {
  const doMes = meses[d.mes];
  if (!doMes) continue;
  if (doMes[d.apto] !== undefined) {
    delete doMes[d.apto];
    avisos.push(`${d.mes} apto ${d.apto}: leitura ${d.lido} descartada (${d.motivo})`);
  }
}

/* ---------- ordena e valida ---------- */

const ordenados = {};
Object.keys(meses).sort().forEach((m) => {
  ordenados[m] = {};
  APTOS.forEach((a) => { if (meses[m][a] !== undefined) ordenados[m][a] = meses[m][a]; });
});

/* consumo negativo ou leitura para trás entre meses consecutivos */
const chaves = Object.keys(ordenados);
for (let i = 1; i < chaves.length; i++) {
  const antes = ordenados[chaves[i - 1]];
  const agora = ordenados[chaves[i]];
  for (const a of APTOS) {
    if (antes[a] !== undefined && agora[a] !== undefined && agora[a] < antes[a]) {
      avisos.push(`leitura menor: apto ${a} em ${chaves[i]} (${antes[a]} -> ${agora[a]})`);
    }
  }
}

/* ---------- grava ---------- */

const hoje = new Date().toISOString().slice(0, 10);

const historico = {
  atualizadoEm: hoje,
  tarifa: seed.tarifa || 0.95,
  apartamentos: APTOS,
  seriais: seed.seriais,
  meses: ordenados,
  duvidosos
};

fs.mkdirSync(path.join(raiz, "dados"), { recursive: true });
fs.writeFileSync(
  path.join(raiz, "dados", "historico.json"),
  JSON.stringify(historico, null, 2) + "\n",
  "utf8"
);

/* ---------- reescreve o seed ---------- */

const APTOS_POR_LINHA = 6;

const corpoMeses = Object.entries(ordenados).map(([mes, leituras]) => {
  const pares = Object.entries(leituras).map(([a, v]) => `"${a}": ${v}`);
  const linhas = [];
  for (let i = 0; i < pares.length; i += APTOS_POR_LINHA) {
    linhas.push("      " + pares.slice(i, i + APTOS_POR_LINHA).join(", "));
  }
  return `    "${mes}": {\n${linhas.join(",\n")}\n    }`;
});

const corpoSeriais = Object.entries(seed.seriais).map(([a, s]) => `"${a}": "${s}"`);
const linhasSeriais = [];
for (let i = 0; i < corpoSeriais.length; i += 4) {
  linhasSeriais.push("    " + corpoSeriais.slice(i, i + 4).join(", "));
}

const novoSecador = `/* Leituras de Energia — dados históricos (gerado por tools/build_dados.mjs)
   Atualizado em ${hoje}. Chave do mês: "AAAA-MM".
   Valor: leitura do display (kWh acumulado). */
window.LEITURAS_SEED = {
  tarifa: ${seed.tarifa || 0.95},

  // Serial impresso no medidor -> apartamento
  seriais: {
${linhasSeriais.join(",\n")}
  },

  meses: {
${corpoMeses.join(",\n")}
  }
};
`;

fs.writeFileSync(path.join(raiz, "assets", "seed.js"), novoSecador, "utf8");

/* ---------- relatório ---------- */

console.log("\nMeses no histórico:", chaves.length);
for (const m of chaves) console.log(`  ${m}: ${Object.keys(ordenados[m]).length}/${APTOS.length}`);

if (avisos.length) {
  console.log("\nAvisos:");
  avisos.forEach((a) => console.log("  - " + a));
}
