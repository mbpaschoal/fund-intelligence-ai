"use strict";

const pt = {
  skip: "Ir para o conteúdo",
  navigation: "Navegação principal",
  home: "Início",
  overview: "Visão geral",
  audience: "Operações de investimento",
  hero: "O saldo do fundo fecha",
  question: "?",
  intro: "Confira se o saldo final de um fundo bate com o saldo inicial, os aportes, as distribuições e os ajustes. Quando houver diferença, investigue os documentos antes de fechar o período.",
  openLab: "Processar documentos",
  localLab: "Laboratório local",
  localLabDetail: "No navegador, edite e recalcule documentos sintéticos em texto. Execute a versão local com Streamlit para trabalhar também com PDF, imagem com OCR, planilhas, cadastro SQL, assistência local e exportação em Excel e PDF.",
  seeCases: "Ver exemplos",
  sampleStatement: "Extrato sintético",
  sampleExpected: "110,00",
  sampleClosing: "115,00",
  sampleDifference: "+5,00",
  examples: "Experimente com um fundo fictício",
  examplesIntro: "Cada exemplo abre um recorte por fundo, período e moeda. Os valores são sintéticos.",
  caseReview: "Investigar uma diferença",
  caseReviewText: "Veja de onde vêm o saldo esperado e os USD 5,00 a revisar.",
  caseMatch: "Conferir um saldo conciliado",
  caseMatchText: "Confira o ajuste negativo e o saldo de USD 132,00.",
  stepOne: "Escolha o recorte",
  stepOneText: "Separe fundo, período e moeda antes de conferir os movimentos.",
  stepTwo: "Abra as fontes",
  stepTwoText: "Compare os saldos e consulte a página e o trecho de onde veio cada valor.",
  stepThree: "Decida o próximo passo",
  stepThreeText: "Confirme a origem ou encaminhe a diferença para revisão. Baixe o registro da conciliação.",
  about: "Método, privacidade e execução local",
  pagesMode: "A trilha de exemplos v1 usa um relatório pré-calculado no GitHub Pages. O laboratório v6 recalcula os documentos de texto neste navegador.",
  localMode: "O Streamlit recalculou o relatório abaixo com os exemplos locais.",
  privacy: "A demonstração usa dados sintéticos. Os filtros ficam na sessão aberta e a exportação gera um arquivo no seu dispositivo.",
  limits: "Os movimentos entram no cálculo pela data de liquidação, no mesmo fundo, período e moeda. A amostra usa campos estruturados. A pessoa responsável confere o documento e decide como tratar a diferença.",
  method: "Caso, testes e limites",
  credits: "Créditos",
  code: "Código e instalação",
  pagesLabel: "GitHub Pages · Trilha pré-calculada",
  localLabel: "Streamlit local · Relatório recalculado",
  synthetic: "Dados sintéticos",
  labLabel: "Recálculo no navegador · v6.0",
  work: "Conciliação",
  workIntro: "Compare saldos por fundo, período e moeda.",
  report: "Relatório de conciliação",
  loading: "Carregando relatório sintético…",
  error: "O relatório está indisponível ou em um formato inválido. Tente carregar novamente.",
  retry: "Tentar novamente",
  emptyReport: "O relatório carregado está vazio.",
  emptyFilter: "Nenhum recorte corresponde aos filtros. Altere um filtro ou reinicie a seleção.",
  exampleMissing: "O exemplo escolhido está ausente neste relatório. Escolha outro recorte.",
  countOne: "1 recorte encontrado",
  countMany: "{n} recortes encontrados",
  fund: "Fundo",
  period: "Período",
  currency: "Moeda",
  all: "Todos",
  allCurrencies: "Todas",
  reset: "Reiniciar filtros",
  slices: "Recortes",
  ledger: "Composição do saldo",
  opening: "Saldo inicial",
  calls: "+ Aportes liquidados",
  distributions: "− Distribuições liquidadas",
  adjustments: "± Ajustes",
  expected: "Saldo esperado",
  closing: "Saldo do extrato",
  difference: "Diferença",
  differenceFormula: "Diferença = saldo do extrato − saldo esperado.",
  decision: "Decisão humana",
  review: "Divergência a revisar",
  match: "Saldos conciliados",
  reviewDetail: "Confronte o extrato com os movimentos liquidados. Confirme datas e valores antes de corrigir ou encaminhar a diferença.",
  matchDetail: "O saldo do extrato coincide com o cálculo deste recorte. Confirme as fontes antes de aprovar o fechamento.",
  seeSources: "Ver fontes",
  download: "Baixar JSON",
  exported: "Arquivo JSON preparado para download.",
  exportError: "Não foi possível preparar o arquivo. Tente baixar novamente.",
  sources: "Fontes do recorte",
  sourcesIntro: "Abra o trecho de cada documento sintético. Chamadas pendentes aparecem como fonte e ficam fora do saldo esperado.",
  noSources: "O relatório não inclui trechos para este recorte.",
  statement: "Extrato de capital",
  call: "Chamada de capital",
  distribution: "Distribuição",
  page: "Página",
};

