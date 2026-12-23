## [8.1 · Browser simulation / Simulação no navegador](../BROWSER.md)

Your browser fetches the page and its assets from GitHub Pages. The host can log those requests. The two sample ledgers and any changes to the cost assumptions stay in the tab during the exercise. The JSON download includes the assumptions and decision. Check the file before sharing it.

O navegador carrega a página e seus arquivos pelo GitHub Pages. O provedor pode registrar esses acessos. Durante o exercício, os dois exemplos de fechamento e as alterações nas premissas de custo ficam na aba. O JSON inclui as premissas e a decisão. Confira o arquivo antes de compartilhá-lo.

# Privacy and input limits · Privacidade e limites

**Pages.** Até 200 registros e 64 mil caracteres de texto estruturado. O cálculo e a nota ficam na sessão. Alterar uma linha invalida a exportação. Recarregar limpa a sessão. Os downloads permanecem no dispositivo. A hospedagem recebe requisições normais ao site. Abrir links externos leva ao GitHub.

**Streamlit.** Até 8 arquivos, 5 MB por arquivo, 12 MB e 100 registros por lote. PDF de até 6 páginas, imagem de até 5 milhões de pixels, planilha com uma folha de até 24 colunas. Use um registro por página com campos rotulados ou uma linha por registro em CSV UTF-8 ou XLSX. Sem macros, fórmulas, vínculos ou planilhas arbitrárias. Apenas USD, EUR e BRL com duas casas. Limite de 500 registros locais, inclusive inativos.

**Armazenamento.** O banco local em `~/.fund-intelligence/synthetic.sqlite3` registra campos, nomes de arquivo e trechos em texto claro, inclusive em lançamentos retirados do cálculo. A prévia e o arquivo binário não entram no SQLite. Descartar rascunhos não apaga registros já salvos. O histórico de desempenho guarda até mil observações locais por instalação, sem perguntas ou anexos. Para iniciar uma base limpa, encerre o Streamlit e mova a pasta de dados para armazenamento privado. A exclusão de cópias e downloads fica a cargo da pessoa responsável.

**English.** Pages processes up to 200 structured text records within 64,000 characters. Reload clears the in-memory session. Local imports allow eight files of up to 5 MB each, 12 MB and 100 records per batch, six PDF pages, five megapixels per image, or one spreadsheet sheet with up to 24 columns. Use one labelled record per page or one row per record. No active spreadsheet content. USD, EUR and BRL only. The local database holds up to 500 records including excluded entries. File names, excerpts, values and corrections persist unencrypted. Binary originals and previews are not stored in SQLite. Local metrics store at most 1,000 observations without question text. To start clean, stop the app and move the data folder to private storage. Resetting the interface does not remove downloads or confirmed records.

### 7 · Synthetic exercise
The sender, checkpoints and databases exist only for the local exercise. Normal context exit removes the temporary directory. This does not promise forensic deletion or cleanup after a host crash. Redirected output persists until the operator removes it. Reports include fictional sources. Operational metrics omit source content. Never supply third-party data.
