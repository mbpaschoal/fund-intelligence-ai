# Architecture · Arquitetura

Local flow — checked-in UTF-8 fixtures → Python validation and Decimal → Streamlit iframe → selected JSON. Only repository assets supply executable markup. The wrapper escapes the HTML opening delimiter in serialized data. Keep the repository trusted. Changing the HTML or JavaScript changes executable code. File watching and usage telemetry are disabled in the project configuration.

Public flow — GitHub Pages serves versioned assets and precomputed JSON. The page accepts no uploads or user-entered HTML. Its content policy restricts scripts, styles, images and fetches to the site origin. Records use text nodes. The browser checks the report structure. Independent tests compare the complete snapshot with Python.

O aplicativo local lê apenas os três arquivos do projeto e não oferece API para anexos. A página pública lê um resultado pré-calculado. O operador deve conferir as fontes antes de agir. Para reverter uma versão, restaurar o conjunto anterior de arquivos públicos e repetir os testes, mantendo relatório e interface juntos.
