/* ============================================================
   Leituras de Energia
   Regra única: consumo = leitura atual - leitura anterior
               valor   = consumo x tarifa do kWh
   ============================================================ */

(function () {
  "use strict";

  var SEED = window.LEITURAS_SEED || { tarifa: 0.95, seriais: {}, meses: {} };

  var APTOS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21];
  var MESES_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  var CHAVE = "leituras-energia.v1";

  var moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  var inteiro = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  var decimal = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  /* ---------------- estado ---------------- */

  var estado = carregar();
  var mesAtual = mesDeHoje();

  function carregar() {
    var base = { tarifa: SEED.tarifa || 0.95, leituras: {} };

    Object.keys(SEED.meses || {}).forEach(function (m) {
      base.leituras[m] = Object.assign({}, SEED.meses[m]);
    });

    try {
      var bruto = localStorage.getItem(CHAVE);
      if (bruto) {
        var salvo = JSON.parse(bruto);
        if (salvo && typeof salvo === "object") {
          if (typeof salvo.tarifa === "number" && salvo.tarifa > 0) base.tarifa = salvo.tarifa;
          if (salvo.leituras && typeof salvo.leituras === "object") {
            Object.keys(salvo.leituras).forEach(function (m) {
              base.leituras[m] = Object.assign({}, base.leituras[m] || {}, salvo.leituras[m]);
            });
          }
        }
      }
    } catch (e) {
      console.warn("Não foi possível ler o armazenamento local:", e);
    }

    return base;
  }

  function salvar() {
    try {
      localStorage.setItem(CHAVE, JSON.stringify(estado));
    } catch (e) {
      toast("Não foi possível salvar no aparelho.");
    }
  }

  /* ---------------- datas ---------------- */

  function mesDeHoje() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
  }

  function partes(mes) {
    var p = String(mes).split("-");
    return { ano: Number(p[0]), mes: Number(p[1]) };
  }

  function somarMes(mes, delta) {
    var p = partes(mes);
    var d = new Date(p.ano, p.mes - 1 + delta, 1);
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
  }

  function rotuloMes(mes) {
    var p = partes(mes);
    var nome = MESES_PT[p.mes - 1] || mes;
    return nome.charAt(0).toUpperCase() + nome.slice(1) + " de " + p.ano;
  }

  function rotuloCurto(mes) {
    var p = partes(mes);
    var nome = MESES_PT[p.mes - 1] || mes;
    return nome.slice(0, 3) + "/" + p.ano;
  }

  /* ---------------- leituras ---------------- */

  function leitura(mes, apto) {
    var doMes = estado.leituras[mes];
    if (!doMes) return null;
    var v = doMes[apto];
    return typeof v === "number" && isFinite(v) ? v : null;
  }

  function anterior(mes, apto) {
    var m = somarMes(mes, -1);
    for (var i = 0; i < 36; i++) {
      var v = leitura(m, apto);
      if (v !== null) return { valor: v, mes: m };
      m = somarMes(m, -1);
    }
    return null;
  }

  function tarifa() {
    var v = Number(estado.tarifa);
    return isFinite(v) && v > 0 ? v : 0.95;
  }

  /* ---------------- cálculo ---------------- */

  function calcular(apto) {
    var atual = leitura(mesAtual, apto);
    var ant = anterior(mesAtual, apto);
    var ref = ant ? ant.valor : null;
    var consumo = (atual !== null && ref !== null) ? atual - ref : null;

    return {
      atual: atual,
      anterior: ref,
      mesAnterior: ant ? ant.mes : null,
      consumo: consumo,
      valor: consumo !== null ? consumo * tarifa() : null,
      reduzida: consumo !== null && consumo < 0
    };
  }

  function totais() {
    var kwh = 0, reais = 0, contados = 0, lidos = 0;
    APTOS.forEach(function (a) {
      var c = calcular(a);
      if (c.atual !== null) lidos++;
      if (c.consumo !== null) { kwh += c.consumo; reais += c.valor; contados++; }
    });
    return { kwh: kwh, reais: reais, contados: contados, lidos: lidos };
  }

  /* ---------------- elementos ---------------- */

  var el = {
    lista: document.getElementById("lista"),
    mesLabel: document.getElementById("mes-rotulo"),
    inputMes: document.getElementById("input-mes"),
    inputTarifa: document.getElementById("input-tarifa"),
    totalKwh: document.getElementById("total-kwh"),
    totalReais: document.getElementById("total-reais"),
    aviso: document.getElementById("aviso"),
    historico: document.getElementById("historico"),
    historicoLista: document.getElementById("historico-lista")
  };

  /* ---------------- render ---------------- */

  function construirLinhas() {
    var frag = document.createDocumentFragment();

    APTOS.forEach(function (apto) {
      var li = document.createElement("li");
      li.className = "row";
      li.dataset.apto = String(apto);

      li.innerHTML =
        '<div class="row__apto"><b>' + apto + '</b><small>' + (SEED.seriais[apto] || "") + '</small></div>' +
        '<div class="row__anterior"><span data-campo="anterior">—</span><small data-campo="ref"></small></div>' +
        '<input class="leitura" type="text" inputmode="numeric" autocomplete="off" ' +
        'enterkeyhint="next" placeholder="0000" aria-label="Leitura atual do apartamento ' + apto + '">' +
        '<div class="row__numeros">' +
        '<span class="row__kwh" data-campo="kwh">—</span>' +
        '<span class="row__valor" data-campo="valor">—</span>' +
        '</div>';

      frag.appendChild(li);
    });

    el.lista.innerHTML = "";
    el.lista.appendChild(frag);
  }

  function render() {
    el.mesLabel.textContent = rotuloMes(mesAtual);
    el.inputMes.value = mesAtual;
    el.inputTarifa.value = decimal.format(tarifa()).replace(/\u00a0/g, " ");

    var linhas = el.lista.querySelectorAll(".row");

    linhas.forEach(function (li) {
      var apto = Number(li.dataset.apto);
      var c = calcular(apto);

      var campoAnterior = li.querySelector('[data-campo="anterior"]');
      var campoRef = li.querySelector('[data-campo="ref"]');
      var campoKwh = li.querySelector('[data-campo="kwh"]');
      var campoValor = li.querySelector('[data-campo="valor"]');
      var input = li.querySelector(".leitura");

      campoAnterior.textContent = c.anterior === null ? "—" : inteiro.format(c.anterior);
      campoRef.textContent = c.mesAnterior
        ? (c.mesAnterior === somarMes(mesAtual, -1) ? "kWh" : "de " + rotuloCurto(c.mesAnterior))
        : "sem base";

      if (document.activeElement !== input) {
        input.value = c.atual === null ? "" : String(c.atual);
      }

      li.classList.toggle("row--erro", c.reduzida);
      li.classList.toggle("row--vazio", c.consumo === null);

      campoKwh.textContent = c.consumo === null ? "—" : inteiro.format(c.consumo);
      campoValor.textContent = c.valor === null ? "—" : moeda.format(c.valor);

      if (c.reduzida) {
        li.title = "Leitura menor que a anterior. Confira o valor.";
      } else {
        li.removeAttribute("title");
      }
    });

    var t = totais();
    el.totalKwh.textContent = inteiro.format(t.kwh) + " kWh";
    el.totalReais.textContent = moeda.format(t.reais);

    renderAviso(t);
    renderHistorico();
  }

  function renderAviso(t) {
    var temMesAnterior = Object.keys(estado.leituras[mesAtual] || {}).length > 0;

    if (!temMesAnterior) {
      var base = null;
      APTOS.some(function (a) {
        var r = anterior(mesAtual, a);
        if (r) { base = r.mes; return true; }
        return false;
      });

      el.aviso.hidden = false;
      el.aviso.className = "notice notice--info";
      el.aviso.textContent = base
        ? "Este mês ainda está em branco. A leitura anterior vem de " + rotuloCurto(base) + "."
        : "Este mês ainda está em branco.";
      return;
    }

    var negativos = 0;
    APTOS.forEach(function (a) { if (calcular(a).reduzida) negativos++; });

    if (negativos > 0) {
      el.aviso.hidden = false;
      el.aviso.className = "notice";
      el.aviso.textContent = negativos === 1
        ? "1 apartamento está com leitura menor que a anterior. Confira antes de cobrar."
        : negativos + " apartamentos estão com leitura menor que a anterior. Confira antes de cobrar.";
      return;
    }

    if (t.lidos > 0 && t.lidos < APTOS.length) {
      el.aviso.hidden = false;
      el.aviso.className = "notice notice--info";
      el.aviso.textContent = t.lidos + " de " + APTOS.length + " apartamentos lidos.";
      return;
    }

    el.aviso.hidden = true;
  }

  function renderHistorico() {
    var meses = Object.keys(estado.leituras)
      .filter(function (m) { return Object.keys(estado.leituras[m]).length > 0; })
      .sort()
      .reverse();

    if (meses.length < 2) { el.historico.hidden = true; return; }

    el.historico.hidden = false;
    var html = "";

    meses.forEach(function (m) {
      var kwh = 0, reais = 0, aptos = 0;
      APTOS.forEach(function (a) {
        var c = calcularPara(m, a);
        if (c.consumo !== null) { kwh += c.consumo; reais += c.valor; aptos++; }
      });

      var resumo = aptos === 0
        ? "primeira leitura, sem base para comparar"
        : inteiro.format(kwh) + " kWh · " + moeda.format(reais) +
          (aptos < APTOS.length ? " · " + aptos + "/" + APTOS.length : "");

      html += '<li class="' + (m === mesAtual ? "is-atual" : "") + '">' +
        '<span class="historico__mes">' + rotuloMes(m) + '</span>' +
        '<span>' + resumo + "</span></li>";
    });

    el.historicoLista.innerHTML = html;
  }

  function calcularPara(mes, apto) {
    var atual = leitura(mes, apto);
    var ant = null;
    var m = somarMes(mes, -1);
    for (var i = 0; i < 36; i++) {
      var v = leitura(m, apto);
      if (v !== null) { ant = v; break; }
      m = somarMes(m, -1);
    }
    var consumo = (atual !== null && ant !== null) ? atual - ant : null;
    return { consumo: consumo, valor: consumo !== null ? consumo * tarifa() : null };
  }

  /* ---------------- eventos ---------------- */

  el.lista.addEventListener("input", function (ev) {
    var input = ev.target.closest(".leitura");
    if (!input) return;

    var li = input.closest(".row");
    var apto = Number(li.dataset.apto);

    var digitos = input.value.replace(/\D/g, "").slice(0, 8);
    if (digitos !== input.value) input.value = digitos;

    if (!estado.leituras[mesAtual]) estado.leituras[mesAtual] = {};

    if (digitos === "") {
      delete estado.leituras[mesAtual][apto];
    } else {
      estado.leituras[mesAtual][apto] = Number(digitos);
    }

    var c = calcular(apto);
    li.querySelector('[data-campo="kwh"]').textContent = c.consumo === null ? "—" : inteiro.format(c.consumo);
    li.querySelector('[data-campo="valor"]').textContent = c.valor === null ? "—" : moeda.format(c.valor);
    li.classList.toggle("row--erro", c.reduzida);
    li.classList.toggle("row--vazio", c.consumo === null);

    var t = totais();
    el.totalKwh.textContent = inteiro.format(t.kwh) + " kWh";
    el.totalReais.textContent = moeda.format(t.reais);

    salvar();
    renderAviso(t);
  });

  el.lista.addEventListener("keydown", function (ev) {
    if (ev.key !== "Enter") return;
    var input = ev.target.closest(".leitura");
    if (!input) return;
    ev.preventDefault();
    var proximo = input.closest(".row").nextElementSibling;
    if (proximo) proximo.querySelector(".leitura").focus();
    else input.blur();
  });

  el.lista.addEventListener("focus", function (ev) {
    var input = ev.target.closest && ev.target.closest(".leitura");
    if (!input) return;
    // seleciona o número ao focar para digitar por cima, sem atraso (evita corrida com a digitação)
    try { input.setSelectionRange(0, input.value.length); } catch (e) {}
  }, true);

  // com o teclado aberto, encolhe a barra de baixo para não cobrir a linha em edição
  el.lista.addEventListener("focusin", function (ev) {
    if (ev.target.closest(".leitura")) document.body.classList.add("tem-foco");
  });

  el.lista.addEventListener("focusout", function () {
    document.body.classList.remove("tem-foco");
  });

  window.addEventListener("scroll", function () {
    if (document.body.classList.contains("tem-foco")) {
      var ativo = document.activeElement;
      if (!ativo || !ativo.classList || !ativo.classList.contains("leitura")) {
        document.body.classList.remove("tem-foco");
      }
    }
  }, { passive: true });

  document.getElementById("btn-mes-ant").addEventListener("click", function () {
    mesAtual = somarMes(mesAtual, -1);
    render();
  });

  document.getElementById("btn-mes-prox").addEventListener("click", function () {
    mesAtual = somarMes(mesAtual, 1);
    render();
  });

  el.inputMes.addEventListener("change", function () {
    if (/^\d{4}-\d{2}$/.test(el.inputMes.value)) {
      mesAtual = el.inputMes.value;
      render();
    }
  });

  el.inputTarifa.addEventListener("input", function () {
    el.inputTarifa.value = el.inputTarifa.value.replace(/[^\d.,]/g, "");
  });

  el.inputTarifa.addEventListener("change", function () {
    var bruto = el.inputTarifa.value.trim();
    var v;
    if (bruto.indexOf(",") >= 0) {
      v = Number(bruto.replace(/\./g, "").replace(",", "."));
    } else {
      v = Number(bruto);
    }
    if (isFinite(v) && v > 0 && v < 100) {
      estado.tarifa = Math.round(v * 10000) / 10000;
      salvar();
    }
    render();
  });

  /* ---------------- ações ---------------- */

  function baixar(nome, texto, tipo) {
    var blob = new Blob([texto], { type: tipo || "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = nome;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  function nomeArquivo() {
    return "leituras-" + mesAtual;
  }

  document.getElementById("btn-csv").addEventListener("click", function () {
    var linhas = ["Apartamento;Serial;Leitura anterior;Leitura atual;Consumo (kWh);Tarifa (R$/kWh);Valor (R$)"];

    APTOS.forEach(function (apto) {
      var c = calcular(apto);
      linhas.push([
        apto,
        SEED.seriais[apto] || "",
        c.anterior === null ? "" : c.anterior,
        c.atual === null ? "" : c.atual,
        c.consumo === null ? "" : c.consumo,
        decimal.format(tarifa()),
        c.valor === null ? "" : decimal.format(c.valor)
      ].join(";"));
    });

    var t = totais();
    linhas.push(["TOTAL", "", "", "", t.kwh, "", decimal.format(t.reais)].join(";"));

    baixar(nomeArquivo() + ".csv", "\ufeff" + linhas.join("\r\n"), "text/csv;charset=utf-8");
    toast("Planilha do mês baixada.");
  });

  document.getElementById("btn-whatsapp").addEventListener("click", function () {
    var blocos = [];

    APTOS.forEach(function (apto) {
      var c = calcular(apto);
      if (c.consumo === null) return;

      blocos.push(
        "Apto " + apto + " — Energia " + rotuloMes(mesAtual).split(" de ")[0] + "\n" +
        "Leitura atual: " + inteiro.format(c.atual) + " | Anterior: " + inteiro.format(c.anterior) + "\n" +
        "Conta: (" + inteiro.format(c.atual) + " - " + inteiro.format(c.anterior) + ") = " +
        inteiro.format(c.consumo) + " kWh × " + decimal.format(tarifa()) + " = " + moeda.format(c.valor)
      );
    });

    if (!blocos.length) { toast("Nenhuma leitura preenchida ainda."); return; }

    var t = totais();
    blocos.push("TOTAL — " + inteiro.format(t.kwh) + " kWh · " + moeda.format(t.reais));

    copiar(blocos.join("\n\n"));
  });

  function copiar(texto) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).then(
        function () { toast("Mensagens copiadas."); },
        function () { fallbackCopiar(texto); }
      );
    } else {
      fallbackCopiar(texto);
    }
  }

  function fallbackCopiar(texto) {
    var ta = document.createElement("textarea");
    ta.value = texto;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); toast("Mensagens copiadas."); }
    catch (e) { toast("Não deu para copiar."); }
    ta.remove();
  }

  /* ---------------- painel de ajustes ---------------- */

  var dlg = document.getElementById("dlg-ajustes");

  document.getElementById("btn-ajustes").addEventListener("click", function () {
    dlg.showModal();
  });

  document.getElementById("btn-exportar").addEventListener("click", function () {
    var pacote = {
      app: "leituras-energia",
      versao: 1,
      exportadoEm: new Date().toISOString(),
      tarifa: estado.tarifa,
      leituras: estado.leituras
    };
    baixar("leituras-backup-" + new Date().toISOString().slice(0, 10) + ".json",
      JSON.stringify(pacote, null, 2), "application/json");
    toast("Backup gerado.");
  });

  document.getElementById("input-importar").addEventListener("change", function (ev) {
    var arquivo = ev.target.files && ev.target.files[0];
    if (!arquivo) return;

    var leitor = new FileReader();
    leitor.onload = function () {
      try {
        var dados = JSON.parse(leitor.result);
        if (!dados || typeof dados !== "object" || !dados.leituras) {
          throw new Error("formato");
        }

        Object.keys(dados.leituras).forEach(function (m) {
          estado.leituras[m] = Object.assign({}, estado.leituras[m] || {}, dados.leituras[m]);
        });

        if (typeof dados.tarifa === "number" && dados.tarifa > 0) estado.tarifa = dados.tarifa;

        salvar();
        render();
        toast("Backup carregado.");
      } catch (e) {
        toast("Arquivo inválido.");
      }
    };
    leitor.readAsText(arquivo);
    ev.target.value = "";
  });

  document.getElementById("btn-limpar-mes").addEventListener("click", function () {
    if (!estado.leituras[mesAtual]) { toast("Este mês já está vazio."); return; }
    if (!confirm("Apagar as leituras de " + rotuloMes(mesAtual) + "?")) return;

    delete estado.leituras[mesAtual];
    salvar();
    render();
    dlg.close();
    toast("Mês apagado.");
  });

  /* ---------------- toast ---------------- */

  var toastEl = null, toastTimer = null;

  function toast(msg) {
    if (!toastEl) {
      toastEl = document.createElement("div");
      toastEl.className = "toast";
      toastEl.setAttribute("role", "status");
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    requestAnimationFrame(function () { toastEl.classList.add("is-on"); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove("is-on"); }, 2400);
  }

  /* ---------------- início ---------------- */

  construirLinhas();
  render();

  // colocar o mês mais recente com dados em foco se o mês corrente estiver vazio
  if (!estado.leituras[mesAtual] || !Object.keys(estado.leituras[mesAtual]).length) {
    var comDados = Object.keys(estado.leituras)
      .filter(function (m) { return Object.keys(estado.leituras[m]).length > 0; })
      .sort();
    if (comDados.length && comDados[comDados.length - 1] > mesAtual) {
      mesAtual = comDados[comDados.length - 1];
      render();
    }
  }

  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("sw.js").catch(function () {});
    });
  }
})();
