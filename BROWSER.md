# Fund Intelligence AI 8.0 · Can the controller close Q2? / O controller pode fechar o 2º trimestre?

[Open simulation · Abrir simulação](https://mbpaschoal.github.io/fund-intelligence-ai/v8/) · [Silent walkthrough · Vídeo sem áudio](docs/v8-demo.webm) · [Start · Início](docs/v8-home.png) · [Review · Revisão](docs/v8-review.png) · [Mobile · Celular](docs/v8-mobile.png)

## English · Case and video transcript

A fund operations team receives a USD 80 call in two installments. A delivery stops between quarters. Counting a notice as cash or importing the same receipt twice would misstate the close.

1. Choose the institutional example. Post USD 30 in Operations, interrupt the batch and restore the in-memory checkpoint. Q1 closes at USD 112 (100 + 30 − 20 + 5 − 3). USD 50 is still due.
2. Withhold the receipt and send the second installment. Without RC-502, Q2 shows USD 101 verified against USD 151 reported. A controller can stop the exercise even with a projected BRL 71,000 annual net benefit. Expansion stays disabled.
3. Recover the receipt. Compare rows 2 and 4 in the synthetic sheet. The duplicate RC-301 would project USD 181. Exclude the copy and replay twice. Verified Q2 is USD 151 (112 + 50 − 12 + 1). Two of two installments count once. EUR 62 stays separate.
4. Switch to Treasury, verify, then approve as Controller. Open the business case, change 900 items/month to 960, compare outcomes, select expansion, download JSON and reset. Try the family office with EUR 22. Its default annual net of BRL 2,430 masks a downside of −7,823.25 beyond its BRL 5,000 limit. Correct or stop.

## Português · Caso e alternativa textual ao vídeo

Operações recebe uma chamada de USD 80 em duas parcelas. A entrega falha entre trimestres. Tanto lançar o aviso como caixa quanto importar duas vezes o mesmo comprovante distorceria o fechamento.

1. Escolha o investidor institucional. Processe USD 30, interrompa o lote e restaure o ponto salvo em memória. O primeiro trimestre fecha em USD 112 (100 + 30 − 20 + 5 − 3). Faltam USD 50.
2. Omita o comprovante e envie a segunda parcela. Sem RC-502, o segundo trimestre tem USD 101 confirmados frente aos USD 151 do extrato. Mesmo com saldo econômico anual projetado de R$ 71.000, o controller pode interromper e a expansão fica bloqueada.
3. Recupere o comprovante. Compare as linhas 2 e 4 da planilha sintética. A repetição de RC-301 projetaria USD 181. Exclua a cópia e reenvie duas vezes. O saldo confirmado fica em USD 151 (112 + 50 − 12 + 1). As duas parcelas entram uma vez cada. EUR 62 ficam separados.
4. Assuma a Tesouraria, confira e aprove como controller. Avalie a viabilidade, altere de 900 para 960 itens/mês, compare, expanda, baixe o JSON e reinicie. Experimente o family office com EUR 22. O saldo anual inicial de R$ 2.430 esconde perda conservadora de R$ 7.823,25 acima do limite de R$ 5.000. Corrija ou interrompa.

## Architecture and limits · Arquitetura e limites

[close.js](web/v8/close.js) → [value.js](web/v8/value.js) → JSON. Two bundled examples, no server calls during processing. The browser calculates balances, checks roles and tests assumptions. Controls simulate human review. They provide no authentication. Reload clears progress. Only a local download survives reset. Opening the site and following links involve normal web requests. Use fictional figures only. OCR, models, SQLite and process recovery require the [local installation](README.md) and [v7 rehearsal](PILOT.md).

Dois exemplos embutidos. O navegador calcula saldos, verifica papéis simulados e testa hipóteses sem chamar servidor durante o processamento. A revisão simulada não autentica pessoas. Recarregar descarta o progresso. O arquivo baixado permanece após reiniciar. Abrir a página ou seguir links gera tráfego normal. Use apenas números fictícios. OCR, modelos, SQLite e recuperação de processos exigem [instalação local](README.pt-BR.md) e [ensaio v7](PILOT.md).

Annual cost = initial + 12 × monthly. Hours = 12 × volume × adoption × minutes saved / 60. Only the conversion share of positive capacity counts as benefit. Losses count in full. Stress uses 75% of volume rounded down, 25 percentage points less adoption, 5 fewer minutes saved and 15 points less conversion, with percentages floored at zero. These are hypotheses for two profiles. No measured savings or user adoption.

Custo anual = inicial + 12 × mensal. Horas = 12 × volume × adesão × minutos poupados / 60. Aplica-se conversão apenas à capacidade positiva. Perdas entram por inteiro. O cenário conservador usa 75% do volume arredondado para baixo, menos 25 pontos de adesão, 5 minutos a menos de economia e menos 15 pontos de conversão, com percentuais a partir de zero. Hipóteses para dois perfis, sem economia ou adesão observada.

## Reproduce · Reproduzir

Use Node and Playwright 1.62.1 with Chromium and WebKit installed separately. Run the server from the repository root, then the tests in another terminal. / Use Node e Playwright 1.62.1 com Chromium e WebKit instalados separadamente. Inicie o servidor na raiz do repositório e rode os testes em outro terminal.

```sh
python3 -m http.server 8788 --bind 127.0.0.1 --directory web
```

```sh
node --test test-value8.cjs
node qa-v8.cjs http://127.0.0.1:8788/v8/
node qa-v8.cjs http://127.0.0.1:8788/v8/ --webkit
```

Reference / Referência [v7 operations](evaluation/pilot/ops.json) · [v7 economics](evaluation/pilot/value.json). The success oracle uses both closing balances and separate EUR. Evidence loss blocks expansion in both versions. The duplicate row and the USD 101 incomplete close are browser scenarios. / O gabarito de sucesso usa ambos os saldos e EUR separado. A perda de evidência bloqueia expansão nas duas versões. A linha duplicada e o fechamento incompleto de USD 101 pertencem à simulação web.
