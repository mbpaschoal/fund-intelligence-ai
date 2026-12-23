# Fund Intelligence AI 8.2 · Q2 close / Fechamento do 2º trimestre

[Open simulation · Abrir simulação](https://mbpaschoal.github.io/fund-intelligence-ai/v8.2/) · [Silent video · Vídeo sem áudio](docs/v8.2-demo.webm) · [Start · Início](docs/v8.2-home.png) · [Review · Revisão](docs/v8.2-review.png) · [Mobile · Celular](docs/v8.2-mobile.png)

## English · Case and video transcript

Fund operations and controllers reconcile payments and balances by period and currency. Counting a payment twice can overstate the balance. Matching receipts to payments may reduce rework before sign-off.

A fund issued a USD 80 capital call. The investor paid USD 30 in March and USD 50 in April. A batch interruption puts the second installment at risk of being missed. A copied receipt could also inflate the balance. The controller needs evidence for the Q2 close and a separate decision on the simulated pilot.

1. Choose the institutional case. Operations posts the USD 30 payment and interrupts the batch. Restore the in-memory checkpoint. Q1 closes at USD 112 after the payment, distribution and adjustments (100 + 30 − 20 + 5 − 3). USD 50 remains due.
2. Withhold the receipt and send the second installment. Without RC-502, the verified Q2 balance is USD 101 against USD 151 on the statement. Expansion is unavailable even when the projected annual net benefit is positive.
3. Recover the receipt and compare rows 2 and 4. Both refer to RC-301. Counting the copy would bring the balance to USD 181. Exclude the copy and resend twice. The verified Q2 balance is USD 151 (112 + 50 − 12 + 1). Check the separate EUR 62 balance.
4. Switch to Treasury to verify both payments. Switch to Controller to approve the close. Open the business case, change volume from 900 to 960 items per month and compare the projected annual net benefit of BRL 78,980 with the initial BRL 71,000. Select expansion, download the JSON summary and reset.

**Beyond the video.** Try the family office case. Its separate EUR balance is 22. The default annual net benefit is projected at BRL 2,430, while the conservative scenario projects a BRL 7,823.25 loss, above the BRL 5,000 limit. Correct the assumptions or stop the simulated pilot.

The video shows the institutional path through the missing receipt, recovery, duplicate review, sign-off and business decision. The text also covers the family office alternative.

## Português · Caso e alternativa textual ao vídeo

Operações e controladoria conciliam pagamentos e saldos por período e moeda. Contar uma parcela duas vezes pode inflar o saldo. Comparar os comprovantes com os pagamentos pode reduzir o retrabalho antes da aprovação.

Um fundo emitiu uma chamada de capital de USD 80. O investidor pagou USD 30 em março e USD 50 em abril. Uma interrupção do lote pode deixar a segunda parcela de fora. Uma cópia do comprovante também pode inflar o saldo. O controller precisa de evidências para fechar o segundo trimestre e decidir sobre o piloto simulado.

1. Abra o caso institucional. Operações registra USD 30 e interrompe o lote. Restaure o ponto salvo em memória. O primeiro trimestre fecha em USD 112 após o pagamento, a distribuição e os ajustes (100 + 30 − 20 + 5 − 3). Restam USD 50.
2. Omita o comprovante e envie a segunda parcela. Sem RC-502, o saldo verificado do segundo trimestre é USD 101, frente a USD 151 no extrato. A expansão fica indisponível mesmo com benefício líquido anual projetado positivo.
3. Recupere o comprovante e compare as linhas 2 e 4. Ambas apontam para RC-301. Contar a cópia elevaria o saldo a USD 181. Exclua a cópia e reenvie duas vezes. O saldo verificado fica em USD 151 (112 + 50 − 12 + 1). Confira à parte o saldo de EUR 62.
4. Assuma o papel de Tesouraria para conferir os pagamentos. Como controller, aprove o fechamento. Abra a análise de viabilidade, altere o volume de 900 para 960 itens por mês e compare o saldo anual projetado de R$ 78.980 com os R$ 71.000 iniciais. Escolha expandir, baixe o resumo JSON e reinicie.

**Para explorar depois do vídeo.** Experimente o caso do family office. Seu saldo em EUR é 22. O benefício líquido anual inicial é projetado em R$ 2.430, e o cenário conservador projeta perda de R$ 7.823,25, acima do limite de R$ 5.000. Corrija as premissas ou interrompa o piloto simulado.

O vídeo mostra o caso institucional, da falta do comprovante à recuperação, revisão da duplicata, aprovação e decisão econômica. O texto também apresenta a alternativa family office.

## Architecture and limits · Arquitetura e limites

[close.js](web/v8.2/close.js) manages the batch and review. [value.js](web/v8.2/value.js) calculates the economic scenarios. We chose in-memory processing so you can inspect both receipts without uploading files. A download contains the synthetic decision as JSON. Reloading clears the exercise. The roles and checkpoint simulate review and recovery. They provide no authentication or durable recovery. Opening the site and following links generates normal web requests. Use fictional figures only. OCR, models, SQLite and process recovery require [local setup](README.md) and the [v7 rehearsal](PILOT.md).

[close.js](web/v8.2/close.js) controla o lote e a revisão. [value.js](web/v8.2/value.js) calcula os cenários econômicos. Escolhemos o processamento em memória para permitir a conferência dos comprovantes sem enviar arquivos. A exportação gera um JSON local com a decisão fictícia. Recarregar limpa o exercício. Os papéis e o ponto salvo simulam revisão e recuperação. A demonstração não autentica pessoas nem recupera processos após perda do computador. Abrir a página e seguir links gera tráfego normal. Use dados fictícios. OCR, modelos, SQLite e recuperação de processos exigem [instalação local](README.pt-BR.md) e o [ensaio v7](PILOT.md).

## Economic assumptions · Premissas econômicas

Annual cost equals initial cost plus 12 months of recurring cost. Hours equal monthly volume × adoption share × minutes saved × 12 / 60. The benefit counts the conversion share of positive capacity and the full amount of losses. The conservative scenario uses 75% of volume rounded down to a whole item, 25 percentage points less adoption, 5 fewer minutes saved and 15 points less conversion. Percentages stop at zero. Both profiles use assumptions. The exercise measures no actual savings or adoption.

O custo anual soma o investimento inicial e 12 meses de custo recorrente. As horas correspondem ao volume mensal × proporção de adesão × minutos poupados × 12 / 60. O benefício considera a parcela convertida da capacidade positiva e o valor integral das perdas. O cenário conservador usa 75% do volume arredondado para baixo, menos 25 pontos percentuais de adesão, 5 minutos a menos de economia e menos 15 pontos de conversão. Os percentuais têm piso zero. Os dois perfis usam hipóteses. O exercício não mede economia nem adesão reais.

Beatriz Paschoal defined the scope. Codex implemented the simulation and tested it with fictional records. / Beatriz Paschoal definiu o escopo. O Codex implementou a simulação e a testou com registros fictícios.

## Reproduce · Reproduzir

Install Node and Playwright 1.62.1 with Chromium and WebKit separately. From the repository root, start the local server. Run the tests in another terminal. / Instale Node e Playwright 1.62.1 com Chromium e WebKit separadamente. Na raiz do repositório, inicie o servidor local. Execute os testes em outro terminal.

```sh
python3 -m http.server 8788 --bind 127.0.0.1 --directory web
```

```sh
node --test test-value8.2.cjs
node qa-v8.2.cjs http://127.0.0.1:8788/v8.2/
node qa-v8.2.cjs http://127.0.0.1:8788/v8.2/ --webkit
```

Compare the successful close and missing-evidence case with [v7 operations](evaluation/pilot/ops.json) and [v7 economics](evaluation/pilot/value.json). The duplicate row and incomplete USD 101 close are additional browser scenarios. / Compare o fechamento e a falta de evidência com as [operações v7](evaluation/pilot/ops.json) e a [economia v7](evaluation/pilot/value.json). A linha duplicada e o saldo incompleto de USD 101 são cenários adicionais do navegador.

[Previous browser version · Versão web anterior](https://mbpaschoal.github.io/fund-intelligence-ai/v8/) · [v8.0.0 code · Código](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.0.0)

[Previous version 8.1.0 · Versão anterior](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.1.0) · [Demo v8.1](https://mbpaschoal.github.io/fund-intelligence-ai/v8.1/)
