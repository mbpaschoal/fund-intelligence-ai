# Fund Intelligence AI · 8.2

[Abrir simulação no navegador](https://mbpaschoal.github.io/fund-intelligence-ai/v8.2/) · [Caso e arquitetura](BROWSER.md) · [Vídeo](docs/v8.2-demo.webm) · [Alterações](CHANGELOG.md) · [Créditos](CREDITS.md) · [English](README.md)

Equipes de operações e controladoria conferem pagamentos e saldos de fundos por período e moeda. Se uma parcela entrar duas vezes, o saldo pode ficar inflado. Comparar o comprovante com o pagamento pode reduzir o retrabalho antes da aprovação.

Abra um caso fictício e acompanhe uma chamada de capital em duas parcelas. O controller decide se aprova o fechamento e, depois, se vale ampliar o piloto simulado. O exercício roda no navegador, sem cadastro ou instalação. Recarregar a página apaga o progresso.

![Conferência do comprovante duplicado na simulação](docs/v8.2-review.png)

## 8.1 · Browser / Navegador

[Version 8.1.0 · Versão 8.1.0](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.1.0) · [Demo v8.1](https://mbpaschoal.github.io/fund-intelligence-ai/v8.1/)

## 8.0 · Browser / Navegador

[Preserved version · Versão preservada](https://github.com/mbpaschoal/fund-intelligence-ai/tree/v8.0.0) · [Demo v8.0](https://mbpaschoal.github.io/fund-intelligence-ai/v8/)

## 7.0 · CLI

[English](README.md) · [Abrir laboratório](https://mbpaschoal.github.io/fund-intelligence-ai/) · [Vídeo de 38 segundos](docs/demo.webm) · [Caso](CASE.md) · [Avaliação](evaluation/README.md) · [Segurança](SECURITY.md) · [Créditos](CREDITS.md)

Esta linha acrescenta um ensaio local de recuperação com dados fictícios. O [laboratório público](https://mbpaschoal.github.io/fund-intelligence-ai/) permanece na [v6](https://github.com/mbpaschoal/fund-intelligence-ai/tree/9e55da7648d914be7ecf08f1cdae213442e3ab01). Após preparar o ambiente abaixo, execute `python -B rehearsal.py --review bank --lang pt-BR` para revisar dois trimestres após uma interrupção. Enter retém a exportação. [Instruções e medições](PILOT.md) · [Decisão simulada](evaluation/pilot/qualification.json). Sem contas reais, autorização operacional ou transferências.

## Fluxo preservado da v6

Uma analista de operações recebe duas distribuições com IDs diferentes, mesma data e mesmo valor. As duas devem entrar na conta? Edite documentos fictícios, reconstrua o saldo e leve as evidências para revisão.

![Investigação da duplicata](docs/lab-1360.png)

## Experimente no navegador

1. Abra **Processar documentos**, escolha **Possível duplicata** e clique em **Processar e recalcular**. A diferença de BRL 4 coincide com uma distribuição. Falta também o documento HZ-D3.
2. Abra as linhas de origem. Para simular uma correção, remova a linha HZ-D2 e recalcule. O saldo fecha e o aviso de documento ausente continua. Escreva uma nota, baixe o JSON do recorte e reinicie.
3. Em **Chamada parcial**, compare os trimestres em USD. A chamada é de 80 e os pagamentos são de 30 e 50. A conta em EUR fica separada.

O laboratório público processa texto sintético estruturado na memória do navegador, até 200 registros e 64 mil caracteres. A Visão geral mantém o percurso original da v1. O Pages não recebe anexos nem executa modelos ou banco de dados.

## Laboratório local

Ambiente testado no macOS com Apple Silicon e Python 3.12. Na raiz do repositório, use um ambiente isolado com pacotes binários compatíveis.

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

Ative **Laboratório local** e abra **Importar**. Leia o kit Aurora ou baixe e descompacte o arquivo para enviar juntos o PDF, o PNG e a planilha. Compare sugestões, confirme os quatro registros e clique em **Gravar e conciliar**. Na **Fila**, selecione a conta, pergunte “Qual é o saldo final?” e exporte Excel, PDF ou JSON. **Registros** permite corrigir ou retirar um lançamento do cálculo e restaurá-lo. **Cadastro** registra fundos e investidores. **Histórico** mostra decisões, tempos, erros e abstenções.

![Revisão local de uma página](docs/local.png)

Uso individual com dados fictícios. O banco `~/.fund-intelligence/synthetic.sqlite3` preserva os trechos em texto claro. Reiniciar a interface mantém os registros. IDs repetidos bloqueiam o lote. O leitor exige isolamento pelo sistema operacional. Linux não foi validado. Consulte [limites e privacidade](docs/data-privacy.md).

## Arquitetura e evidências

[Leitor](ingestion.py) → [revisão humana](workspace.py) → [SQLite](repository.py) → [conciliação com Decimal](ledger.py) → [relatórios](exports.py). O [assistente](assistant_local.py) compara classificadores de rótulos e responde a perguntas delimitadas com IDs de origem. O [motor do navegador](web/lab.js) usa centavos inteiros. Veja [arquitetura](docs/security-architecture.md), [validação](docs/security-validation.md), [dependências](DEPENDENCIES.md) e [celular](docs/lab-390.png).

Sem recomendação de investimento, correção automática ou conversão cambial. A simulação de compromisso não contempla reciclagem de capital. OCR pode errar. Os resultados sintéticos não estimam desempenho em produção.
