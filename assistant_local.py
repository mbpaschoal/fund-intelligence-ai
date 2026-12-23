"""Local suggestions and evidence-based answers for one synthetic account."""

from collections import Counter
from datetime import date
from decimal import Decimal
from functools import lru_cache
from math import log, sqrt
import re
import unicodedata

from ledger import ID, validate


MAX_TEXT_CHARS = 24_000
MAX_QUESTION_CHARS = 400
MAX_SOURCES = 256
CURRENCIES = {"BRL", "EUR", "USD"}
KINDS = {"statement", "call", "distribution", "settlement"}
MONEY_FIELDS = {
    "opening", "closing", "amount", "adjustments", "fees", "expenses",
    "gains", "losses", "commitment", "prior_called",
}
ACCOUNT_KEYS = ("fund", "investor", "currency", "period")
METHODS = ("bayes", "nearest", "rules")

# Original synthetic labels. No document text, provider weights or external corpus.
FIELD_EXAMPLES = {
    "id": "id|document id|notice number|record identifier|document number|statement number|"
          "código do documento|identificador do registro|número do aviso|número do extrato|protocolo",
    "ref": "ref|reference|related notice|call reference|reference to call|capital call id|"
           "referência à chamada|chamada vinculada|aviso relacionado|código da chamada",
    "fund": "fund|fund name|investment fund|fund vehicle|fundo|nome do fundo|veículo de investimento",
    "investor": "investor|investor name|limited partner|lp name|partner name|cotista|investidor|"
                "nome do investidor|nome do cotista|titular da conta",
    "period": "period|reporting period|reporting quarter|quarter|reference quarter|quarter ended|"
              "período|trimestre|período de referência|competência|trimestre de reporte",
    "currency": "currency|account currency|reporting currency|denomination|ccy|moeda|"
                "moeda do fundo|moeda de referência|divisa",
    "date": "date|event date|statement date|notice date|payment date|settlement date|value date|as of|"
            "data|data do evento|data de emissão|data do aviso|data de liquidação|"
            "data do extrato|data de pagamento|data-base",
    "opening": "opening|opening balance|initial capital balance|beginning balance|starting balance|"
               "saldo inicial|saldo de abertura|capital no início|saldo anterior",
    "closing": "closing|closing balance|ending balance|final balance|ending capital|"
               "saldo final|saldo de encerramento|capital no fim|saldo de fechamento",
    "amount": "amount|amount due|total due|settled amount|amount paid|capital requested|"
              "distribution amount|gross distribution|amount received|valor|montante|"
              "valor solicitado|valor liquidado|valor pago|montante a integralizar|valor da distribuição",
    "adjustments": "adjustments|net adjustments|capital adjustment|net other movements|"
                   "ajustes|ajuste líquido|outros movimentos líquidos|ajustes ao capital",
    "fees": "fees|management fees|management charges|taxas|taxa de gestão|taxas de administração",
    "expenses": "expenses|operating expenses|fund expenses|despesas|despesas do fundo|despesas operacionais",
    "gains": "gains|realized gain|valuation gains|ganhos|ganhos da avaliação|valorização",
    "losses": "losses|realized loss|valuation losses|perdas|perdas da avaliação|desvalorização",
    "commitment": "commitment|total commitment|committed capital|capital commitment|"
                  "compromisso|compromisso total|capital comprometido|comprometimento",
    "prior_called": "prior called|capital called in prior periods|previously called capital|"
                    "prior contributions called|capital chamado anteriormente|"
                    "total chamado até o trimestre anterior|chamadas acumuladas anteriores",
    "expected_ids": "expected ids|expected movement ids|expected transaction references|"
                    "referências esperadas|ids de movimentos esperados|registros esperados",
    "kind": "kind|record type|document type|tipo|tipo de documento",
}

KIND_EXAMPLES = {
    "statement": "statement|capital account statement|quarterly capital statement|capital balance report|"
                 "investor capital summary|extrato|extrato de capital|demonstrativo do cotista|"
                 "posição de capital do investidor|balancete da conta de capital",
    "call": "call|capital call|capital call notice|drawdown notice|request for capital contribution|"
            "chamada|aviso de chamada de capital|solicitação de aporte|aviso de integralização",
    "distribution": "distribution|distribution notice|cash distribution|distribution advice|"
                    "distribution payment advice|distribuição|aviso de distribuição|pagamento de rendimentos|"
                    "comunicado de distribuição ao cotista",
    "settlement": "settlement|capital call settlement|settlement confirmation|contribution receipt|"
                  "confirmation of paid contribution|liquidação|comprovante de integralização|"
                  "recibo de aporte|confirmação de liquidação de chamada",
}

