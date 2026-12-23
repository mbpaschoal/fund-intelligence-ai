## [8.2 · Browser simulation / Simulação no navegador](../BROWSER.md)

Follow the [browser checks](../BROWSER.md) with two independent sessions. Withhold RC-502 in one tab. Verify that USD 50 stays outstanding and that the second tab still starts with a new case. Check that processing, downloading the JSON and resetting the exercise send no requests.

Siga os [testes da simulação](../BROWSER.md) em duas sessões independentes. Omita RC-502 em uma aba. Confira se USD 50 ficam pendentes e se a outra aba continua na escolha do exemplo. Verifique se processar, baixar o JSON e reiniciar o exercício geram alguma requisição.

# Reproduction · Verificação · 6.0

Run the [Python setup and tests](../README.md) first. The ingestion tests require the local OS worker to start. In a restricted nested environment, the worker can refuse to start. Do not disable its controls. Linux is not validated.

|Control|Reproducible checks|
|---|---|
|File limits, XLSX content, OCR and page highlights|[Reader](../test_ingestion.py)|
|Duplicate IDs, missing statements, partial payments and account boundaries|[Ledger](../test_ledger.py)|
|Rollback, stale revisions, reapproval and reversible exclusions|[Storage](../test_repository.py)|
|Formula-like text and numeric precision|[Excel and PDF](../test_exports.py)|
|Review, correction and assisted decisions|[Local UI](../test_workspace.py) and [independent integration](../test_independent.py)|
|Unsupported questions, labels and source IDs|[Model tests](../test_assistant_local.py) and [replay](../test_regression.py)|

Serve the public files with `python -m http.server 8783 --bind 127.0.0.1 --directory web`. In a separate shell with Playwright 1.62.1 and its Chromium and WebKit browsers available, run

```sh
node lab-browser.cjs http://127.0.0.1:8783/
node lab-browser.cjs http://127.0.0.1:8783/ --webkit
node browser.cjs http://127.0.0.1:8783/
node browser.cjs http://127.0.0.1:8783/ --webkit
node lab-browser.cjs http://127.0.0.1:8501/ --streamlit
```

Use the published URL to repeat the static checks. `browser.cjs` tests the v1 track and intercepts one request inside the browser to exercise retry. `lab-browser.cjs` checks five JSON downloads per width, keyboard activation, invalid amounts, recovery and no cross-origin HTTP calls.

No Streamlit, use Importar, leia o kit, confira a página e confirme os quatro registros. Após gravar, observe USD 5 de diferença. Corrija ST-01 para 110. O saldo fecha, mas a chamada permanece parcial e a aprovação continua bloqueada. Confira Histórico e abra as exportações. Os testes em dados sintéticos não garantem segurança ou desempenho com dados reais.

### 7 · Receiver recovery
Run `python -B -m unittest test_pilot_qa test_rehearsal test_qualification test_pilot_value`. Counterexamples include a changed snapshot, invalid role, cross-client restore, missing source, stale version, incomplete comparisons and an interrupted receiver. Recheck the runtime inventory and repeat the full suite after dependency or contract changes. See [limits and observed results](../PILOT.md).
