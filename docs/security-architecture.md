## [8.1 · Browser simulation / Simulação no navegador](../BROWSER.md)

The browser keeps the first payment in memory when you interrupt the batch. Restoring that checkpoint lets you inspect the second payment. Reloading the tab discards both. The [local v7 exercise](../PILOT.md) tests what happens when the receiving system saves a payment but its acknowledgement never arrives.

Ao interromper o lote, o navegador mantém a primeira parcela em memória. Restaurar esse ponto permite conferir a segunda parcela. Recarregar a aba descarta as duas. O [ensaio local v7](../PILOT.md) testa o que acontece quando o sistema de destino grava o pagamento, mas a confirmação não chega.

# Architecture · Arquitetura · 6.0

## Public browser

The static bundle contains nine files. The interactive lab parses named fields in the browser and uses BigInt cents per fund, investor, currency and quarter. An edit invalidates the result. The original example walkthrough reads a separate, versioned JSON snapshot. No submitted text, note or selection is included in a URL or sent to an API. Text nodes and a same-origin content policy separate data from code. No third-party scripts or fonts.

A trilha original e o laboratório usam motores distintos. Confira [o cálculo em JavaScript](../web/lab.js) e [o cálculo em Python](../ledger.py). A trilha v1 conserva seu próprio contrato de aviso liquidado. No laboratório, o pagamento referencia uma chamada por ID. Ambos os ambientes de v6 mantêm movimentos suspeitos no total observado e alertam a pessoa responsável.

## Local processing

1. Streamlit serves the trusted UI on loopback with CORS and XSRF protection. The iframe uses repository assets and the original fixed fixtures. Uploaded files go to the separate native workbench.
2. [Ingestion](../ingestion.py) passes in-memory bytes to a bounded Python worker. On macOS, the worker runs with network and process forks denied, CPU and wall clock deadlines and sampled resident memory. It retains filesystem access. The Linux seccomp path is unverified. Missing isolation fails closed. Use only trusted synthetic samples.
3. A reviewer checks page highlights or spreadsheet rows. The [assistant](../assistant_local.py) suggests fields from authored labels and only answers supported questions about the selected account. Source text is never executed. Financial arithmetic is deterministic.
4. [SQLite](../repository.py) stores confirmed records and corrections. Parameterized mutations use a revision check and an immediate transaction with a history entry. A change reopens prior decisions. There is no multi-user authentication, tamper-proof journal or automated posting.
5. [Reports](../exports.py) contain one account. Strings remain text in Excel. PDF is a review copy for Latin-script examples. Use JSON for machine-readable values and full excerpts.

Para reverter, restaure a interface e os arquivos de dados da mesma versão publicada. Pare o processo local, preserve o banco sintético separadamente e valide o novo ambiente com uma base vazia antes de reabrir. A v1 não lê o banco da v6.

### 7 · Local rehearsal
One scripted writer, two temporary SQLite books and a separate in-memory delivery journal. Actor names route fixtures to known roles. They are not access credentials. Only the controller can export after two distinct scripted reviews. A pending delivery prevents signing. Restores require a matching in-process snapshot and clear prior approvals. A sealed book requires manual escalation. The static demo has no access to these paths.