RULE_FIELDS = {
    "document id": "id", "reference": "ref", "fundo": "fund", "investidor": "investor",
    "periodo": "period", "moeda": "currency", "data": "date", "opening balance": "opening",
    "closing balance": "closing", "saldo inicial": "opening", "saldo final": "closing",
    "valor": "amount", "ajustes": "adjustments", "tipo": "kind",
}
RULE_KINDS = {
    "extrato de capital": "statement", "capital account statement": "statement",
    "capital call": "call", "chamada de capital": "call",
    "aviso de distribuicao": "distribution", "distribution notice": "distribution",
    "liquidacao": "settlement", "settlement confirmation": "settlement",
}


def _fold(text):
    return "".join(
        char for char in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(char)
    )


def _label(text):
    return " ".join(re.findall(r"[a-z]+", _fold(text)))


def _features(label):
    words = label.split()
    features = Counter(words)
    features.update(f"{before} {after}" for before, after in zip(words, words[1:]))
    for word in words:
        padded = f"^{word}$"
        features.update(f"#{padded[index:index + 3]}" for index in range(len(padded) - 2))
    return features


@lru_cache(maxsize=2)
def _train(target):
    examples = FIELD_EXAMPLES if target == "field" else KIND_EXAMPLES
    document_counts = Counter()
    class_counts = {}
    neighbors = []
    vocabulary = set()
    for name, samples in examples.items():
        representative = Counter()
        for sample in samples.split("|"):
            features = _features(_label(sample))
            representative.update(features)
            vocabulary.update(features)
            norm = sqrt(sum(value * value for value in features.values()))
            neighbors.append((name, features, norm))
            document_counts[name] += 1
        class_counts[name] = representative

    probability = {}
    for name, counts in class_counts.items():
        divisor = sum(counts.values()) + len(vocabulary)
        probability[name] = (
            log(document_counts[name] / len(neighbors)),
            {word: log((counts[word] + 1) / divisor) for word in vocabulary},
        )
    return vocabulary, probability, neighbors


def _classify(label, target, method):
    if method == "rules":
        if target == "field":
            key = label.replace(" ", "_")
            return RULE_FIELDS.get(label) or (key if key in FIELD_EXAMPLES else None)
        return RULE_KINDS.get(label) or (label if label in KINDS else None)
    if not label or len(label.split()) > 12:
        return None

    vocabulary, probability, neighbors = _train(target)
    vector = _features(label)
    norm = sqrt(sum(value * value for value in vector.values()))
    similarity = {}
    for name, counts, magnitude in neighbors:
        cosine = sum(weight * counts[word] for word, weight in vector.items()) / (magnitude * norm)
        similarity[name] = max(similarity.get(name, 0), cosine)

    if method == "nearest":
        scores = similarity
        minimum_margin = 0.10
    else:
        known = {word: weight for word, weight in vector.items() if word in vocabulary}
        scores = {
            name: prior + sum(weight * logs[word] for word, weight in known.items())
            for name, (prior, logs) in probability.items()
        }
        minimum_margin = 0.90

    (winner, score), (_, second) = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:2]
    # Similarity is an evidence gate for Bayes as well. Neither score is a confidence estimate.
    if similarity[winner] >= 0.48 and score - second >= minimum_margin:
        return winner
    return None


def _strip_currency(value):
    codes = {"R$": "BRL", "US$": "USD", "€": "EUR"}
    markers = r"(?:USD|EUR|BRL|R\$|US\$|€)"
    match = re.fullmatch(rf"({markers})?\s*([+-]?[0-9][0-9., ]*?)\s*({markers})?", value.upper())
    if match:
        return match[2], {codes.get(code, code) for code in (match[1], match[3]) if code}
    return value, set()


