"""Paired regression on known balance comparisons and unsupported questions."""
import json
import re
from statistics import median
from time import perf_counter_ns

from assistant_local import ask
from evaluation.measure import cases, question_records
from ledger import reconcile


def literal(question, row, lang):
    if not re.search(r'\b(diferença|divergência|difference|discrepancy|break)\b', question, re.I):
        return dict(answer='', ids=[], abstain=True)
    ids = [r['id'] for r in row['sources'] if r['kind'] in ('statement', 'settlement', 'distribution')]
    return dict(answer=f"{row['closing']} - {row['expected']} = {row['difference']}", ids=ids, abstain=False)


def main():
    row, = reconcile(question_records())
    items = [q for suffix in ('', '_fresh', '_fresh_2') for q in cases(f'questions{suffix}.json')
             if q['topic'] in ('difference', 'unsupported')]
    methods = [literal, ask]
    times = {fn: [] for fn in methods}
    answers = {}
    for i in range(102):
        for fn in methods[::1 if i % 2 else -1]:
            start = perf_counter_ns()
            answers[fn] = [fn(q['question'], row, q['lang']) for q in items]
            if i:
                times[fn].append((perf_counter_ns() - start) / 1e6)
    result = {}
    for fn in methods:
        pairs = list(zip(items, answers[fn], strict=True))
        supported = [(q, a) for q, a in pairs if q['topic'] == 'difference']
        unsupported = [a for q, a in pairs if q['topic'] == 'unsupported']
        explained = sum(not a['abstain'] and set(a['ids']) == set(q['ids'])
                        and all(x in re.findall(r'-?\d+\.\d{2}', a['answer'])
                                for x in (q['value'], '106.39', '104.39')) for q, a in supported)
        refusals = sum(a['abstain'] and not a['ids'] for a in unsupported)
        result[fn.__name__] = dict(explained=[explained,len(supported)],
                                   safe_abstentions=[refusals,len(unsupported)],
                                   median_batch_ms=round(median(times[fn]), 5))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
