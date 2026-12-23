## [8.0 · Browser simulation / Simulação web](BROWSER.md)

Two bundled cases, bounded numeric fields, in-memory state and local JSON downloads. No real access control. Reset clears the exercise. Delete downloaded files separately. Tested in independent Chromium and WebKit contexts with networking disabled after load.

Dois casos embutidos, campos numéricos limitados, estado em memória e JSON local. Papéis simulados sem controle real de acesso. Reiniciar limpa o exercício. Exclua arquivos baixados separadamente. Testes em contextos independentes Chromium e WebKit sem rede após a carga.

# Security · Segurança · 6.0

Synthetic examples only. Keep Streamlit on 127.0.0.1, use a single local operator and a trusted installation. The database persists unencrypted excerpts. Do not run this application on shared infrastructure. The static site accepts fictional text for local calculation. Never enter personal data, employer documents or credentials. Stop using a report if the source, quarter, currency or version is inconsistent. Report security issues privately through GitHub when available. Do not publish sensitive details.

Use somente dados fictícios. Mantenha o Streamlit no próprio computador e com um único operador. O SQLite guarda trechos sem criptografia. O leitor tem isolamento parcial. Não abra documentos reais ou de origem desconhecida. O site estático processa texto de exemplo em memória. Interrompa o uso de relatórios inconsistentes e preserve somente evidências sanitizadas. Use o canal privado do GitHub quando disponível.

[Arquitetura / Architecture](docs/security-architecture.md) · [Privacidade / Privacy](docs/data-privacy.md) · [Validação / Checks](docs/security-validation.md)

Recreate the local environment with the current pins. [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) remains relevant to the installed version. This workflow does not evaluate image expressions. The isolated reader blocks that module. Recheck before changing inputs or libraries.

Recrie o ambiente com as versões fixadas. O aviso acima ainda inclui a versão instalada. Este fluxo dispensa expressões sobre imagens e o leitor isolado bloqueia o módulo. Reavalie antes de mudar entradas ou bibliotecas.

## 7 · Offline exercise / Ensaio local

Run [the rehearsal](PILOT.md) only with bundled synthetic examples. It simulates two roles in a single process. Never rely on it for authentication or separation between real operators. The mock sender must survive a receiver interruption. Retain only synthetic reports and stop on any missing evidence or unexpected transfer.

Use apenas os exemplos incluídos. Não existe autenticação real. O emissor em memória precisa sobreviver à falha do receptor. Uma interrupção do computador inteiro está fora da cobertura. O roteiro usa diretórios temporários e não toca no banco persistente do laboratório anterior.