def _money(value):
    # A lone separator with three trailing digits is ambiguous between thousands and decimals.
    match = re.fullmatch(r"([+-]?[0-9][0-9., ]*)", value)
    if not match:
        return None
    number = match[1].strip()
    simple = re.fullmatch(r"([+-]?[0-9]{1,12})(?:[.,]([0-9]{1,2}))?", number)
    grouped = re.fullmatch(r"([+-]?[0-9]{1,3})([ .,])([0-9]{3}(?:\2[0-9]{3}){0,2})(?:([.,])([0-9]{1,2}))?", number)
    if simple:
        whole, cents = simple.groups()
    elif grouped and grouped[4] != grouped[2] and (grouped[4] or grouped[2] == " " or number.count(grouped[2]) > 1):
        whole = grouped[1] + grouped[3].replace(grouped[2], "")
        cents = grouped[5]
    else:
        return None
    parsed = Decimal(f"{whole}.{(cents or '').ljust(2, '0')}")
    return f"{parsed:.2f}" if parsed else "0.00"


def _value(field, value, label):
    if field in MONEY_FIELDS:
        amount = _money(value)
        if amount and field not in {"opening", "closing", "adjustments"} and amount.startswith("-"):
            return None
        if field == "amount" and amount == "0.00":
            return None
        return amount
    if field in {"id", "ref"}:
        return value if ID.fullmatch(value) else None
    if field == "expected_ids":
        identifiers = [item.strip() for item in value.split(",")]
        if 1 <= len(identifiers) <= 32 and len(set(identifiers)) == len(identifiers) and all(_value("id", item, "") for item in identifiers):
            return ",".join(identifiers)
        return None
    if field == "currency":
        currencies = {"DOLAR AMERICANO": "USD", "US DOLLAR": "USD", "REAL": "BRL", "EURO": "EUR"}
        currency = currencies.get(_fold(value).upper(), value.upper())
        return currency if currency in CURRENCIES else None
    if field == "period":
        period = re.fullmatch(r"(20[0-9]{2})[ /-]?[QT]([1-4])", value.upper())
        if period:
            return f"{period[1]}-Q{period[2]}"
        period = re.fullmatch(r"(?:[QT]([1-4])|([1-4])[QT])[ /-]?(20[0-9]{2})", value.upper())
        return f"{period[3]}-Q{period[1] or period[2]}" if period else None
    if field == "date":
        candidate = value if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) else ""
        slash = re.fullmatch(r"([0-9]{2})/([0-9]{2})/(20[0-9]{2})", value)
        if slash and label.startswith("data"):
            candidate = f"{slash[3]}-{slash[2]}-{slash[1]}"
        if slash and not label.startswith("data"):
            first, second = int(slash[1]), int(slash[2])
            if min(first, second) <= 12 < max(first, second):
                candidate = f"{slash[3]}-{min(first, second):02d}-{max(first, second):02d}"
        try:
            return date.fromisoformat(candidate).isoformat()
        except ValueError:
            return None
    return value if re.fullmatch(r"[^\W_][\w &.'’()-]{0,79}", value, flags=re.UNICODE) else None


LINE_PAIR = re.compile(r"([^:=\t]{1,100}?)(?:\s*[:=\t]\s*| {2,}| +[—–] +)(.{1,120})")
TABLE_RULE = re.compile(r":?-{3,}:?")


def _document_pairs(text, method):
    plain = []
    table = []
    table_closed = False

    for row in text.splitlines():
        line = row.strip()
        if not line:
            continue
        if "|" in line:
            cells = [cell.strip() for cell in line.removeprefix("|").removesuffix("|").split("|")]
        elif "\t" in line:
            cells = [cell.strip() for cell in line.split("\t")]
        else:
            cells = []

        if len(cells) >= 2 and not all(LINE_PAIR.fullmatch(cell) for cell in cells):
            if table_closed or len(cells) > len(FIELD_EXAMPLES) or any(len(cell) > 120 for cell in cells):
                return None
            if not all(TABLE_RULE.fullmatch(cell) for cell in cells):
                table.append(cells)
        else:
            table_closed = table_closed or bool(table)
            plain.extend(cells or [line])

    if not table:
        return plain, []

    headers = [_classify(_label(cell), "field", method) for cell in table[0]]
    if all(headers):
        if len(table) != 2 or len(headers) != len(set(headers)) or len(table[1]) != len(headers):
            return None
        if all(_classify(_label(cell), "field", method) for cell in table[1]):
            return None
        return plain, list(zip(table[0], table[1]))

    if any(len(row) != 2 for row in table):
        return None
    if [_label(cell) for cell in table[0]] in (["field", "value"], ["campo", "valor"]):
        table = table[1:]
    if not all(_classify(_label(row[0]), "field", method) for row in table):
        return None
    return plain, table


