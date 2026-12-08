# Configuração — Cerebrum.IA Add-on

Defina os caminhos locais da sua máquina antes de consultar o RAG ou abrir PDFs:

- **`db_path`**: Caminho completo do banco SQLite `spaced_repetition.db` gerado pelo Cerebrum.IA (também pode ser definido via variável de ambiente `CEREBRUM_RAG_DB`).
- **`allowed_pdf_roots`**: Lista de pastas locais autorizadas contendo os PDFs indexados no banco (também pode ser definida via `CEREBRUM_PDF_ROOTS`, separada por `;` no Windows ou `:` no Linux/macOS). Por segurança, cliques em PDFs fora dessas pastas são bloqueados.
- **`agy_executable`**: Caminho opcional para o executável `agy` / `agy.EXE` do Antigravity CLI (vazio = detecção automática no `PATH` ou `%LOCALAPPDATA%\agy\bin\agy.EXE`; também aceita `CEREBRUM_AGY_BIN`).
- **`default_model`**: ID do modelo padrão no Antigravity CLI (padrão: `gemini-4-hydrogen-low`; também aceita `CEREBRUM_AGY_MODEL`).
