(() => {
  "use strict";

  const lab = document.getElementById("lab");
  const parts = ["adjustments", "gains", "fees", "expenses", "losses"];
  const fields = ["id", "kind", "fund", "investor", "currency", "period", "date"];
  const types = { statement: ["opening", "closing"], call: ["amount"], settlement: ["amount", "ref"], distribution: ["amount"] };
  const optionalMoney = [...parts, "commitment", "prior_called"];
  const idPattern = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$/;
  const duplicatePreset = [
    ["statement","HZ-Q1","2026-03-31",{opening:"75.00",closing:"71.00",expected_ids:"HZ-D1,HZ-D3"}],
    ["distribution","HZ-D1","2026-03-12",{amount:"4.00"}],
    ["distribution","HZ-D2","2026-03-12",{amount:"4.00"}],
  ];
  const partialPreset = [
    ["statement","AU-Q1","2026-03-31",{opening:"100.00",closing:"112.00",commitment:"250.00",prior_called:"0.00",gains:"5.00",fees:"3.00",expected_ids:"AU-C1,AU-P1,AU-D1"}],
    ["call","AU-C1","2026-03-05",{amount:"80.00"}],
    ["settlement","AU-P1","2026-03-19",{amount:"30.00",ref:"AU-C1"}],
    ["distribution","AU-D1","2026-03-20",{amount:"20.00"}],
    ["statement","AU-Q2","2026-06-30",{opening:"112.00",closing:"151.00",commitment:"250.00",expected_ids:"AU-P2,AU-D2",adjustments:"1.00"}],
    ["settlement","AU-P2","2026-04-07",{amount:"50.00",ref:"AU-C1"}],
    ["distribution","AU-D2","2026-05-25",{amount:"12.00"}],
    ["statement","AU-EUR-Q1","2026-03-31",{opening:"60.00",closing:"62.00",gains:"2.00"},"EUR"],
  ];

  const strings = {
    title: ["Laboratório de conciliação", "Reconciliation lab"],
    runtime: ["Recálculo no navegador · v6.0", "Browser recalculation · v6.0"],
    intro: ["Edite extratos, avisos de chamada, pagamentos e distribuições fictícios. Processe, confira a trilha por linha e revise o resultado.", "Edit fictional statements, call notices, payments and distributions. Process them, trace the source lines, and review the result."],
    partial: ["Chamada parcial", "Partial capital call"],
    duplicate: ["Possível duplicata", "Possible duplicate"],
    reset: ["Reiniciar", "Reset"],
    format: ["Campos aceitos", "Supported fields"],
    formatHelp: ["Uma linha por documento, com campos nome=valor separados por |. Use valores com duas casas decimais e ponto. Informe somente dados sintéticos. Limite de 200 documentos e 64 mil caracteres.", "Use one line per document, with name=value fields separated by |. Use a decimal point and two fractional digits. Use synthetic data only. Limit: 200 documents and 64,000 characters."],
    typeHelp: ["Um settlement referencia o ID de uma call. A chamada aumenta o volume chamado. Somente o pagamento entra no saldo de caixa. expected_ids é uma lista de IDs separada por vírgulas.", "A settlement references a call ID. A notice increases the called amount. The payment enters the cash balance. expected_ids is a comma-separated list of IDs."],
    documents: ["Documentos sintéticos em texto", "Synthetic text documents"],
    correction: ["Para testar uma correção, edite a linha no texto e recalcule. Confira o extrato antes de excluir uma possível duplicata.", "To test a correction, edit the line in the text and recalculate. Verify the statement before removing a possible duplicate."],
    process: ["Processar e recalcular", "Process and recalculate"],
    loaded: ["Exemplo carregado. Edite os documentos ou processe.", "Example loaded. Edit or process the documents."],
    dirty: ["Documentos alterados. Recalcule para revisar e exportar.", "Documents changed. Recalculate to review and export."],
    ready: ["Relatório calculado. Selecione um recorte para investigar.", "Report calculated. Select an account and quarter to investigate."],
    empty: ["Insira ao menos um documento.", "Enter at least one document."],
    limits: ["O tamanho dos documentos excede o limite.", "The documents exceed the size limit."],
    fields: ["Confira campos obrigatórios, repetidos ou desconhecidos.", "Check required, repeated, or unknown fields."],
    identifier: ["Confira os identificadores, que precisam ser únicos no conjunto.", "Check the identifiers. Each ID must be unique."],
    account: ["Confira o fundo, o investidor e a moeda (USD, EUR ou BRL).", "Check the fund, investor, and currency (USD, EUR or BRL)."],
    event: ["Confira a data, o trimestre e a data de fechamento do extrato.", "Check the date, quarter, and statement closing date."],
    monetary: ["Confira os valores monetários e seus sinais.", "Check the monetary amounts and their signs."],
    line: ["Linha", "Line"],
    scope: ["Fundo · investidor · moeda · período", "Fund · investor · currency · quarter"],
    balance: ["Composição do saldo", "Balance breakdown"],
    opening: ["Saldo inicial", "Opening balance"],
    closing: ["Saldo do extrato", "Statement balance"],
    calls: ["+ Pagamentos de chamadas", "+ Capital call payments"],
    distributions: ["− Distribuições", "− Paid distributions"],
    adjustments: ["± Ajustes", "± Adjustments"],
    gains: ["+ Ganhos", "+ Gains"],
    losses: ["− Perdas", "− Losses"],
    fees: ["− Taxas", "− Fees"],
    expenses: ["− Despesas", "− Expenses"],
    expected: ["Saldo esperado", "Expected balance"],
    difference: ["Diferença (extrato − esperado)", "Difference (statement − expected)"],
    commitment: ["Compromisso", "Commitment"],
    called: ["Chamado acumulado", "Cumulative called"],
    uncalled: ["Compromisso ainda não chamado", "Uncalled commitment"],
    outstanding: ["Chamadas em aberto", "Outstanding calls"],
    evidence: ["Evidências por linha", "Source lines"],
    decision: ["Revisão humana", "Human review"],
    match: ["Saldo e verificações em acordo", "Balance and checks agree"],
    caution: ["Verifique os documentos antes de decidir. Uma coincidência de valores sugere o que conferir.", "Check the documents before making a decision. Matching amounts suggest where to look."],
    note: ["Nota de revisão (opcional)", "Review note (optional)"],
    download: ["Baixar JSON do recorte", "Download JSON for this view"],
    downloaded: ["Arquivo preparado para download.", "File prepared for download."],
    exportError: ["Não foi possível preparar o arquivo.", "The file could not be prepared."],
    statement_missing: ["Falta extrato no recorte.", "This view has no statement."],
    statement_multiple: ["Há mais de um extrato no recorte.", "This view has multiple statements."],
    manifest_missing: ["Movimento do manifesto ausente", "Movement listed in the manifest is missing"],
    manifest_mismatch: ["Movimento do manifesto em outro recorte", "Movement listed in the manifest is outside this view"],
    settlement_unlinked: ["Pagamento vinculado a uma chamada ausente", "Payment references a missing call"],
    settlement_account_mismatch: ["Pagamento vinculado a outra conta ou moeda", "Payment references a different account or currency"],
    settlement_before_call: ["Pagamento anterior à chamada", "Payment predates the call"],
    call_partial: ["Chamada paga parcialmente", "Call partially paid"],
    call_pending: ["Chamada sem pagamento", "Call has no payment"],
    call_overpaid: ["Pagamentos excedem a chamada", "Payments exceed the call"],
    possible_duplicate: ["Possível duplicata com ID diferente", "Possible duplicate with a different ID"],
    balance_difference: ["Saldo do extrato diferente do cálculo.", "Statement balance differs from the calculated balance."],
    hypothesis_duplicate: ["Confira se a diferença corresponde à possível duplicata.", "Check whether the possible duplicate accounts for the difference."],
    hypothesis_outstanding: ["Confira se a diferença coincide com o valor em aberto.", "Check whether the difference matches the outstanding amount."],
    hypothesis_distribution: ["Confira se a diferença coincide com o total distribuído.", "Check whether the difference matches paid distributions."],
    hypothesis_call_payment: ["Confira se a diferença coincide com pagamentos de chamadas.", "Check whether the difference matches capital call payments."],
    hypothesis_fees: ["Confira se a diferença coincide com taxas ou despesas.", "Check whether fees or expenses account for the difference."],
    commitment_exceeded: ["Chamadas acumuladas excedem o compromisso.", "Cumulative calls exceed commitment."],
    commitment_changed: ["Compromisso mudou entre extratos consecutivos.", "Commitment changed between consecutive statements."],
    prior_called_discontinuity: ["Chamado anterior difere do acumulado observado.", "Prior calls differ from observed cumulative calls."],
    opening_discontinuity: ["Saldo inicial difere do saldo final anterior.", "Opening balance differs from the prior closing balance."],
    period_gap: ["Falta trimestre intermediário.", "There is a missing quarter."],
  };

  const language = () => document.documentElement.lang === "pt-BR" ? 0 : 1;
  const word = (key) => strings[key][language()];
  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const localText = (tag, key, className) => {
    const node = el(tag, word(key), className);
    node.dataset.labText = key;
    return node;
  };
  const button = (key, theme, action) => {
    const node = localText("button", key, "pill " + theme);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  };
  const cents = (value) => BigInt(value.replace(".", ""));
  const decimal = (value) => {
    if (value === null) return null;
    const digits = (value < 0n ? -value : value).toString().padStart(3, "0");
    return (value < 0n ? "-" : "") + digits.slice(0, -2) + "." + digits.slice(-2);
  };
  const account = (row) => JSON.stringify([row.fund, row.investor, row.currency]);
  const quarter = (date) => date.slice(0, 4) + "-Q" + Math.ceil(Number(date.slice(5, 7)) / 3);
  const quarterIndex = (period) => 4 * Number(period.slice(0, 4)) + Number(period.at(-1));
  const ledgerFields = ["opening", "calls", "distributions", ...parts, "expected", "closing", "difference"];
  const commitmentFields = ["commitment", "called", "uncalled", "outstanding"];

  function preset(name) {
    const partial = name === "partial";
    return (partial ? partialPreset : duplicatePreset).map(([kind,id,date,values,currency]) => Object.entries({
      id, kind, fund: partial ? "Aurora" : "Horizonte", investor: partial ? "Investidor A" : "Investidor B",
      currency: currency || (partial ? "USD" : "BRL"), period: quarter(date), date, ...values,
    }).map(([key,value]) => key + "=" + value).join(" | ")).join("\n");
  }

  function parse(text) {
    if (text.length > 64_000) throw { key: "limits" };
    const records = [];
    const ids = new Set();
    text.split(/\r?\n/).forEach((raw, index) => {
      if (!raw.trim()) return;
      if (records.length === 200) throw { key: "limits" };
      const fail = (key) => { throw { key, line: index + 1 }; };
      const row = Object.create(null);
      for (const part of raw.split("|")) {
        const match = /^([a-z_]+)=(.+)$/.exec(part.trim());
        if (!match || Object.hasOwn(row, match[1])) fail("fields");
        row[match[1]] = match[2].trim();
      }
      if (!Object.hasOwn(types, row.kind)) fail("fields");
      const required = [...fields, ...types[row.kind]];
      const allowed = new Set(row.kind === "statement" ? [...required, ...optionalMoney, "expected_ids"] : required);
      if (required.some((key) => !row[key]) || Object.keys(row).some((key) => !allowed.has(key))) fail("fields");
      if (!idPattern.test(row.id) || ids.has(row.id) || (row.ref && !idPattern.test(row.ref))) fail("identifier");
      if (![row.fund, row.investor].every((name) => /^[\p{L}\p{M}\p{N}][\p{L}\p{M}\p{N} ._'-]{0,119}$/u.test(name))
        || !["USD", "EUR", "BRL"].includes(row.currency)) fail("account");

      const day = new Date(row.date + "T00:00:00Z");
      if (!/^20\d{2}-\d{2}-\d{2}$/.test(row.date) || Number.isNaN(day.getTime()) || day.toISOString().slice(0,10) !== row.date
        || row.period !== quarter(row.date)) fail("event");
      if (row.kind === "statement" && !["03-31", "06-30", "09-30", "12-31"].includes(row.date.slice(5))) fail("event");

      const moneyKeys = row.kind === "statement" ? ["opening","closing",...optionalMoney] : ["amount"];
      for (const key of moneyKeys) {
        if (!Object.hasOwn(row, key)) continue;
        if (row[key] === "-0.00" || !/^-?(0|[1-9]\d{0,11})\.\d{2}$/.test(row[key])) fail("monetary");
        if (!["opening","closing","adjustments"].includes(key) && cents(row[key]) < 0n) fail("monetary");
      }
      if (row.amount && cents(row.amount) === 0n) fail("monetary");
      const manifest = row.expected_ids ? row.expected_ids.split(",").map((id) => id.trim()) : [];
      if (manifest.some((id) => !idPattern.test(id)) || new Set(manifest).size !== manifest.length) fail("identifier");
      ids.add(row.id);
      records.push({ ...row, manifest, line: index + 1, text: raw });
    });
    if (!records.length) throw { key: "empty" };
    return records;
  }

  function reconcile(records) {
    const ids = new Map(records.map((row) => [row.id, row]));
    const accounts = new Map();
    records.forEach((row) => {
      const key = account(row);
      if (!accounts.has(key)) accounts.set(key, new Map());
      const quarters = accounts.get(key);
      if (!quarters.has(row.period)) quarters.set(row.period, []);
      quarters.get(row.period).push(row);
    });
    return [...accounts.values()].flatMap((quarters) => reconcileAccount(quarters, ids));
  }

  function reconcileAccount(quarters, ids) {
    const openCalls = new Map();
    const duplicateRecords = new Map();
    let calledBasis = new Set();
    let previous;
    return [...quarters.entries()].sort(([left], [right]) => left.localeCompare(right)).map(([period, rows]) => {
      const basis = rows[0];
      const proof = new Set(rows);
      const alerts = [];
      const add = (code, ...related) => alerts.push({ code, ids: related.map((row) => row.id) });
      const statements = rows.filter((row) => row.kind === "statement");
      const statement = statements.length === 1 ? statements[0] : null;
      const value = (key) => statement?.[key] ? cents(statement[key]) : null;
      if (!statement) add(statements.length ? "statement_multiple" : "statement_missing", ...statements);
      const fingerprints = new Map();
      const duplicates = [];
      let calls = 0n;
      let distributions = 0n;
      let newCalled = 0n;

      for (const row of rows) {
        const keys = row.kind === "statement" ? [...types.statement, ...optionalMoney, "expected_ids"] : types[row.kind];
        const fingerprint = JSON.stringify([row.kind, row.date, ...keys.map((key) => row[key] || "")]);
        if (fingerprints.has(fingerprint)) {
          const original = fingerprints.get(fingerprint);
          add("possible_duplicate", original, row);
          duplicates.push(row);
          duplicateRecords.set(row.id, original);
          duplicateRecords.set(original.id, row);
        } else {
          fingerprints.set(fingerprint, row);
        }
        if (row.kind === "call") {
          openCalls.set(row.id, { notice: row, paid: 0n, evidence: [] });
          newCalled += cents(row.amount);
        }
        if (row.kind === "distribution") distributions += cents(row.amount);
      }

      for (const row of statements) {
        for (const identifier of row.manifest) {
          const movement = ids.get(identifier);
          if (!movement) alerts.push({ code: "manifest_missing", ids: [row.id, identifier] });
          else if (movement.kind === "statement" || account(movement) !== account(row) || movement.period !== period) {
            add("manifest_mismatch", row, movement);
          }
        }
      }

      for (const row of rows.filter((item) => item.kind === "settlement").sort((a,b) => a.date.localeCompare(b.date))) {
        const payment = cents(row.amount);
        calls += payment;
        const notice = ids.get(row.ref);
        if (!notice || notice.kind !== "call") add("settlement_unlinked", row);
        else if (account(notice) !== account(row)) add("settlement_account_mismatch", row);
        else if (row.date < notice.date) add("settlement_before_call", row, notice);
        else {
          const call = openCalls.get(notice.id);
          call.paid += payment;
          call.evidence.push(row);
          [notice, ...call.evidence].forEach((record) => proof.add(record));
          if (call.paid > cents(notice.amount)) add("call_overpaid", notice, ...call.evidence);
        }
      }

      let outstanding = 0n;
      for (const { notice, paid, evidence } of openCalls.values()) {
        const rest = cents(notice.amount) - paid;
        if (rest <= 0n) continue;
        outstanding += rest;
        add(paid ? "call_partial" : "call_pending", notice, ...evidence);
        [notice, ...evidence].forEach((row) => proof.add(row));
      }

      const contiguous = previous && quarterIndex(period) === quarterIndex(previous.period) + 1;
      const opening = value("opening");
      const closing = value("closing");
      const commitment = value("commitment");
      const prior = value("prior_called");
      const priorCalled = prior ?? (contiguous ? previous.called : null);
      const called = priorCalled === null ? null : priorCalled + newCalled;
      const uncalled = commitment === null || called === null ? null : commitment - called;
      if (previous && !contiguous) add("period_gap");
      if (contiguous && previous.statement) {
        proof.add(previous.statement);
        if (opening !== null && opening !== previous.closing) add("opening_discontinuity", previous.statement, statement);
        if (commitment !== null && previous.commitment !== null && commitment !== previous.commitment) add("commitment_changed", previous.statement, statement);
      }
      if (contiguous && prior !== null && previous.called !== null && prior !== previous.called) {
        add("prior_called_discontinuity", statement, ...calledBasis);
        calledBasis.forEach((record) => proof.add(record));
      }
      if (prior !== null) calledBasis = new Set([statement]);
      else if (!contiguous) calledBasis = new Set();
      if (called !== null) {
        rows.filter((record) => record.kind === "call").forEach((record) => calledBasis.add(record));
        calledBasis.forEach((record) => proof.add(record));
      }
      if (uncalled !== null && uncalled < 0n) add("commitment_exceeded", statement);
      for (const record of [...proof]) {
        const duplicate = duplicateRecords.get(record.id);
        if (!duplicate || alerts.some((alert) => alert.code === "possible_duplicate" && alert.ids.includes(record.id))) continue;
        proof.add(duplicate);
        add("possible_duplicate", record, duplicate);
      }
      const [adjustments, gains, fees, expenses, losses] = parts.map((key) => value(key) ?? 0n);
      const expected = opening === null ? null : opening + calls - distributions + adjustments + gains - fees - expenses - losses;
      const difference = expected === null ? null : closing - expected;
      if (difference) {
        add("balance_difference", statement);
        if (difference === outstanding) add("hypothesis_outstanding");
        if (difference === distributions) add("hypothesis_distribution");
        if (difference === -calls) add("hypothesis_call_payment");
        if ([fees, expenses, fees + expenses].includes(difference)) add("hypothesis_fees");
        for (const row of duplicates) {
          if ((row.kind === "distribution" && difference === cents(row.amount))
            || (row.kind === "settlement" && difference === -cents(row.amount))) add("hypothesis_duplicate", row);
        }
      }
      previous = { period, statement, closing, commitment, called };
      const amounts = { opening, calls, distributions, adjustments, gains, fees, expenses, losses, expected, closing,
        difference, commitment, called, uncalled, outstanding };
      return {
        fund: basis.fund, investor: basis.investor, currency: basis.currency, period,
        ...Object.fromEntries(Object.entries(amounts).map(([key, amount]) => [
          key, decimal(!statement && parts.includes(key) ? null : amount),
        ])),
        status: alerts.length ? "review" : "match", alerts,
        sources: [...proof].sort((a,b) => a.line - b.line)
          .map(({ id, kind, date, line, text }) => ({ id, kind, date, line, text })),
      };
    });
  }

  let rows = [];
  let message = { key: "loaded" };
  let revision = 0;

  const heading = localText("h1", "title");
  heading.id = "lab-title";
  heading.tabIndex = -1;
  const banner = el("header", undefined, "lab-heading");
  banner.append(localText("p", "runtime", "caption"), heading, localText("p", "intro"));
  const controls = el("div", undefined, "actions lab-actions");
  controls.append(button("partial", "secondary", () => loadPreset("partial")),
    button("duplicate", "secondary", () => loadPreset("duplicate")),
    button("reset", "secondary", () => {
      revision = 0;
      loadPreset("partial");
    }));
  const editor = el("section", undefined, "lab-card");
  const label = localText("label", "documents", "lab-label");
  label.htmlFor = "lab-text";
  const text = el("textarea");
  text.id = "lab-text";
  text.rows = 8;
  text.maxLength = 64_000;
  text.spellcheck = false;
  text.autocomplete = "off";
  text.setAttribute("aria-describedby", "lab-format");
  const format = el("details", undefined, "about lab-format");
  format.append(localText("summary", "format"));
  const formatHelp = localText("p", "formatHelp");
  formatHelp.id = "lab-format";
  format.append(formatHelp, el("p", fields.join(" · ")),
    el("p", "statement: opening, closing, adjustments, gains, fees, expenses, losses, commitment, prior_called, expected_ids"),
    el("p", "call: amount · settlement: amount, ref · distribution: amount"), localText("p", "typeHelp"));
  const feedback = el("p", undefined, "lab-feedback muted");
  feedback.setAttribute("role", "status");
  editor.append(controls, label, text, format, button("process", "primary", process), feedback);

  const results = el("section", undefined, "lab-results");
  results.hidden = true;
  const scope = localText("label", "scope", "lab-label");
  scope.htmlFor = "lab-scope";
  const selector = el("select", undefined, "lab-scope");
  selector.id = scope.htmlFor;
  selector.addEventListener("change", () => {
    note.value = "";
    exportFeedback.textContent = "";
    updateResult();
  });
  const grid = el("div", undefined, "lab-grid");
  const reportColumn = el("div", undefined, "lab-docs");
  const breakdown = el("section", undefined, "lab-card");
  const totals = el("dl", undefined, "lab-amounts");
  breakdown.append(localText("h2", "balance"), totals);
  const sources = el("section", undefined, "lab-card lab-sources");
  const excerpts = el("div");
  sources.append(localText("h2", "evidence"), excerpts);
  reportColumn.append(breakdown, sources);

  const decision = el("aside", undefined, "decision lab-decision");
  const alertList = el("ul");
  const equivalent = localText("p", "match");
  const commitment = el("dl", undefined, "lab-amounts");
  const reviewLabel = localText("label", "note", "lab-label");
  reviewLabel.htmlFor = "lab-note";
  const note = el("textarea");
  note.id = reviewLabel.htmlFor;
  note.rows = 3;
  note.maxLength = 300;
  note.autocomplete = "off";
  const exportFeedback = el("p", undefined, "export-status");
  exportFeedback.setAttribute("role", "status");
  decision.append(localText("h2", "decision"), localText("p", "caution"), equivalent, alertList, commitment,
    localText("p", "correction"), reviewLabel, note, button("download", "inverse", download), exportFeedback);
  grid.append(reportColumn, decision);
  results.append(scope, selector, grid);
  lab.append(banner, editor, results);
  text.addEventListener("input", () => invalidate("dirty"));
  document.addEventListener("fund-language", () => {
    lab.querySelectorAll("[data-lab-text]").forEach((node) => {
      node.textContent = word(node.dataset.labText);
    });
    feedback.textContent = notice();
    exportFeedback.textContent = "";
    if (!results.hidden) updateResult();
  });
  loadPreset("partial");

  function loadPreset(name) {
    text.value = preset(name);
    invalidate("loaded");
  }

  function invalidate(key) {
    rows = [];
    message = { key };
    results.hidden = true;
    note.value = "";
    exportFeedback.textContent = "";
    feedback.textContent = notice();
  }

  function notice() {
    const detail = word(message.key);
    return message.line ? word("line") + " " + message.line + " · " + detail : detail;
  }

  function process() {
    try {
      rows = reconcile(parse(text.value));
    } catch (error) {
      invalidate("fields");
      if (Object.hasOwn(strings, error.key)) message = error;
      feedback.textContent = notice();
      return;
    }
    revision += 1;
    message = { key: "ready" };
    note.value = "";
    exportFeedback.textContent = "";
    feedback.textContent = notice();
    selector.replaceChildren(...rows.map((row, index) => {
      const option = el("option", [row.fund, row.investor, row.currency, row.period].join(" · "));
      option.value = String(index);
      return option;
    }));
    results.hidden = false;
    updateResult();
    selector.focus();
  }

  function updateResult() {
    const row = rows[selector.selectedIndex];
    const openLines = new Set([...excerpts.querySelectorAll("details[open]")].map((node) => node.dataset.id));
    const amountLines = (keys) => keys.map((key) => {
      const line = el("div", undefined, key === "difference" ? "lab-difference" : undefined);
      const raw = row[key];
      const value = raw === null ? "—" : row.currency + " " + (language() === 0 ? raw.replace(".", ",") : raw);
      line.append(el("dt", word(key)), el("dd", value));
      return line;
    });
    totals.replaceChildren(...amountLines(ledgerFields));
    commitment.replaceChildren(...amountLines(commitmentFields));
    alertList.replaceChildren(...row.alerts.map(({code, ids}) => el("li", word(code) + (ids.length ? " · " + ids.join(", ") : ""))));
    equivalent.hidden = row.alerts.length > 0;
    excerpts.replaceChildren(...row.sources.map((source) => {
      const details = el("details");
      details.dataset.id = source.id;
      details.open = openLines.size ? openLines.has(source.id) : source.kind === "statement";
      details.append(el("summary", word("line") + " " + source.line + " · " + source.id + " · " + source.date),
        el("blockquote", source.text));
      return details;
    }));
  }

  function download() {
    const row = rows[selector.selectedIndex];
    if (!row) return;
    const report = { version: "6.0", synthetic: true, calculation: revision, reviewer_note: note.value.trim(), rows: [row] };
    let url;
    try {
      url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2) + "\n"], {type:"application/json"}));
      const link = el("a");
      link.href = url;
      link.download = "fund-intelligence-v6.0.json";
      link.hidden = true;
      document.body.append(link);
      link.click();
      link.remove();
      exportFeedback.textContent = word("downloaded");
    } catch {
      exportFeedback.textContent = word("exportError");
    } finally {
      if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  }
})();