def extract(text, method="bayes"):
    """Suggest structured string values for one bounded document."""
    if method not in METHODS:
        raise ValueError("Unknown extraction method")
    if not isinstance(text, str) or len(text) > MAX_TEXT_CHARS:
        return {}
    parsed = _document_pairs(text, method)
    if parsed is None:
        return {}
    lines, pairs = parsed
    found = {}
    amount_currencies = set()

    for line in lines:
        if not line or len(line) > 260:
            continue
        pair = LINE_PAIR.fullmatch(line)
        if pair:
            pairs.append(pair.groups())
            continue
        picked = _classify(_label(line), "kind", method)
        if picked:
            found.setdefault("kind", set()).add(picked)

    for raw_label, raw_value in pairs:
        label = _label(raw_label)
        field = _classify(label, "field", method)
        value = raw_value.strip()
        if not field or not value:
            continue
        if field in MONEY_FIELDS:
            value, explicit_currencies = _strip_currency(value)
            amount_currencies.update(explicit_currencies)
        if field == "kind":
            picked = _classify(_label(value), "kind", method)
        else:
            picked = _value(field, value, label)
        if picked:
            found.setdefault(field, set()).add(picked)

    if len(found.get("kind", ())) > 1 or len(found.get("id", ())) > 1:
        return {}
    currencies = found.get("currency", set()) | amount_currencies
    if len(currencies) > 1:
        found = {field: options for field, options in found.items() if field not in MONEY_FIELDS | {"currency"}}
    elif currencies:
        found["currency"] = currencies
    return {field: options.pop() for field, options in found.items() if len(options) == 1}


INTENT_WORDS = {
    "difference": r"diverg\w*|discrepanc\w*|diferenca|difference|variance|delta|mismatch|gap|"
                  r"bate|nao fecha|fechou certo|conta fecha|add up|concili\w*|reconcil\w*|off by",
    "opening": r"saldo (?:inicial|de abertura|anterior)|opening|beginning balance|starting balance|"
               r"come[cç]ou|comecamos",
    "closing": r"saldo (?:final|de fechamento|de encerramento)|fechou|terminou|closing|"
               r"ending balance|final balance|end the quarter",
    "expected": r"saldo (?:final )?(?:calculado|esperado)|deveria (?:ser|fechar)|"
                r"(?:expected|calculated|computed|reconciled) (?:closing|balance)",
    "adjustments": r"ajustes?|adjustments?",
    "calls": r"aportes?|integrali[sz]\w*|contribut\w*|paid in|quanto entrou|"
             r"(?:chamadas?|calls?) (?:liquidadas?|settled|pagas?|paid)",
    "notices": r"avisos? de chamada|(?:capital )?calls? (?:issued|requested|notices?)|"
               r"capital calls?|capital requested|(?:total|valor) chamado|montante chamado|"
               r"chamadas? de capital|solicitad[oa]s?",
    "distributions": r"distribui\w*|distribut\w*|cash paid out|quanto saiu",
    "fees": r"taxas?|fees?",
    "expenses": r"despesas?|expenses?",
    "gains": r"ganhos?|gains?",
    "losses": r"perdas?|loss(?:es)?",
    "commitment": r"compromisso|comprometid\w*|commitment|committed capital",
}
ANSWER_LABELS = {
    "pt": {
        "opening": "Saldo inicial", "closing": "Saldo final informado", "expected": "Saldo final calculado",
        "difference": "Diferença entre o saldo informado e o calculado",
        "adjustments": "Ajustes", "calls": "Aportes liquidados", "notices": "Chamadas emitidas",
        "distributions": "Distribuições pagas", "fees": "Taxas", "expenses": "Despesas",
        "gains": "Ganhos", "losses": "Perdas", "commitment": "Compromisso total",
    },
    "en": {
        "opening": "Opening balance", "closing": "Reported closing balance", "expected": "Calculated closing balance",
        "difference": "Difference between the reported and calculated balances",
        "adjustments": "Adjustments", "calls": "Settled contributions", "notices": "Issued calls",
        "distributions": "Paid distributions", "fees": "Fees", "expenses": "Expenses",
        "gains": "Gains", "losses": "Losses", "commitment": "Total commitment",
    },
}
MOVEMENT_INTENTS = {"calls": "settlement", "distributions": "distribution", "notices": "call"}
STATEMENT_FORMULA_FIELDS = ("opening", "adjustments", "fees", "expenses", "gains", "losses")
CANONICAL_MONEY = re.compile(r"-?(?:0|[1-9][0-9]{0,15})\.[0-9]{2}")
PERIOD = re.compile(r"20[0-9]{2}-Q[1-4]")


