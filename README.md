# Fund Intelligence AI

[Português](README.pt-BR.md) · [Try the demo](https://mbpaschoal.github.io/fund-intelligence-ai/) · [Silent walkthrough](docs/demo.webm) · [Case and evidence](CASE.md) · [Credits](CREDITS.md)

An investment operations analyst needs to explain a USD 5 break before closing the quarter. Open the first Aurora example, compare the expected USD 110 with the reported USD 115, expand the statement and notices, then download the selected account as JSON. Reset the filters to explore another quarter or currency.

![Fund Intelligence AI home in Portuguese](docs/home-1360.png)

## Run locally

Tested with Python 3.12 on macOS. From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py --server.address 127.0.0.1
```

[Streamlit](app.py) runs [Python rules](engine.py) against three bundled [synthetic documents](samples/) and embeds the same [interface](web/) as the public site. GitHub Pages displays a precomputed snapshot. Regenerate it with `python engine.py` and serve with `python -m http.server 8773 --bind 127.0.0.1 --directory web`. For optional browser tests install Playwright 1.62.1 separately, install its Chromium browser and run `node browser.cjs http://127.0.0.1:8773/` or `node browser.cjs http://127.0.0.1:8501/ --streamlit`. See [runtime inventory](DEPENDENCIES.md).

Only settled flows affect balances. Amounts use Decimal and two-place strings. The key is fund, quarter and currency. No combined FX total, file uploads, OCR, live AI, investment advice or automatic approval. Filters are temporary. Downloads remain on your device. Review the original evidence before deciding whether to investigate or close.

[Security and privacy](SECURITY.md)
