# Fund Intelligence AI · 8.2

[Open the browser simulation](https://mbpaschoal.github.io/fund-intelligence-ai/v8.2/) · [Case and architecture](BROWSER.md) · [Video](docs/v8.2-demo.webm) · [Changes](CHANGELOG.md) · [Credits](CREDITS.md) · [Português](README.pt-BR.md)

Fund operations and controllers check payments and balances by period and currency. Counting an installment twice can overstate the balance. Matching receipts to payments may reduce rework before sign-off.

Open a fictional case to trace a capital call in two installments. The controller decides whether to approve the close, then whether to expand the simulated pilot. The exercise runs in your browser without sign-in or installation. Reloading clears your progress.

![Review of the duplicate receipt in the browser simulation](docs/v8.2-review.png)

## 8.1 · Browser / Navegador

[Version 8.1.0 · Versão 8.1.0](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.1.0) · [Demo v8.1](https://mbpaschoal.github.io/fund-intelligence-ai/v8.1/)

## 8.0 · Browser / Navegador

[Preserved version · Versão preservada](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.0.0) · [Demo v8.0](https://mbpaschoal.github.io/fund-intelligence-ai/v8/)

## 7.0 · CLI

[Português](README.pt-BR.md) · [Try the lab](https://mbpaschoal.github.io/fund-intelligence-ai/) · [38-second video](docs/demo.webm) · [Case](CASE.md) · [Evaluation](evaluation/README.md) · [Security](SECURITY.md) · [Credits](CREDITS.md)

This branch adds a local, synthetic recovery exercise. The [public browser walkthrough](https://mbpaschoal.github.io/fund-intelligence-ai/) remains at [v6](https://github.com/mbpaschoal/fund-intelligence-ai/tree/9e55da7648d914be7ecf08f1cdae213442e3ab01). After local setup below, run `python -B rehearsal.py --review bank --lang en` to review two quarters after an interrupted delivery. Press Enter to hold the export. [Runbook and measurements](PILOT.md) · [Simulated release decision](evaluation/pilot/qualification.json). No real accounts, authorization or transfers.

## Preserved v6 workflow

An investment operations analyst receives two distributions with different IDs but identical dates and amounts. Should both count? Edit the synthetic documents, reconstruct the balance and export the evidence for a reviewer.

![Interactive review of a possible duplicate](docs/lab-1360.png)

## Try it in the browser

1. Switch to EN, choose **Process documents**, then **Possible duplicate** and **Process and recalculate**. The BRL 4 difference matches one payment. The expected document HZ-D3 is also missing.
2. Expand the source lines. Remove the HZ-D2 line as a simulation and recalculate. The balance closes but the missing document alert remains. Record a review note, download the selected JSON and reset.
3. In the partial call example, compare Q1 and Q2 in USD. The notice is 80, payments are 30 and 50. EUR stays separate.

The public lab processes structured synthetic text in memory, up to 200 records and 64,000 characters. The original overview still displays the v1 walkthrough. No document upload, model, database or remote calculation is needed on Pages.

## Local workbench

Tested on Apple Silicon, macOS and Python 3.12. From the repository root, use an isolated environment with compatible binary wheels.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
python -m pip check
python -B -m unittest discover -v
python -B -m evaluation.measure
python -B -m evaluation.postcheck
python -m streamlit run app.py --server.address 127.0.0.1
```

Turn on **Local workbench**, select EN and open **Import**. Read the Aurora kit or download and unzip it before uploading the PDF, PNG and XLSX together. Compare suggestions, confirm each of the four records, save and reconcile. Use **Queue** to inspect accounts, ask “What is the closing balance?” and export Excel, PDF or JSON. **Records** supports corrections and reversible exclusions. **Registry** adds fund and investor pairs. **History** shows the audit log and local timing, error and abstention counts.

Synthetic single-user use only. The database at `~/.fund-intelligence/synthetic.sqlite3` persists unencrypted, including excerpts. Restarting the UI does not clear it. Re-importing IDs is rejected. The parser requires OS isolation. Linux is unverified. See [limits and privacy](docs/data-privacy.md).

## Architecture and evidence

[Ingestion](ingestion.py) → [human review](workspace.py) → [SQLite](repository.py) → [Decimal ledger](ledger.py) → [exports](exports.py). The [local assistant](assistant_local.py) compares label classifiers and uses constrained questions with cited source IDs. The [browser engine](web/lab.js) uses integer cents. See [architecture](docs/security-architecture.md), [validation](docs/security-validation.md), [dependencies](DEPENDENCIES.md) and [mobile view](docs/lab-390.png).

No investment advice, automatic corrections, currency conversion or production claims. The commitment example excludes recycling. OCR can misread scans. Synthetic benchmarks do not predict field performance.
