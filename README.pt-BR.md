# Fund Intelligence AI

[English](README.md) · [Abrir demonstração](https://mbpaschoal.github.io/fund-intelligence-ai/) · [Vídeo sem áudio](docs/demo.webm) · [Estudo e evidências](CASE.md) · [Créditos](CREDITS.md)

Uma analista de operações precisa explicar uma diferença de USD 5 antes de fechar o trimestre. Abra o primeiro exemplo do Aurora, compare os USD 110 esperados com os USD 115 informados, abra o extrato e os avisos e baixe o recorte em JSON. Reinicie os filtros para conferir outro trimestre ou moeda.

![Conciliação e fontes de Aurora](docs/review-1360.png)

## Execução local

Ambiente testado com Python 3.12 no macOS. Na raiz do repositório, execute

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py --server.address 127.0.0.1
```

O [Streamlit](app.py) executa o [motor Python](engine.py) sobre três [documentos sintéticos](samples/) e incorpora a mesma [interface](web/) do site. O GitHub Pages usa resultados pré-calculados. Para regenerá-los, rode `python engine.py` e sirva com `python -m http.server 8773 --bind 127.0.0.1 --directory web`. Para repetir o teste opcional de navegador, instale separadamente Playwright 1.62.1 e o Chromium correspondente. Execute `node browser.cjs http://127.0.0.1:8773/` ou `node browser.cjs http://127.0.0.1:8501/ --streamlit`. Consulte o [inventário](DEPENDENCIES.md).

Só entram movimentos liquidados. A chave separa fundo, trimestre e moeda. Decimal preserva os centavos e o JSON mantém duas casas. Não há conversão cambial, upload, OCR, modelo de IA ao vivo, recomendação de investimento ou aprovação automática. Os filtros são temporários. O arquivo baixado fica no dispositivo. A pessoa responsável confere as fontes e decide como tratar a diferença.

[Segurança e privacidade](SECURITY.md)
