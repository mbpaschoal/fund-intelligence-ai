# Checks · Validação

Run the [README procedure](../README.md) from the project root. Run the [browser checks](../browser.cjs) on both loopback servers in separate clean contexts.

- [Input](../test_engine.py) — reject malformed amounts, oversized documents, repeated IDs and inconsistent periods. Failed generation must preserve the last good snapshot.
- [Independent fixture](../test_acceptance.py) — verify mixed currencies, pending notices, a one-cent break, provenance and export source parity.
- [Local wrapper](../test_app.py) — check data encoding, embedded resources and recovery without revealing internal diagnostics.
- [Interface](../browser.cjs) — compare the selected JSON with the fixture, exercise failed loading and retry on the static site, check cross-origin HTTP requests during the task.

São verificações funcionais sobre dados sintéticos. Não comprovam segurança para documentos reais, integridade do custodiante ou adequação para produção. A publicação não inclui um servidor Streamlit.