const en = {
  skip: "Skip to content",
  navigation: "Main navigation",
  home: "Home",
  overview: "Overview",
  audience: "Investment operations",
  hero: "Does the fund balance tie out",
  question: "?",
  intro: "Check whether a fund’s closing balance ties out with its opening balance, capital calls, distributions and adjustments. When there is a difference, gather evidence before closing the period.",
  openLab: "Process documents",
  localLab: "Local lab",
  localLabDetail: "In the browser, edit and recalculate synthetic text documents. Run the local Streamlit edition to also work with PDFs, image OCR, spreadsheets, SQL records, local assistance, and Excel and PDF exports.",
  seeCases: "See examples",
  sampleStatement: "Synthetic statement",
  sampleExpected: "110.00",
  sampleClosing: "115.00",
  sampleDifference: "+5.00",
  examples: "Try it with a fictional fund",
  examplesIntro: "Each example opens a separate view by fund, period and currency. The amounts are synthetic.",
  caseReview: "Investigate a difference",
  caseReviewText: "Trace the expected balance and the USD 5.00 flagged for review.",
  caseMatch: "Check a matched balance",
  caseMatchText: "Review the negative adjustment and the USD 132.00 balance.",
  stepOne: "Select a view",
  stepOneText: "Choose a fund, period and currency before checking the movements.",
  stepTwo: "Open the sources",
  stepTwoText: "Compare the balances and see the page and excerpt that support each amount.",
  stepThree: "Decide what to do",
  stepThreeText: "Verify the source or escalate the difference for review. Download the reconciliation record.",
  about: "Method, privacy and local setup",
  pagesMode: "The v1 example walkthrough uses a precomputed report on GitHub Pages. The v6 lab recalculates text documents in this browser.",
  localMode: "Streamlit recalculated the report below using the local examples.",
  privacy: "This demo uses synthetic data. Filters stay in the open session and export creates a file on your device.",
  limits: "The calculation uses settled movements within the same fund, period and currency. The sample uses structured fields. The reviewer checks the document and decides how to handle the difference.",
  method: "Case, tests and limits",
  credits: "Credits",
  code: "Code and setup",
  pagesLabel: "GitHub Pages · Precomputed walkthrough",
  localLabel: "Local Streamlit · Recalculated report",
  synthetic: "Synthetic data",
  labLabel: "Browser recalculation · v6.0",
  work: "Reconciliation",
  workIntro: "Compare balances by fund, period and currency.",
  report: "Reconciliation report",
  loading: "Loading synthetic report…",
  error: "The report is unavailable or in an invalid format. Try loading it again.",
  retry: "Retry",
  emptyReport: "The loaded report is empty.",
  emptyFilter: "No views match these filters. Change a filter or reset the selection.",
  exampleMissing: "This example is missing from the report. Choose another view.",
  countOne: "1 matching view",
  countMany: "{n} matching views",
  fund: "Fund",
  period: "Period",
  currency: "Currency",
  all: "All",
  allCurrencies: "All",
  reset: "Reset filters",
  slices: "Views",
  ledger: "Balance breakdown",
  opening: "Opening balance",
  calls: "+ Settled capital calls",
  distributions: "− Settled distributions",
  adjustments: "± Adjustments",
  expected: "Expected balance",
  closing: "Statement balance",
  difference: "Difference",
  differenceFormula: "Difference = statement balance − expected balance.",
  decision: "Human decision",
  review: "Difference to review",
  match: "Balances match",
  reviewDetail: "Compare the statement with the settled movements. Check dates and amounts before making a correction or escalating the difference.",
  matchDetail: "The statement balance agrees with this calculation. Verify the sources before approving the close.",
  seeSources: "See sources",
  download: "Download JSON",
  exported: "JSON file prepared for download.",
  exportError: "The file could not be prepared. Try downloading it again.",
  sources: "Sources for this view",
  sourcesIntro: "Open the excerpt from each synthetic document. Pending calls appear as evidence and are excluded from the expected balance.",
  noSources: "The report has no excerpts for this view.",
  statement: "Capital statement",
  call: "Capital call",
  distribution: "Distribution",
  page: "Page",
};

