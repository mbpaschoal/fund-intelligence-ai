# Investigação de um fechamento · Investigating a quarter close

[Demo](https://mbpaschoal.github.io/fund-intelligence-ai/) · [Vídeo / video](docs/demo.webm) · [Celular / mobile](docs/review-390.png) · [Teste / test](test_acceptance.py) · [Créditos / credits](CREDITS.md)

## PT · O que conferir

Em Aurora, 2026-Q1, o [extrato, p. 1](samples/capital-statements.txt) abre em USD 100 e fecha em USD 115. A [chamada de 30](samples/capital-calls.txt) foi liquidada. Outra de 45 está pendente. A [distribuição de 20](samples/distributions.txt) reduz o saldo. Logo, 100 + 30 − 20 + 0 = 110. A diferença de +5 exige conferir a origem com o administrador. O relatório preserva as quatro referências. Ele não determina a causa.

O trimestre seguinte parte dos 115 informados. Uma chamada avisada em março e liquidada em abril entra em Q2. Os 25 de aporte, menos 5 de distribuição e o ajuste de −3, levam a 132. Esse fechamento não resolve a pendência anterior. O recorte em EUR e o outro fundo não entram nessa conta.

## EN · Walkthrough and interpretation

Open the first Aurora example. Compare the statement on page one with the settled call and distribution. The pending USD 45 is excluded. Reported close minus expected close is USD 115 − USD 110 = +USD 5. Expand the sources and download the selected JSON for human review. Reset filters or open the matched example. In Q2 the reported opening of USD 115 plus 25 settled in April, less 5 distributed, plus a signed adjustment of −3 yields 132. The prior break remains unresolved. Filter to EUR to see an independent account.

## 1.0 · Medições / Measurements

|Fundo / Fund|Período / Quarter|Moeda / Currency|Esperado / Expected|Extrato / Reported|Diferença / Break|
|---|---|---|---:|---:|---:|
|Aurora|2026-Q1|USD|110.00|115.00|+5.00|
|Aurora|2026-Q2|USD|132.00|132.00|0.00|
|Aurora|2026-Q2|EUR|101.25|101.25|0.00|
|Veredas|2026-Q2|USD|900.00|900.00|0.00|

66/66 verificações de campos em 11 registros estruturados. Cada registro conta tipo, fundo, período, moeda, data de referência e valor. No extrato, abertura, ajuste e fechamento compõem uma verificação conjunta de valor. 11/11 trechos e páginas conferidos, 1/1 divergência sinalizada e 3/3 saldos corretos sem alerta. O tipo vem do arquivo. São comparações com gabarito sintético fixo. O teste separado de um centavo não entra nessa amostra.

66/66 field checks across 11 structured records, six per record. Type comes from the file, followed by fund, period, currency, event date and amount. Statement amounts count as one group. 11/11 source excerpts and page references matched. One known break was detected, with no alerts on the three balanced accounts. The separate one-cent fixture is excluded from these counts.

## Limites / Limits

[Contraprovas](test_engine.py) bloqueiam ID repetido, sinal invertido, período sem continuidade e movimento sem extrato. Outro ID para o mesmo evento pode escapar. Os documentos têm formato fixo e páginas simuladas. Antes de um piloto, conferir completude com um inventário independente e validar cada divergência com uma pessoa responsável. Interromper se houver mistura de moedas ou fonte ausente.

Duplicate IDs, reversed distribution signs, discontinuities and orphan movements stop the batch. A second ID for the same transaction can evade detection. Pages and formats are synthetic. A pilot would require an independent completeness check and human sign-off. Stop on currency mixing or missing provenance. No claims about real-world extraction accuracy, adoption or savings.
