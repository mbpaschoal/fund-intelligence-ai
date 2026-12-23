# Credits · Créditos

## Original work · Trabalho próprio

Fund Intelligence AI 6.0 · Maria Beatriz Paschoal, with implementation and testing assistance from OpenAI Codex. Onda 1.0 is the author's portfolio identity. The [six-band mark](web/assets/mark.svg), [steps](web/assets/fund-wave.svg) and [ribbon](web/assets/fund-ribbon.svg) are unchanged portfolio originals. System fonts are not bundled. The text fixtures, arithmetic, interface and recordings were created for this demonstration. No new license is granted here for the author's work.

A identidade Onda pertence ao portfólio de Maria Beatriz Paschoal. O Codex auxiliou na implementação e nos testes. Os documentos são fictícios. Não há redistribuição de fontes, dados de terceiros ou pacotes no site estático. Este registro não altera a licença do trabalho próprio.

## Tools installed separately · Ferramentas instaladas à parte

- [CPython 3.12](https://docs.python.org/3.12/license.html), Python Software Foundation, PSF-2.0. Standard library for ingestion, dates, Decimal, JSON and tests.
- [Streamlit 1.69.0](https://github.com/streamlit/streamlit/tree/1.69.0), Streamlit / Snowflake, [Apache-2.0](https://github.com/streamlit/streamlit/blob/1.69.0/LICENSE). Local application and AppTest. [Pinned environment](requirements.txt) and [package inventory](DEPENDENCIES.md).
- [Playwright 1.62.1](https://github.com/microsoft/playwright/tree/v1.62.1), Microsoft and contributors, [Apache-2.0](https://github.com/microsoft/playwright/blob/v1.62.1/LICENSE). Browser checks and silent video capture. Browser binaries and recording tools are not included.

Unmodified tools, installed independently with their own notices. Ferramentas sem alterações, instaladas separadamente com os respectivos avisos.

## Reading only · Referências conceituais

- ILPA, [2025 suggested guidance](https://ilpa.org/wp-content/uploads/2025/09/ILPA-Suggested-Guidance-2025-Final.pdf#page=15). Distinguish a notice from a settled cash movement. The example format is original and does not claim ILPA compliance.
- IFRS Foundation, [IAS 21 overview](https://www.ifrs.org/issued-standards/list-of-standards/ias-21-the-effects-of-changes-in-foreign-exchange-rates/) and Martin Blais, [Beancount balance checks](https://github.com/beancount/beancount/blob/master/beancount/ops/balance.py). Currency boundaries. No FX conversion.
- FINOS, [Perspective 5.13.1](https://github.com/perspective-dev/perspective/releases/tag/v5.13.1). Filtering as a way to inspect a single account. No grid or library imported.
- W3C, [WCAG 2.2](https://www.w3.org/TR/WCAG22/), keyboard operation, reflow and focus. OWASP, [CSV injection](https://owasp.org/www-community/attacks/CSV_Injection), motivation for a JSON-only download.

Consulted for concepts only. Nenhum código, texto, layout, template ou ativo dessas referências foi incorporado.

## 2.0–6.0 · Local processing / Processamento local

The repository includes the unmodified [Portuguese OCR model and notice](models/README.md) from the Tesseract OCR project, tessdata_fast 4.1.0, [Apache-2.0](models/LICENSE.txt). It is excluded from Pages. O modelo está no repositório para uso local. Os programas a seguir são dependências externas instaladas sem modificações. Os respectivos avisos acompanham as distribuições dos fornecedores.

|Software · release|Author / Autor|Declared terms · use|
|---|---|---|
|[pypdfium2 5.16.0](https://pypi.org/project/pypdfium2/5.16.0/)|pypdfium2-team|[Apache-2.0 or BSD-3-Clause and bundled PDFium notices](https://github.com/pypdfium2-team/pypdfium2/blob/5.16.0/README.md#licensing), rendering and text|
|[tesserocr 2.13.0](https://pypi.org/project/tesserocr/2.13.0/)|Fayez Zouheiry|MIT, local binding. Tested wheel reports [Tesseract 5.5.4](https://github.com/tesseract-ocr/tesseract/blob/5.5.4/LICENSE) Apache-2.0 and Leptonica 1.87.0|
|[openpyxl 3.1.5](https://pypi.org/project/openpyxl/3.1.5/) and [et-xmlfile 2.0.0](https://pypi.org/project/et-xmlfile/2.0.0/)|openpyxl and et_xmlfile contributors|MIT, typed Excel cells and reading|
|[defusedxml 0.7.1](https://pypi.org/project/defusedxml/0.7.1/)|Christian Heimes|PSF license, XML preflight|
|[ReportLab 5.2.0](https://pypi.org/project/reportlab/5.2.0/)|ReportLab team|BSD, PDF sample and report|
|[Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/)|Pillow contributors|MIT-CMU, previews and raster input|

The Python standard library supplies sqlite3. The underlying [SQLite](https://sqlite.org/copyright.html) is public domain. No separate database engine is shipped. macOS supplies its own process isolation utility. No external model weights are used for field labels or questions. OCR is the sole distributed third-party model. The [runtime inventory](DEPENDENCIES.md) records 42 pinned distributions. Keep upstream notices if redistributing separate environments.

Conceptual sources only · Referências adicionais sem reprodução — [SQLite transactions](https://sqlite.org/lang_transaction.html), [Rajpurkar, Jia and Liang, ACL 2018](https://aclanthology.org/P18-2124/) on abstention, [scikit-learn guides](https://scikit-learn.org/stable/modules/naive_bayes.html) on classification and [Tesseract documentation](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) on OCR limitations. No external benchmark records or reference code were used.

## 7.0 · Local rehearsal / Ensaio local

The additional simulator and generated examples are original to this repository. No new package, model or external asset is distributed. The existing runtime uses [CPython 3.12.16, Python Software Foundation](https://github.com/python/cpython/blob/v3.12.16/LICENSE) under the PSF license and the existing SQLite 3.55.0 runtime under its [public domain dedication](https://sqlite.org/copyright.html). Neither runtime is bundled or modified. The [42 pinned distributions](DEPENDENCIES.md) are unchanged.

Referências informativas, sem incorporação de código, textos ou modelos de terceiros. [SQLite Backup API](https://sqlite.org/backup.html) e [Python sqlite3](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup) orientaram a restauração. [NIST SP 800-34 Rev. 1](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final) orientou o exercício de recuperação. [GOV.UK Service Manual](https://www.gov.uk/service-manual/measuring-success/measuring-service-benefits) orientou a linha de base. [ILPA, Capital Calls and Distribution Notices v1.1](https://ilpa.org/wp-content/uploads/2018/03/ILPA-Best-Practices-Capital-Calls-Distribution-Notices_Version-1.1.pdf#page=11) orientou o vencimento explícito. [Campden Wealth](https://www.campdenwealth.com/sites/default/files/FO_Op_Exc_2025_report_digital.pdf) e [BlackRock eFront](https://www.efront.com/en/alternative-investment-software/efront-invest-limited-partner) forneceram contexto sobre fluxos operacionais. Nenhuma afiliação ou declaração de conformidade.

## 8.0 · Browser / Navegador

Fund Intelligence AI, Onda · Beatriz Paschoal with Codex / com Codex. Project code, illustrations, synthetic data and recordings. The mark and wave are unchanged project assets. No third-party runtime, fonts or new software license. / Código, ilustrações, dados sintéticos e gravações do projeto. Marca e onda próprias sem alteração. Sem bibliotecas ou fontes de terceiros na página e sem nova licença de software.

References only, no copied assets or modifications / Referências apenas, sem cópia de ativos ou alterações. [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/), [GDS Summary list](https://design-system.service.gov.uk/components/summary-list/) ([GOV.UK Frontend 6.6.0, MIT](https://github.com/alphagov/govuk-frontend/blob/v6.6.0/LICENSE.txt)), [ILPA v2.0](https://ilpa.org/resources-tools/resource-library/ilpa-capital-call-distribution-template-v-2-0/). Browser tests and recording only, installed separately / Testes e gravação, instalação separada · [Microsoft Playwright 1.62.1, Apache-2.0](https://github.com/microsoft/playwright/blob/v1.62.1/LICENSE).

## 8.1 · Editorial revision / Revisão de texto

Beatriz Paschoal set the scope and approved the Onda identity. Codex revised the instructions, implemented the walkthrough and ran the tests. The new screenshots and silent video show this project’s sample data. The 8.0 asset and tool credits still apply.

Beatriz Paschoal definiu o escopo e aprovou a identidade Onda. O Codex revisou as instruções, implementou a simulação e executou os testes. As novas capturas e o vídeo sem áudio mostram dados fictícios do projeto. Os créditos de recursos e ferramentas da versão 8.0 continuam válidos.

Writing references only, consulted 2026-12-23. No material reproduced or distributed. / Referências de redação consultadas em 23/12/2026, sem reprodução ou distribuição de material. [GitHub Docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) · [LA-BORA! gov](https://www.gov.br/servidor/pt-br/assuntos/laboragov/ferramentasdegestao/linguagem-simples/linguagem-simples/) · [Google](https://developers.google.com/style/translation) · [GOV.UK Design System](https://design-system.service.gov.uk/components/error-message/) · [W3C WAI](https://www.w3.org/WAI/media/av/transcripts/)

## 8.2 · First visit / Primeiro acesso

The introduction, screenshots and video use the project's own Onda design and fictional fund records. The credits for 8.0 and 8.1 also apply. / A introdução, as capturas e o vídeo usam a identidade Onda e os registros fictícios do projeto. Permanecem os créditos das versões 8.0 e 8.1.

Conceptual references only, consulted 2026-12-23. No external text, component or image incorporated. / Referências conceituais consultadas em 23/12/2026. Sem incorporação de texto, componente ou imagem de terceiros.

- [Inspect AI 0.3.298](https://github.com/UKGovernmentBEIS/inspect_ai/blob/0.3.298/README.md) · UK AI Security Institute · [MIT](https://github.com/UKGovernmentBEIS/inspect_ai/blob/0.3.298/LICENSE)
- [Starting a service](https://design-system.service.gov.uk/patterns/start-using-a-service/) and [moderated usability testing](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing) · Government Digital Service · [GOV.UK terms](https://www.gov.uk/help/terms-conditions)
