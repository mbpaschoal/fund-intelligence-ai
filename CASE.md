# Duas distribuições, uma diferença · Two distributions, one break

[Demo](https://mbpaschoal.github.io/fund-intelligence-ai/) · [Video](docs/demo.webm) · [Sources and tests](test_ledger.py) · [Evaluation](evaluation/README.md) · [Credits](CREDITS.md)

## PT · O que o saldo não conta

O extrato fictício do Horizonte abre em BRL 75 e termina em BRL 71. O lote contém duas distribuições de 4 na mesma data, HZ-D1 e HZ-D2. O cálculo produz 67. Os 4 de diferença coincidem com uma das linhas. Pode ser duplicação ou duas operações legítimas. O manifesto pede HZ-D1 e HZ-D3. A equipe precisa pedir o documento faltante e verificar os identificadores antes de excluir qualquer linha.

O [vídeo sem áudio](docs/demo.webm) começa no laboratório, acompanha o pagamento parcial de Aurora em dois trimestres, abre a duplicata de Horizonte, mostra as linhas de origem, anota a dúvida e baixa o JSON. Ao repetir, retire HZ-D2 como hipótese. A diferença zera, mas HZ-D3 continua pendente. Reiniciar restaura a amostra.

No Streamlit, a fila pode ser carregada com carteiras de teste. No kit separado de importação, Aurora / Atlas informa 115 contra 110 calculados. Corrigir para 110 ainda deixa 10 da chamada de 40 sem pagamento. O sistema impede aprovação enquanto houver alertas. Mudanças reabrem decisões anteriores.

## EN · From evidence to action

Horizonte reports a BRL 75 opening and a BRL 71 close. Two distributions of 4 with different IDs on the same day yield 67. A duplicate is one explanation. The manifest expects HZ-D1 and HZ-D3, yet HZ-D2 arrived instead of HZ-D3. Request supporting records before excluding either entry.

The silent walkthrough opens Aurora's partial call, compares two quarters, switches to Horizonte, expands evidence, records a review note and downloads JSON. Remove HZ-D2 as a simulation and recalculate. The mathematical break disappears while HZ-D3 is still missing. Reset restores the sample.

The separate Streamlit upload kit contains a PDF, a raster notice and two spreadsheet transactions. Correcting Aurora / Atlas from 115 to 110 still leaves an unpaid amount of 10. Approval stays blocked. Changing the records reopens prior decisions.

## v6.0 · Lote sintético / Synthetic portfolio

|Conta / Account|Abertura / Opening|Pago / Settled|Distribuição / Paid out|Outros líquidos / Other net|Esperado / Expected|Extrato / Reported|Em aberto / Outstanding|
|---|---:|---:|---:|---:|---:|---:|---:|
|Aurora USD Q1|100|30|20|+2|112|112|50|
|Aurora USD Q2|112|50|12|+1|151|151|0|
|Aurora EUR Q1|60|0|0|+2|62|62|0|
|Horizonte BRL Q1|75|0|8|0|67|71|0|

Em Aurora USD, 250 comprometidos menos 80 chamados deixam 170 a chamar. Os 50 pendentes no Q1 já foram chamados. Ganhos de 5 menos taxas de 3 explicam os 2 líquidos. O modelo supõe que cada chamada consome compromisso. Ausência de taxa opcional vale zero no formato sintético. Sem manifesto, não há garantia de completude.

For Aurora USD, 250 committed less 80 called leaves 170 uncalled. The 50 outstanding at Q1 has already been called. Gains of 5 less fees of 3 explain the net 2. Every notice consumes commitment in this example. Omitted optional charges mean zero under this template. A missing manifest prevents completeness claims.

## Evidência / Evidence

[Independent checks](evaluation/final.json) · [Additional blind check](evaluation/postcheck-before.json) · [Regression](evaluation/regression.json) · [Additional replay](evaluation/postcheck-after.json)

Em quatro textos reservados, Bayes e vizinho recuperaram 19/19 campos, regras 17/19. Perguntas independentes tiveram 19/21 e 6/8 acertos em duas rodadas de versões diferentes. Comparações em inglês foram corrigidas após inspeção. A repetição dos mesmos casos passou em 21/21 e 8/8. Os resultados de texto não medem OCR nem produtividade.

On four reserved texts, Bayes and nearest neighbour recovered 19/19 fields versus 17/19 for rules. Independent question checks scored 19/21 and 6/8 on successive builds. The corrected English comparisons passed on replay of the same cases, 21/21 and 8/8. These are small synthetic checks. No adoption, savings or accuracy on actual fund documents was measured.

[Original v1 walkthrough](https://github.com/mbpaschoal/fund-intelligence-ai/blob/fed7d1c/CASE.md) · [v6 local setup](README.md)
