# Avaliação independente da assistência local · Fund Intelligence AI

Na raiz do projeto, rode `python -B -m evaluation.measure`. O relatório JSON preserva erros por caso. O gabarito original foi gravado antes da leitura do assistente. Os lotes `*_fresh.json` foram reservados para medir generalização após as correções em categorias de extração e perguntas. Os dados são fictícios.

A unidade de extração é o par campo e valor normalizado. Precisão é acerto dividido pelos campos emitidos. Cobertura é acerto dividido por todos os campos esperados, inclusive omitidos. Um documento exato tem todos os campos esperados e nenhum campo extra. Abstenção integral significa não emitir campos. Dois dos 12 documentos originais e um dos quatro inéditos não permitem extração. A avaliação de perguntas exige o valor literal esperado e o conjunto exato de IDs de origem. Perguntas sem evidência exigem abstenção explícita e IDs vazios.

|Método|Linha de base · precisão e cobertura|Regressão 1 · precisão e cobertura|Inéditos · precisão e cobertura|
|---|---|---|---|
|Regras|38/38 e 38/82|45/45 e 45/82|17/17 e 17/19|
|Vizinho mais próximo|55/55 e 55/82|71/71 e 71/82|19/19 e 19/19|
|Bayes|57/57 e 57/82|82/82 e 82/82|19/19 e 19/19|

Nos 12 documentos da regressão 1, regras acertaram 5/12 completos, vizinho mais próximo 10/12 e Bayes 12/12. As abstenções integrais foram 6, 5 e 5 na linha de base, e 5, 3 e 2 no reteste, respectivamente. Três documentos em tabela perderam todos os 25 campos no primeiro teste. No reteste, as regras ainda omitiram campos ou documentos em rótulos alternativos, e o vizinho perdeu campos ou se absteve em parte dos exemplos. As perguntas ficaram em 8/10 na linha de base e 8/10 na primeira regressão. O primeiro lote inédito ficou em 5/6. Os detalhes estão em [baseline.json](baseline.json) e [retest-1.json](retest-1.json).

Na [última candidata avaliada de forma independente](final.json), o desempenho da extração se manteve. Nas perguntas, a regressão passou de 8/10 para 9/10. O lote A passou de 5/6 para 6/6 após a última correção. O lote B, também reservado antes da correção, ficou em 4/5. Nos três lotes, o assistente se absteve nas 9/9 perguntas fora das intenções sustentadas pelas fontes e respondeu corretamente a 10/12 perguntas respondíveis. As duas falhas restantes envolvem comparações de saldo em inglês. Em uma, o assistente se absteve. Na outra, citou o extrato e apresentou apenas o saldo informado, deixando de calcular a diferença solicitada. A coordenação examinou esses casos após o congelamento deste resultado. Medições posteriores com estes lotes contam como regressão.

A medição de latência usa 101 passagens por lote em Python 3.12 neste macOS, com cache quente. A mediana por documento é a mediana do tempo total da passagem dividida pelo número de documentos. Na candidata final, para o lote de 12 documentos, regras levaram 0,013 ms, vizinho 1,078 ms e Bayes 1,227 ms. O incremento medido foi +1,066 ms e +1,215 ms sobre regras. Os três executam localmente com custo de API de R$ 0. A medição exclui instalação, OCR, leitura de arquivos, interface, rede e energia. As amostras pequenas e construídas à mão não sustentam inferência para documentos reais. Após divulgação, estes lotes passam a ser regressão e uma nova rodada exige dados inéditos.

Os [testes independentes](../test_independent.py) percorrem importação, SQLite, conciliação, pergunta, decisão e exportação. Testam rollback de lote e revisão. Em Chromium a 390 px, o laboratório local abriu a fila e os controles de correção após carregar carteiras fictícias, sem rolagem horizontal no painel ou requisições HTTP externas.

A avaliação de abstenção segue o princípio de distinguir perguntas respondíveis das sem evidência. A comparação entre classificador probabilístico, vizinhança e regras usa implementações locais. As verificações de integração preservam a distinção ILPA entre emissão e liquidação, o isolamento de moeda e a proteção de fórmulas nas exportações.

- Rajpurkar, Jia e Liang · *Know What You Don't Know*, ACL 2018. [Artigo](https://aclanthology.org/P18-2124/)
- Scikit-learn · guias de [Naive Bayes](https://scikit-learn.org/stable/modules/naive_bayes.html) e [vizinhança](https://scikit-learn.org/stable/modules/neighbors.html)
- ILPA 2025 · [Suggested Guidance](https://ilpa.org/wp-content/uploads/2025/09/ILPA-Suggested-Guidance-2025-Final.pdf)
- OWASP · [CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection)

## Verificação complementar e regressão · 6.0

A [bateria complementar](postcheck.py) reservou mais oito perguntas. Na [primeira execução](postcheck-before.json), 6/8 passaram, incluindo 3/3 abstenções. Duas comparações em inglês não foram reconhecidas corretamente. A coordenação revisou as expressões de comparação e o tratamento das referências a extrato e cálculo. A nova execução dos casos conhecidos deu [8/8](postcheck-after.json) e [21/21 nos três lotes anteriores](regression.json). Execute também `python -B -m evaluation.postcheck`. Os arquivos registram o hash do assistente quando disponível. Acerto em regressão não estima desempenho em perguntas novas.

**English.** The independent candidate answered 10 of 12 supported questions correctly and abstained on all nine unsupported questions. A separate blind check passed six of eight cases. After inspecting and correcting the comparison failures, replay passed 21/21 and 8/8. On the four-document supplemental extraction set, Naive Bayes and nearest neighbour recovered 19/19 labelled fields, versus 17/19 for literal rules. These synthetic text checks exclude OCR and cannot establish production accuracy.

## Revisão assistida · 6.0

Execute `python -B -m evaluation.review` para repetir a [comparação](review.json). Usamos as cinco perguntas conhecidas sobre divergência e as nove sem suporte dos três lotes, com o mesmo razão previamente calculado. A regra procura termos literais de divergência em PT/EN e mostra a conta com as fontes. O assistente usa intenções e valida evidências. Uma explicação exige saldo informado, esperado, diferença e conjunto exato de documentos. As regras explicaram 2/5 e se abstiveram nas três paráfrases restantes. O assistente explicou 5/5. Ambos se abstiveram em 9/9 casos sem suporte. É regressão sobre uma conta e a comparação cobre apenas essas duas categorias. O componente de perguntas usa regras, a classificação Bayes atua nos campos.

Na execução de referência, a mediana por lote de 14 perguntas foi 0,00992 ms para termos literais e 0,33479 ms para o assistente. São 101 repetições após aquecimento, alternando a ordem em Python 3.12 no macOS. A latência exclui ingestão, cálculo do razão, interface e tempo humano. A decisão continua com o revisor.

**English.** On a known single-account subset, literal matching explained 2/5 discrepancies and the evidence-aware question handler explained 5/5. Both declined 9/9 unsupported questions. These are software timings and regression checks. Human review time remains unmeasured.

[Independent workflow test](../test_maturity.py) · A synthetic three-page statement, scanned call and spreadsheets exercise partial payments across quarters, separate currencies, duplicate review, missing evidence, persisted corrections and source checks in Excel and PDF.