UNSUPPORTED_QUESTION = re.compile(
    r"\b(?:quando|when|what time|how long|how soon|how many|quantos|quantas|number of|"
    r"data|date|dia|prazo|em (?:que|qual) (?:mes|ano|trimestre)|"
    r"(?:what|which) (?:day|month|year|quarter)|como corrig\w*|why exactly|root cause|culpad\w*|responsavel|"
    r"forecast\w*|projec\w*|previsao|preve\w*|estimativ\w*|estimad\w*|"
    r"recomend\w*|recommend\w*|devo investir|should i invest|teria sido|"
    r"se (?:o|a|as|os|houver)|what if|hypothetical|market data|dados de mercado|benchmark|"
    r"will|shall|going to|won['’]t|(?:would|could) (?!you\b)\w[^?]*?\bbe|"
    r"extrapol\w*|vai|vao|vamos|"
    r"(?:se|esta|fica|fecha|termina|recebe|paga|distribui|aporta|chega|i|te)r(?:a|ao|ei|emos|ia|iam))\b",
)
VALUE_QUERY = re.compile(
    r"\b(?:what|how much|how large|how big|how far|qual|quanto|que valor|"
    r"mostr[ea]|inform[ea]|display|show|tell|give)\b",
)
BALANCE_MATCH = re.compile(r"\b(?:match(?:es|ed)?|agree[sd]?|confere|coincid\w*|bate)\b")


def _intent(question):
    cleaned = _fold(question)
    if UNSUPPORTED_QUESTION.search(cleaned) or re.search(r"\b[\w]{2,}r(?:á|ão)\b", question.casefold()):
        return None

    matches = {
        name for name, words in INTENT_WORDS.items() if re.search(rf"\b(?:{words})\b", cleaned)
    }
    balance_intents = {"difference", "closing", "expected"}
    reported = re.search(r"\b(?:reported|stated|actual|recorded|informad[oa]|declarad[oa]|statement|extrato)\b", cleaned)
    calculated = re.search(r"\b(?:expected|calculated|computed|reconciled|calculad[oa]|esperad[oa]|calculation|calculo|derived|derivad[oa]|reconstructed|reconstituid[oa])\b", cleaned)
    # A request comparing two balances must not fall through to a single value.
    comparison = re.search(r"\b(?:apart|compar\w*|between|versus|vs|entre|distancia|exceed\w*|higher|lower|greater|less|maior|menor|supera\w*)\b", cleaned)
    if comparison and not (reported and calculated) and "difference" not in matches:
        return None
    compares_balance = BALANCE_MATCH.search(cleaned) and (
        "closing" in matches or (reported and re.search(r"\b(?:balance|saldo)\b", cleaned))
    )
    has_balance = re.search(r"\b(?:balances?|saldos?)\b", cleaned)
    if matches <= balance_intents and ((reported and calculated and comparison and has_balance) or compares_balance):
        return "difference"
    if re.search(r"\b(?:compar\w*|versus|vs|contra|different|higher|lower)\b", cleaned):
        return None
    if "difference" in matches and matches <= balance_intents:
        return "difference"

    value_query = VALUE_QUERY.search(cleaned)
    if not value_query:
        brief = cleaned.strip().removesuffix("?").rstrip()
        if not any(re.fullmatch(words, brief) for words in INTENT_WORDS.values()):
            return None
    if matches == {"closing", "expected"}:
        return "expected"
    if {"calls", "notices"} <= matches and re.search(
        r"\b(?:liquid\w*|pag[ao]\w*|paid|settled)\b", cleaned,
    ):
        matches.remove("notices")
    return next(iter(matches)) if len(matches) == 1 else None


