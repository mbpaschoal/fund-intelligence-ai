(() => {
  "use strict";

  const months = 12;
  const profiles = {
    // Synthetic v7 internal-build scenarios, evaluation/pilot/value.json.
    bank: { volume: 900, minutes: 20, hourly: 95, initial: 17500, monthly: 2600, manual: 48, limit: 35000 },
    office: { volume: 180, minutes: 15, hourly: 70, initial: 4200, monthly: 550, manual: 35, limit: 5000 },
  };

  const fields = {
    volume: { min: 0, max: 100000, integer: true },
    adoption: { min: 0, max: 100 },
    minutes: { min: -480, max: (profile) => profile.manual },
    hourly: { min: 0, max: 5000 },
    conversion: { min: 0, max: 100 },
    initial: { min: 0, max: 5000000 },
    monthly: { min: 0, max: 1000000 },
  };

  function bounds(key, profile) {
    const field = fields[key];
    return [field.min, typeof field.max === "function" ? field.max(profile) : field.max];
  }

  function defaults(org) {
    const { volume, minutes, hourly, initial, monthly } = profiles[org];
    return {
      volume: String(volume), adoption: "70", minutes: String(minutes),
      hourly: String(hourly), conversion: "50", initial: String(initial),
      monthly: String(monthly),
    };
  }

  function parseField(key, raw, profile) {
    const number = /^[+-]?\d+(?:[.,]\d{1,2})?$/;
    if (typeof raw !== "string" || raw.length > 16 || !number.test(raw.trim())) return null;
    const value = Number(raw.trim().replace(",", "."));
    const [min, max] = bounds(key, profile);
    if (!Number.isFinite(value) || value < min || value > max) return null;
    if (fields[key].integer && (!Number.isInteger(value) || /[.,]/.test(raw))) return null;
    return value === 0 ? 0 : value;
  }

  function economics(input) {
    const hours = input.volume * (input.adoption / 100) * input.minutes * months / 60;
    const capacity = hours * input.hourly;
    const benefit = capacity >= 0 ? capacity * (input.conversion / 100) : capacity;
    const cost = input.initial + months * input.monthly;
    const net = benefit - cost;
    const monthlyNet = benefit / months - input.monthly;
    const roi = cost === 0 ? null : net / cost;
    // Use the v7 precision for the comparison and treat negative zero as zero.
    const fixed = (value) => value === null ? null : Number(value.toFixed(6)) || 0;
    const payback = fixed(monthlyNet) > 0
      ? input.initial / monthlyNet
      : input.initial === 0 && fixed(monthlyNet) === 0 ? 0 : null;
    return Object.fromEntries(Object.entries({
      hours, capacity, benefit, cost, net, monthlyNet, roi, payback,
    }).map(([key, value]) => [key, fixed(value)]));
  }

  function calc(org, raw) {
    const profile = profiles[org];
    const baseRaw = defaults(org);
    const keys = Object.keys(fields);
    const base = economics(Object.fromEntries(keys.map((key) => [key, Number(baseRaw[key])])));
    const assumptions = Object.fromEntries(keys.map((key) => [key, parseField(key, raw?.[key], profile)]));
    const errors = keys.filter((key) => assumptions[key] === null);
    const downsideLimit = profile.limit;
    if (errors.length) {
      return { valid: false, canExpand: false, base, custom: null, conservative: null, downsideLimit, errors };
    }

    const custom = economics(assumptions);
    const conservativeAssumptions = {
      ...assumptions,
      volume: Math.floor(assumptions.volume * 0.75),
      adoption: Math.max(0, assumptions.adoption - 25),
      minutes: assumptions.minutes - 5,
      conversion: Math.max(0, assumptions.conversion - 15),
    };
    const conservative = economics(conservativeAssumptions);
    const gates = {
      benefit: custom.benefit > 0,
      nonnegative: custom.net >= 0,
      payback: custom.payback !== null && custom.payback <= months,
      downside: conservative.net >= -downsideLimit,
    };
    return {
      valid: true, canExpand: Object.values(gates).every(Boolean), base, custom,
      conservative, downsideLimit, errors, gates, assumptions, conservativeAssumptions,
    };
  }

  const copy = {
    pt: {
      title: "Custo e retorno em 12 meses",
      intro: "Compare seu cenário com a referência do ensaio v7. Todos os valores em reais (BRL) são estimativas.",
      legend: "Premissas editáveis",
      decimal: "Use até duas casas decimais, com vírgula ou ponto, sem separador de milhar.",
      labels: {
        volume: "Itens elegíveis por mês", adoption: "Adesão (% dos itens)",
        minutes: "Minutos líquidos poupados por item", hourly: "Custo-hora (BRL)",
        conversion: "Capacidade convertida em redução de custo (%)",
        initial: "Investimento inicial (BRL)", monthly: "Custo recorrente mensal (BRL)",
      },
      minutes: "Inclui revisão humana e retrabalho. Use um valor negativo se o fluxo ficar mais lento.",
      range: ([min, max]) => `De ${min} a ${max}.`,
      integers: "Use números inteiros.",
      rangeError: "Informe um valor no formato e na faixa indicados.",
      baseline: "Base v7",
      custom: "Seu cenário",
      metric: "Indicador",
      metrics: {
        hours: "Horas liberadas", capacity: "Valor da capacidade", benefit: "Benefício realizável",
        cost: "Custo total", net: "Saldo líquido", roi: "ROI potencial", payback: "Retorno em meses",
      },
      undefinedRoi: "Não calculado (custo zero)",
      noPayback: "Sem retorno",
      invalidCell: "—",
      invalid: "Corrija os campos marcados para recalcular e exportar.",
      downside: (net, limit) => `O saldo líquido no cenário conservador é ${net}. A perda máxima aceita é ${limit}.`,
      passed: "O cenário atende aos critérios econômicos",
      blocked: "Critérios econômicos pendentes",
      rules: "A expansão exige benefício realizável acima de zero, saldo líquido igual ou maior que zero, retorno em até 12 meses e perda conservadora dentro do limite do perfil. A revisão e os controles operacionais também precisam passar.",
      failures: {
        benefit: "benefício realizável igual ou inferior a zero",
        nonnegative: "saldo líquido abaixo de zero",
        payback: "sem retorno em até 12 meses",
        downside: "perda conservadora acima do limite",
      },
      summary: "Como calculamos",
      notes: [
        "Horas liberadas = itens por mês × adesão × minutos líquidos × 12 ÷ 60. O custo-hora atribui um valor a essas horas. Para estimar benefício, a conversão supõe redução de parte das horas extras pagas. Uma perda de capacidade entra pelo custo integral.",
        "O custo inicial inclui implantação, integração e treinamento. O recorrente inclui infraestrutura, manutenção, supervisão e suporte. O ROI divide o saldo líquido pelo custo total. O prazo de retorno divide o investimento inicial pelo benefício mensal menos o custo mensal, quando há margem. Sem investimento e com margem zero, o prazo é zero.",
        "O conservador usa 75% do volume, arredondado para baixo, com 25 pontos percentuais a menos de adesão, 5 minutos a menos de ganho e 15 pontos percentuais a menos de conversão. Adesão e conversão têm piso zero. Os custos são os mesmos do cenário editado.",
        "As premissas vêm do cenário de implantação interna do ensaio v7 (evaluation/pilot/value.json). Os tempos, os custos e a conversão são premissas sintéticas. O cálculo é feito no navegador.",
      ],
    },
    en: {
      title: "12-month cost and return",
      intro: "Compare your scenario with the v7 rehearsal baseline. All amounts in Brazilian reais (BRL) are estimates.",
      legend: "Editable assumptions",
      decimal: "Use up to two decimal places with a comma or period and no thousands separator.",
      labels: {
        volume: "Eligible items per month", adoption: "Adoption (% of items)",
        minutes: "Net minutes saved per item", hourly: "Hourly cost (BRL)",
        conversion: "Capacity converted to cost savings (%)",
        initial: "Initial investment (BRL)", monthly: "Monthly recurring cost (BRL)",
      },
      minutes: "Includes human review and rework. Enter a negative value if the workflow takes longer.",
      range: ([min, max]) => `From ${min} to ${max}.`,
      integers: "Use whole numbers.",
      rangeError: "Check the required format and enter a value within the stated range.",
      baseline: "v7 baseline",
      custom: "Your scenario",
      metric: "Metric",
      metrics: {
        hours: "Hours saved", capacity: "Capacity value", benefit: "Realizable benefit",
        cost: "Total cost", net: "Net benefit", roi: "Potential ROI", payback: "Payback in months",
      },
      undefinedRoi: "Unavailable (zero cost)",
      noPayback: "No payback",
      invalidCell: "—",
      invalid: "Correct the marked fields to recalculate and export.",
      downside: (net, limit) => `Net benefit in the conservative case is ${net}. The loss limit is ${limit}.`,
      passed: "The scenario meets the financial criteria",
      blocked: "Financial criteria still to meet",
      rules: "Expansion requires a positive realizable benefit, a nonnegative net benefit, payback within 12 months and a conservative loss within the profile limit. Review and operational controls must also pass.",
      failures: {
        benefit: "realizable benefit is zero or negative",
        nonnegative: "negative net benefit",
        payback: "no payback within 12 months",
        downside: "conservative loss exceeds limit",
      },
      summary: "How we calculate",
      notes: [
        "Hours saved = items per month × adoption × net minutes × 12 ÷ 60. Multiply those hours by the hourly cost to estimate the value of the time saved. The benefit assumes that some paid overtime can be avoided. Lost capacity counts at full labor cost.",
        "Initial cost includes implementation, integration and training. Recurring cost includes infrastructure, maintenance, oversight and support. ROI divides net benefit by total cost. Payback divides initial investment by monthly benefit less monthly cost when the margin is positive. With no investment and a zero margin, payback is zero.",
        "The conservative case uses 75% of volume, rounded down, with adoption 25 percentage points lower, 5 fewer minutes saved and conversion 15 percentage points lower. The minimum for adoption and conversion is zero. Costs match your scenario.",
        "These assumptions come from the internal build scenario in the v7 rehearsal (evaluation/pilot/value.json). Times, costs and conversion are synthetic assumptions. Calculations run in the browser.",
      ],
    },
  };

  function element(doc, tag, content, className) {
    const node = doc.createElement(tag);
    if (content !== undefined) node.textContent = content;
    if (className) node.className = className;
    return node;
  }

  function makeFields(doc, org, raw, language, number, baselineValue) {
    const fieldset = element(doc, "fieldset");
    const legend = element(doc, "legend", language.legend);
    const decimal = element(doc, "p", language.decimal, "economy-hint");
    decimal.id = "v-decimal";
    fieldset.setAttribute("aria-describedby", decimal.id);
    fieldset.append(legend, decimal);
    const grid = element(doc, "div", undefined, "economy-fields");
    fieldset.append(grid);
    const controls = Object.entries(fields).map(([key, field]) => {
      const row = element(doc, "div", undefined, "economy-field");
      const label = element(doc, "label", language.labels[key]);
      const input = element(doc, "input");
      const id = `v-${key}`;
      const limit = language.range(bounds(key, profiles[org]).map((n) => number.format(n)));
      const hintParts = [limit];
      if (field.integer) hintParts.push(language.integers);
      if (key === "minutes") hintParts.push(language.minutes);
      hintParts.push(`${language.baseline}: ${number.format(Number(baselineValue[key]))}.`);
      const hint = element(doc, "span", hintParts.join(" "), "economy-hint");
      hint.id = `${id}-hint`;
      const error = element(doc, "span", language.rangeError, "economy-error");
      error.id = `${id}-error`;
      error.hidden = true;
      label.htmlFor = id;
      input.id = id;
      input.type = "text";
      input.inputMode = field.integer ? "numeric" : key === "minutes" ? "text" : "decimal";
      input.autocomplete = "off";
      input.spellcheck = false;
      input.maxLength = 16;
      input.value = raw[key] ?? "";
      input.setAttribute("aria-describedby", hint.id);
      row.append(label, input, hint, error);
      grid.append(row);
      return { key, input, hint, error };
    });
    return { fieldset, controls };
  }

  function buildTable(doc, language) {
    const table = element(doc, "table");
    const caption = element(doc, "caption", language.title);
    const head = element(doc, "thead");
    const header = element(doc, "tr");
    for (const label of [language.metric, language.baseline, language.custom]) {
      const th = element(doc, "th", label);
      th.scope = "col";
      header.append(th);
    }
    head.append(header);
    const body = element(doc, "tbody");
    const cells = Object.entries(language.metrics).map(([key, label]) => {
      const row = element(doc, "tr");
      const name = element(doc, "th", label);
      name.scope = "row";
      const baseline = element(doc, "td");
      const current = element(doc, "td");
      row.append(name, baseline, current);
      body.append(row);
      return { key, baseline, current };
    });
    table.append(caption, head, body);
    return { table, cells };
  }

  const views = new WeakMap();

  function render(root, org, lang, raw, onchange) {
    const existing = views.get(root);
    if (existing?.org === org && existing.lang === lang && existing.raw === raw && root.contains(existing.fieldset)) {
      existing.onchange = onchange;
      existing.refresh();
      return;
    }
    if (existing) clearTimeout(existing.timer);

    const doc = root.ownerDocument;
    const locale = lang === "pt" ? "pt-BR" : "en";
    const language = copy[lang];
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 });
    const money = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL", currencyDisplay: "code" });
    const percentage = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 2 });
    const title = element(doc, "h2", language.title);
    const intro = element(doc, "p", language.intro, "economy-hint");
    const { fieldset, controls } = makeFields(doc, org, raw, language, number, defaults(org));
    const { table, cells } = buildTable(doc, language);
    const downside = element(doc, "p", undefined, "economy-downside");
    const gate = element(doc, "p", undefined, "economy-gate");
    const status = element(doc, "p", undefined, "economy-announcement");
    status.setAttribute("role", "status");
    const rules = element(doc, "p", language.rules, "economy-hint");
    const details = element(doc, "details");
    details.append(element(doc, "summary", language.summary));
    for (const note of language.notes) details.append(element(doc, "p", note, "economy-hint"));
    const results = element(doc, "div", undefined, "economy-results");
    results.append(table, downside, gate, status, rules);
    root.classList.add("economy");
    root.replaceChildren(title, intro, fieldset, results, details);

    function format(key, value) {
      if (key === "roi") return value === null ? language.undefinedRoi : percentage.format(value);
      if (key === "payback" && value === null) return language.noPayback;
      if (key === "hours" || key === "payback") return number.format(value);
      return money.format(value);
    }

    function refresh() {
      const result = calc(org, raw);
      let message = language.invalid;
      for (const { key, input, hint, error } of controls) {
        const invalid = result.errors.includes(key);
        error.hidden = !invalid;
        input.setAttribute("aria-invalid", String(invalid));
        input.setAttribute("aria-describedby", invalid ? `${hint.id} ${error.id}` : hint.id);
        if (input.value !== (raw[key] ?? "")) input.value = raw[key] ?? "";
      }
      for (const { key, baseline, current } of cells) {
        baseline.textContent = format(key, result.base[key]);
        current.textContent = result.valid ? format(key, result.custom[key]) : language.invalidCell;
      }
      downside.hidden = !result.valid;
      if (result.valid) {
        downside.textContent = language.downside(money.format(result.conservative.net), money.format(result.downsideLimit));
        const failures = Object.keys(result.gates).filter((name) => !result.gates[name]);
        const outcome = result.canExpand
          ? language.passed
          : `${language.blocked} (${failures.map((name) => language.failures[name]).join(", ")})`;
        message = `${language.metrics.net}: ${money.format(result.custom.net)}. ${outcome}.`;
      }
      if (gate.textContent !== message) gate.textContent = message;
      clearTimeout(view.timer);
      // Update results immediately. Announce one status after a brief pause in typing.
      view.timer = setTimeout(() => {
        if (status.textContent !== message) status.textContent = message;
      }, 250);
    }

    const view = { org, lang, raw, fieldset, refresh, onchange, timer: null };
    views.set(root, view);
    for (const { key, input } of controls) {
      input.addEventListener("input", () => {
        raw[key] = input.value;
        refresh();
        view.onchange();
      });
    }
    refresh();
  }

  function dispose(root) {
    clearTimeout(views.get(root)?.timer);
    views.delete(root);
  }
  window.Value8 = { defaults, calc, render, dispose };
})();