const byId = (id) => document.getElementById(id);
const scopes = ["fund", "period", "currency"];
const amounts = ["opening", "calls", "distributions", "adjustments", "expected", "closing", "difference"];
const sourceKinds = ["statement", "call", "distribution"];
const local = window.localReport !== undefined;

let locale = "pt-BR";
let view = "home";
let report;
let phase = "";
let selected;
let pendingExample;
let missingExample = false;
let exportStatus = "";

function translate(key) {
  return (locale === "pt-BR" ? pt : en)[key];
}

function element(tag, content, className) {
  const node = document.createElement(tag);
  if (content !== undefined) node.textContent = content;
  if (className) node.className = className;
  return node;
}

function hasText(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function validSource(source) {
  return source && hasText(source.id) && hasText(source.text) && hasText(source.date)
    && Number.isInteger(source.page) && source.page > 0 && sourceKinds.includes(source.kind);
}

function validRow(row) {
  return row && scopes.every((key) => hasText(row[key])) && /^[A-Z]{3}$/.test(row.currency)
    && amounts.every((key) => typeof row[key] === "string" && /^-?\d+\.\d{2}$/.test(row[key]))
    && ["match", "review"].includes(row.status)
    && Array.isArray(row.sources) && row.sources.every(validSource)
    && row.sources.some((source) => source.kind === "statement");
}

function validate(payload) {
  if (!payload || payload.version !== "1.0" || payload.synthetic !== true
    || !Array.isArray(payload.rows) || !payload.rows.every(validRow)) {
    throw new TypeError("Invalid synthetic reconciliation report.");
  }
  const keys = payload.rows.map((row) => JSON.stringify(scopes.map((scope) => row[scope])));
  if (new Set(keys).size !== keys.length) throw new TypeError("Duplicate reconciliation view.");
  const sourceIds = payload.rows.flatMap((row) => row.sources.map((source) => source.id));
  if (new Set(sourceIds).size !== sourceIds.length) throw new TypeError("Duplicate source ID.");
  return payload;
}

function amountLabel(decimal) {
  const [whole, fractional] = decimal.replace(/^-/, "").split(".");
  const separator = locale === "pt-BR" ? "," : ".";
  const sign = decimal.startsWith("-") ? "−" : "";
  const formatted = new Intl.NumberFormat(locale).format(BigInt(whole));
  return sign + formatted + separator + fractional;
}

function scopeLabel(row) {
  return scopes.map((name) => row[name]).join(" · ");
}

function renderLanguage() {
  document.documentElement.lang = locale;
  document.querySelectorAll("[data-t]").forEach((node) => {
    node.textContent = translate(node.dataset.t);
  });
  document.querySelectorAll("[data-a]").forEach((node) => {
    node.setAttribute("aria-label", translate(node.dataset.a));
  });
  const language = byId("language");
  language.textContent = locale === "pt-BR" ? "EN" : "PT";
  language.lang = locale === "pt-BR" ? "en" : "pt-BR";
  language.setAttribute("aria-label", locale === "pt-BR" ? "Switch to English" : "Mudar para português");
  byId("mode").textContent = translate(local ? "localMode" : "pagesMode");
  renderMode();
  document.dispatchEvent(new Event("fund-language"));
  renderNotice();
  if (report) {
    scopes.forEach((key) => {
      byId(key).options[0].textContent = translate(key === "currency" ? "allCurrencies" : "all");
    });
    renderRows();
  }
}

function renderMode() {
  const modeLabel = translate(local ? "localLabel" : "pagesLabel");
  const version = report ? " · v" + report.version : "";
  byId("work-mode").textContent = modeLabel + version;
  const footerMode = view === "lab" ? translate("labLabel") : modeLabel + version;
  byId("footer-mode").textContent = translate("synthetic") + " · " + footerMode;
}

function renderNotice() {
  byId("notice").textContent = translate(phase) || "";
  byId("retry").hidden = phase !== "error";
  byId("report-content").hidden = !report || report.rows.length === 0;
}

function buildFilters() {
  scopes.forEach((key) => {
    const field = byId(key);
    const values = [...new Set(report.rows.map((row) => row[key]))];
    values.sort((left, right) => left.localeCompare(right, locale));
    const all = element("option", translate(key === "currency" ? "allCurrencies" : "all"));
    all.value = "";
    field.replaceChildren(all);
    values.forEach((value) => {
      const option = element("option", value);
      option.value = value;
      field.append(option);
    });
  });
}

function applyExample() {
  if (!pendingExample || !report) return;
  const period = pendingExample === "review" ? "2026-Q1" : "2026-Q2";
  const row = report.rows.find((item) => item.fund === "Aurora" && item.period === period && item.currency === "USD");
  pendingExample = undefined;
  missingExample = !row;
  if (!row) return;
  scopes.forEach((key) => {
    byId(key).value = row[key];
  });
}

function renderRows() {
  const filtered = report.rows.filter((row) => scopes.every((key) => !byId(key).value || byId(key).value === row[key]));
  const previous = selected;
  if (!filtered.includes(selected)) selected = filtered[0];
  const preserveSources = selected === previous ? [...byId("sources").querySelectorAll("details")].map((node) => node.open) : [];
  const activeRow = document.activeElement?.dataset.row;
  byId("count").textContent = missingExample
    ? translate("exampleMissing")
    : filtered.length === 0
      ? translate("emptyFilter")
      : translate(filtered.length === 1 ? "countOne" : "countMany").replace("{n}", filtered.length);
  const rows = byId("rows");
  rows.replaceChildren();
  filtered.forEach((row, index) => {
    const button = element("button", undefined, "slice");
    button.type = "button";
    button.dataset.row = String(index);
    button.setAttribute("aria-pressed", String(row === selected));
    button.append(element("strong", row.fund), element("span", row.period + " · " + row.currency), element("span", translate(row.status)));
    button.addEventListener("click", () => {
      if (selected === row) return;
      selected = row;
      exportStatus = "";
      rows.querySelector('[aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
      button.setAttribute("aria-pressed", "true");
      renderInvestigation([]);
      byId("investigation-title").focus();
    });
    rows.append(button);
    if (button.dataset.row === activeRow) button.focus();
  });
  if (selected !== previous) exportStatus = "";
  renderInvestigation(preserveSources);
}

function renderInvestigation(sourceStates) {
  byId("investigation").hidden = !selected;
  if (!selected) return;

  byId("scope").textContent = scopeLabel(selected);
  const lines = amounts.map((key) => {
    const difference = key === "difference";
    const line = element("div", undefined, difference ? "comparison delta " + selected.status : "");
    const value = amountLabel(selected[key]);
    line.append(element("dt", translate(key)), element("dd", selected.currency + " " + value));
    return line;
  });
  byId("amounts").replaceChildren(...lines);
  byId("decision-title").textContent = translate(selected.status);
  byId("decision-detail").textContent = translate(selected.status === "review" ? "reviewDetail" : "matchDetail");
  byId("export-status").textContent = translate(exportStatus) || "";

  const sources = selected.sources.map((source, index) => {
    const details = element("details");
    details.open = sourceStates[index] ?? index === 0;
    const summary = element("summary", translate(source.kind) + " · " + source.id);
    const meta = element("p", translate("page") + " " + source.page + " · " + source.date, "source-meta");
    const excerpt = element("blockquote", source.text);
    excerpt.dir = "auto";
    details.append(summary, meta, excerpt);
    return details;
  });
  byId("sources").replaceChildren(...(sources.length > 0 ? sources : [element("p", translate("noSources"))]));
}

async function loadReport(focusAfterRetry = false) {
  if (phase === "loading" || report) return;
  phase = "loading";
  renderNotice();
  if (focusAfterRetry) byId("work-title").focus();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  try {
    let payload = window.localReport;
    if (!local) {
      const response = await fetch("./report.json", {
        cache: "no-cache",
        credentials: "same-origin",
        mode: "same-origin",
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("HTTP " + response.status);
      payload = await response.json();
    }
    report = validate(payload);
  } catch {
    phase = "error";
    renderNotice();
    return;
  } finally {
    clearTimeout(timeout);
  }
  phase = report.rows.length ? "" : "emptyReport";
  buildFilters();
  applyExample();
  renderLanguage();
}

function showView(nextView) {
  view = nextView;
  byId("home").hidden = view !== "home";
  byId("work").hidden = view !== "work";
  byId("lab").hidden = view !== "lab";
  renderMode();
  document.querySelectorAll(".nav [data-view]").forEach((button) => {
    if (button.dataset.view === view) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  });
  byId({ home: "hero-title", work: "work-title", lab: "lab-title" }[view])?.focus();
  if (view === "work") {
    if (report) {
      applyExample();
      renderRows();
    } else {
      loadReport();
    }
  }
}

function download() {
  if (!selected) return;
  let url;
  try {
    const output = { version: report.version, synthetic: true, rows: [selected] };
    const file = new Blob([JSON.stringify(output, null, 2) + "\n"], { type: "application/json" });
    url = URL.createObjectURL(file);
    const link = element("a");
    link.href = url;
    link.download = "fund-intelligence-v" + report.version + ".json";
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    exportStatus = "exported";
  } catch {
    exportStatus = "exportError";
  } finally {
    if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  byId("export-status").textContent = translate(exportStatus);
}

// Fragment links also work in Streamlit's srcdoc iframe.
document.querySelectorAll('a[href^="#"]').forEach((link) => {
  link.addEventListener("click", (event) => {
    const target = byId(link.getAttribute("href").slice(1));
    if (!target) return;
    event.preventDefault();
    target.focus();
    target.scrollIntoView({ block: "start" });
  });
});

document.querySelectorAll("[data-view]").forEach((button) => {
  button.addEventListener("click", () => showView(button.dataset.view));
});
document.querySelectorAll("[data-example]").forEach((button) => {
  button.addEventListener("click", () => {
    pendingExample = button.dataset.example;
    exportStatus = "";
    showView("work");
  });
});
scopes.forEach((scope) => {
  byId(scope).addEventListener("change", () => {
    missingExample = false;
    renderRows();
  });
});
byId("language").addEventListener("click", () => {
  locale = locale === "pt-BR" ? "en" : "pt-BR";
  renderLanguage();
});
byId("retry").addEventListener("click", () => loadReport(true));
byId("reset").addEventListener("click", () => {
  scopes.forEach((key) => {
    byId(key).value = "";
  });
  selected = undefined;
  missingExample = false;
  exportStatus = "";
  renderRows();
});
byId("download").addEventListener("click", download);

renderLanguage();