def _number(value):
    if isinstance(value, str) and CANONICAL_MONEY.fullmatch(value) and value != "-0.00":
        return Decimal(value)
    return None


def _answer_sources(row):
    raw = row.get("sources")
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_SOURCES:
        return None
    if not all(isinstance(row.get(key), str) and row[key] for key in ACCOUNT_KEYS):
        return None
    if row["currency"] not in CURRENCIES or not PERIOD.fullmatch(row["period"]):
        return None
    seen = set()
    for record in raw:
        try:
            validate(record)
        except ValueError:
            return None
        if any(record[key] != row[key] for key in ACCOUNT_KEYS[:-1]) or record["id"] in seen:
            return None
        seen.add(record["id"])
    return [record for record in raw if record["period"] == row["period"]]


def _movement_total(sources, kind):
    amounts = []
    for record in sources:
        if record["kind"] != kind:
            continue
        amount = _number(record.get("amount"))
        if amount is None or amount <= 0:
            return None
        amounts.append(amount)
    return sum(amounts, Decimal("0.00"))


def _formula(row, statement, sources):
    parts = {}
    for field in STATEMENT_FORMULA_FIELDS:
        recorded = statement.get(field) if field == "opening" else (statement.get(field) or "0.00")
        value = _number(recorded)
        if value is None or value != _number(row.get(field, "0.00")):
            return None
        if field in {"fees", "expenses", "gains", "losses"} and value < 0:
            return None
        parts[field] = value
    for field in ("calls", "distributions"):
        value = _movement_total(sources, MOVEMENT_INTENTS[field])
        if value is None or value != _number(row.get(field)):
            return None
        parts[field] = value

    present = {record["id"] for record in sources if record["kind"] != "statement"}
    expected_ids = statement.get("expected_ids", "")
    if not isinstance(expected_ids, str) or any(
        key.strip() not in present for key in expected_ids.split(",") if key.strip()
    ):
        return None
    return (
        parts["opening"] + parts["calls"] - parts["distributions"] + parts["adjustments"]
        - parts["fees"] - parts["expenses"] + parts["gains"] - parts["losses"]
    )


def _evidence(intent, row, statement, sources):
    if intent in MOVEMENT_INTENTS:
        kind = MOVEMENT_INTENTS[intent]
        ids = [record["id"] for record in sources if record["kind"] == kind]
        value = _movement_total(sources, kind)
        if not ids or value is None:
            return None
        if intent != "notices" and value != _number(row.get(intent)):
            return None
        return value, ids
    if intent in {"difference", "expected"}:
        expected = _formula(row, statement, sources)
        if expected is None or expected != _number(row.get("expected")):
            return None
        ids = [record["id"] for record in sources if record["kind"] != "call"]
        if intent == "expected":
            return expected, ids
        closing = _number(statement.get("closing"))
        if closing is None or closing != _number(row.get("closing")):
            return None
        difference = closing - expected
        if difference != _number(row.get("difference")):
            return None
        return difference, ids

    value = _number(statement.get(intent))
    if value is None or value != _number(row.get(intent)):
        return None
    return value, [statement["id"]]


QUARTER_MENTION = re.compile(
    r"\b(?:20[0-9]{2}[ /-]?[qt][1-4]|(?:[qt][1-4]|[1-4][qt])[ /-]?20[0-9]{2})\b",
)
OTHER_TIME = re.compile(
    r"\b(?:"
    r"20[0-9]{2}|[qt][1-4]|[1-4][qt]|"
    r"[0-9]{1,4}[-/.][0-9]{1,2}[-/.][0-9]{1,4}|"
    r"[0-9]{1,2}/[0-9]{1,2}|"
    r"jan(?:uary|eiro)?|feb(?:ruary)?|fev(?:ereiro)?|mar(?:ch|co)|apr(?:il)?|abr(?:il)?|"
    r"may \d{1,2}|maio|jun(?:e|ho)?|jul(?:y|ho)?|aug(?:ust)?|ago(?:sto)?|"
    r"sep(?:t(?:ember)?)?|setembro|oct(?:ober)?|outubro|nov(?:ember|embro)?|dec(?:ember)?|dezembro|"
    r"last (?:quarter|year|month)|next (?:quarter|year|month)|previous (?:quarter|year|month)|"
    r"(?:first|second|third|fourth) quarter|tomorrow|yesterday|today|"
    r"(?:passad[oa]|proxim[oa]|anterior|seguinte) (?:trimestre|ano|mes)|"
    r"(?:trimestre|ano|mes) (?:passad[oa]|proxim[oa]|anterior|seguinte)|"
    r"(?:primeiro|segundo|terceiro|quarto) trimestre|amanha|ontem|hoje"
    r")\b",
)


