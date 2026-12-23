# Fund Intelligence AI 7 · Recovery rehearsal / Ensaio de recuperação

[English](README.md) · [Português](README.pt-BR.md) · [Controls](SECURITY.md) · [Credits](CREDITS.md)

## Reproduce / Reproduzir

Use the local setup in the README with Python 3.12.16. Run from this branch in a disposable environment. Use somente os exemplos embutidos. As saídas JSON aparecem no terminal. Nenhum serviço precisa ser iniciado.

```sh
python -B rehearsal.py --review office --lang pt-BR
python -B rehearsal.py --review bank --lang en
python -B rehearsal.py
python -B pilot_value.py
python -B qualification.py
python -B pilot_load.py
python -B -m unittest discover -v
```

### Conferência em português

1. O exemplo `office` representa um family office com planilha em memória. O `bank` representa um investidor institucional com razão JSON fictício. O analista confere o aviso AU-C1 de USD 80 e as parcelas de 30 e 50. A data de 31/03 vem do aviso sintético. Em 01/04, faltavam 50. Esse sinal pede revisão. Não prova inadimplência.
2. A entrega do segundo trimestre perde a confirmação depois da gravação. O exercício restaura o primeiro trimestre, reenvia e confere os IDs. A tesouraria verifica AU-P1 e AU-P2. A controladoria compara USD 112 e 151 com os dois extratos. O saldo EUR é 22 em office e 62 em bank. As moedas ficam separadas.
3. Nos dois papéis fictícios, use `sim` ou `yes` só após conferir as fontes. Enter ou qualquer outra resposta retém o relatório e mostra o inventário para revisão manual. Recomece com o mesmo comando. A mesma pessoa pode ensaiar ambos os papéis. Esta CLI não autentica pessoas.
4. Se faltar origem ou houver divergência, suspenda o fechamento e confira a planilha de controle. Engenharia restaura uma cópia em banco novo, operações verifica a fila e o revisor repete a conferência. A simulação de encaminhamento não envia mensagens. Nada autoriza o uso de dados reais.

### English walkthrough

1. Choose the spreadsheet case (`office`) or the mock JSON ledger (`bank`). Review notice AU-C1 for USD 80, due March 31. USD 50 remained open on April 1. This is a review flag. Contractual default cannot be inferred.
2. The second delivery loses its acknowledgement after commit. The exercise restores the prior checkpoint, redelivers and compares source IDs. Treasury checks AU-P1 and AU-P2 for USD 30 and 50. The controller checks quarter-end balances of USD 112 and 151. The separate EUR balance is 22 for office and 62 for bank.
3. Enter `yes` or `sim` twice to finish the scripted roles. Any other answer holds the export for manual review. Restart the same command to retry. A single operator rehearses both roles. These are simulated identities.
4. If evidence is missing, suspend the close and use the control sheet. Engineering restores into a new database. Operations checks the pending queue, then the reviewer checks the source links again. Internal escalation is simulated. No messages are sent.

## Contracts / Contratos

[Adapter](rehearsal.py) → [isolated receiver](pilot.py) → [reconciliation](ledger.py) → [release exercise](qualification.py).

The mock sender normalizes a v1 sheet for office or v2 JSON for bank to `org, version, batch, rows`. The contract is fixed per organization. Each event needs a stable ID, source, page, fund, investor, currency, date, quarter and type-specific fields. Calls require an explicit ISO due date. Monetary values are decimal strings. Repeating a batch requires the identical payload including row order. Event IDs are unique within an organization. Changing an existing ID's content stops delivery. Correct rejected input at its synthetic source and resubmit. A closed book cannot be restored in place.

A operação usa um escritor por vez. O SQLite registra o lote, lançamentos e histórico na transação. O emissor em memória guarda os lotes válidos para reenvio. Uma fila pendente impede assinatura. A recuperação valida o inventário e descarta assinaturas antigas. A saída v7 contém a organização fictícia, decisões, saldos por conta e documentos de origem. Não copie bancos reais para o exercício.

## Observations / Medições

- [Operations](evaluation/pilot/ops.json) · Two clients × normal, pre-commit stop, lost acknowledgement and unavailable receiver. Six restores took 1.784–2.415 ms from detection through duplicate replay and inventory comparison on the reference machine. The checkpoint lagged by up to three committed events. Zero events were missing after replay. Separate [child process tests](test_rehearsal.py) stop the receiver before and after commit. Neither experiment covers loss of the sender or host.
- [Load](evaluation/pilot/load.json) · Darwin arm64, Python 3.12.16, SQLite 3.55.0. Seven isolated repetitions at each of 5, 50 and 500 records. Alternating arithmetic control and persisted workflow agreed in 21/21 runs. At 500, median wall time was 15.39 ms and nearest-rank p95 was 20.58 ms. The p95 is the maximum of seven observations. Process peak RSS p95 was 27.70 MiB. The simple control omits persistence. Timings exclude human review and startup. A 501-record delivery was rejected atomically. Two separate client books held 250 and 255 records. Never move records to another client to bypass a limit.
- [Quality](test_pilot_qa.py) · Um caso independente de USD 1.450 em duas parcelas fechou em USD 5.396,75. A regressão de quatro textos recuperou 19/19 campos com Bayes e 17/19 com regras. Ao retirar uma página, a cobertura caiu para 10/19 e a proposta ficou retida. O limiar é específico desse gabarito. Não mede acurácia em documentos reais.
- [Scenario assumptions](evaluation/pilot/value.json) · Os tempos de trabalho, os custos, as pessoas, o suporte e a adesão são fictícios. Em 12 meses, o family office mantém a planilha pelo limite de perda conservadora. A instituição pode repetir o exercício em escala simulada. O valor líquido hipotético de R$ 71 mil usa uma fração da capacidade liberada. Não representa economia observada. O custo de serviços contratados para esta demonstração foi zero.
- [Decision](evaluation/pilot/qualification.json) · Run qualification for the integrated decision. The value-only model uses hypothetical recovery. Qualification checks measured replay, expected inputs and outputs, evidence, version inventory and the manual alternative. An `expand` outcome refers only to a further synthetic exercise. No live deployment is supported.

[Tests for the release checks](test_qualification.py) · [Economic counterexamples](test_pilot_value.py) · [Previous browser walkthrough](https://mbpaschoal.github.io/fund-intelligence-ai/)