def _matches_scope(question, row):
    if set(re.findall(r"\b(?:USD|EUR|BRL)\b", question.upper())) - {row["currency"]}:
        return False

    cleaned = _fold(question)
    if any(_value("period", quarter, "") != row["period"] for quarter in QUARTER_MENTION.findall(cleaned)):
        return False
    if OTHER_TIME.search(QUARTER_MENTION.sub("", cleaned)):
        return False

    patterns = {
        "fund": r"\b(?:do fundo|para o fundo|for (?:the )?fund|of (?:the )?fund)\s+([^?!,;]+)",
        "investor": r"\b(?:do investidor|do cotista|para o investidor|for (?:the )?investor)\s+([^?!,;]+)",
    }
    for key, pattern in patterns.items():
        scope = re.search(pattern, cleaned)
        if scope and scope[1].strip() not in {"selecionado", "atual", "selected", "current"}:
            if scope[1].strip().removesuffix(".") != _fold(row[key]):
                return False
    if re.search(r"\b(?:cada fundo|outro fundo|todos os fundos|all funds|other funds|each fund)\b", cleaned):
        return False
    # A question naming an individual reference needs per-document retrieval.
    return not re.search(r"\b(?!20[0-9]{2}-Q[1-4]\b)[A-Z]+[.-][A-Z]*[0-9][A-Z0-9.-]*\b", question)


def ask(question, row, lang="pt"):
    """Answer a supported question on the selected row using structured source fields."""
    language = "en" if lang == "en" else "pt"
    abstention = {
        "pt": "As evidências da conta selecionada são insuficientes para responder à pergunta.",
        "en": "The selected account has insufficient evidence to answer this question.",
    }
    refuse = {"answer": abstention[language], "ids": [], "abstain": True}
    if not isinstance(question, str) or not 1 <= len(question) <= MAX_QUESTION_CHARS or not isinstance(row, dict):
        return refuse
    intent = _intent(question)
    sources = _answer_sources(row)
    if not intent or sources is None:
        return refuse

    if not _matches_scope(question, row):
        return refuse
    alerts = row.get("alerts", [])
    if not isinstance(alerts, list) or any(not isinstance(alert, str) for alert in alerts):
        return refuse
    incomplete = {"possible_duplicate", "manifest_missing", "manifest_mismatch"}
    conflicting = {"settlement_account_mismatch", "settlement_before_call", "settlement_unlinked", "call_overpaid"}
    if intent in {"difference", "expected", "calls", "notices", "distributions"} and incomplete.intersection(alerts):
        return refuse
    if intent in {"difference", "expected", "calls"} and conflicting.intersection(alerts):
        return refuse
    if intent == "opening" and "opening_discontinuity" in alerts:
        return refuse
    if intent == "commitment" and "commitment_changed" in alerts:
        return refuse
    statements = [record for record in sources if record["kind"] == "statement"]
    if len(statements) != 1:
        return refuse
    evidence = _evidence(intent, row, statements[0], sources)
    if evidence is None:
        return refuse
    value, ids = evidence
    label = ANSWER_LABELS[language][intent]
    period, currency = row["period"], row["currency"]
    answer = f"{label} ({period}, {currency}) = {value:.2f}."
    if intent == "difference":
        tails = {
            "pt": f"O extrato informa {row['closing']} e o cálculo resulta em {row['expected']}.",
            "en": f"The statement reports {row['closing']} and the calculation gives {row['expected']}.",
        }
        answer = f"{answer} {tails[language]}"
    return {"answer": answer, "ids": ids, "abstain": False}
