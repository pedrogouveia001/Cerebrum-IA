# Cerebrum-IA — High-Performance Desktop AI Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Rust](https://img.shields.io/badge/Rust-1.75+-DEA584.svg?logo=rust)](https://www.rust-lang.org/)
[![Tauri](https://img.shields.io/badge/Tauri-v2-FFC131.svg?logo=tauri)](https://tauri.app/)
[![SQLite](https://img.shields.io/badge/SQLite-Embedded-003B57.svg?logo=sqlite)](https://sqlite.org/)
[![Docker](https://img.shields.io/badge/Docker-Multi--stage-2496ED.svg?logo=docker)](https://www.docker.com/)

Aplicação desktop de alta performance desenvolvida com **Tauri** e **Rust**, combinando interface moderna, processamento local seguro de dados com SQLite embarcado e empacotamento em container multi-stage com Docker.

---

## v0.2: camada Python com FSRS, RAG local e tutor com IA

Uso o Cerebrum todo dia para estudar para concursos, e a v0.2 reescreveu o núcleo de estudo em Python, servido localmente e aberto no navegador em modo aplicativo:

```mermaid
graph LR
  UI["Front-end (dist/): estudo, chat do tutor, visualizador de PDF"] -->|"/api/invoke"| S["FastAPI (cerebrum/server.py)"]
  S --> F["FSRS oficial (lib fsrs) — agendamento de revisões"]
  S --> DB[("SQLite: cards, progresso, histórico, caderno de erros")]
  S --> R["RAG: PDFs → chunks → SQLite FTS5 (BM25)"]
  R --> DB
  S --> T["Tutor: trechos recuperados + questão atual → LLM via CLI"]
  T -->|"ações estruturadas"| DB
```

- **Repetição espaçada com FSRS** (`fsrs_engine.py`): o mesmo algoritmo do Anki, via a biblioteca oficial `fsrs`, com prévia dos intervalos para cada nota.
- **RAG local sem servidor de vetores** (`rag.py`): o PyMuPDF extrai o texto por página e quebra em chunks de 1.200 caracteres com sobreposição de 200. Os chunks são indexados numa tabela virtual SQLite FTS5 (`unicode61 remove_diacritics`) e ranqueados por BM25, com filtro por disciplina e por concurso. A ingestão é incremental pelo `mtime` do arquivo e cada resposta cita o PDF e a página. A busca é lexical (sem embeddings), uma escolha consciente: roda 100% offline, dentro do mesmo arquivo SQLite.
- **Tutor** (`tutor.py`): monta o prompt com os trechos recuperados, a questão em estudo e os assuntos em que o aluno mais erra, e chama um LLM por CLI. A resposta pode trazer uma ação estruturada (corrigir o card atual, criar questões parecidas, anotar no caderno de erros), que o app extrai da resposta e aplica no banco.
- **Exportação para o Anki** (`export_anki.py`): gera um `.apkg` com sub-baralhos por disciplina (genanki).
- **Importação de TSV** do Anki (`import_tsv.py`), com deduplicação.
- **Leitura em voz** com edge-tts e um visualizador de PDF que abre direto na página citada pelo tutor.

```bash
uv sync
uv run python run_app.py          # sobe em 127.0.0.1:8765 e abre o navegador
uv run python -m cerebrum.rag ingest <pasta-com-pdfs>
uv run python -m cerebrum.rag search "sistema financeiro nacional"
uv run pytest
```

Configuração por variáveis de ambiente: `CEREBRUM_DB_PATH`, `CEREBRUM_RAG_DIR`, `CEREBRUM_TSV_DIR`, `CEREBRUM_EXPORT_DIR`, `CEREBRUM_HOST` e `ANTIGRAVITY_CLI_CMD` (comando do LLM usado pelo tutor). O material de estudo (PDFs, questões, banco) é pessoal e não faz parte do repositório.

## 🏛️ Arquitetura do Sistema (v0.1: Tauri + Rust)

```mermaid
graph TD
    A["Frontend (Web UI / WebView2)"] <-->|IPC Seguro / Tauri Commands| B["Backend em Rust (src-tauri)"]
    B <--> C[("SQLite Database Embarcado")]
    B <--> D["Pipeline de Processamento & IA"]
```

- **Core em Rust (`src-tauri`):** Gerenciamento assíncrono de tarefas, segurança de memória nativa, comunicação via canais IPC seguros e integração com SQLite nativo.
- **Persistência Embarcada:** Banco de dados SQLite integrado para consultas ultrarrápidas em tempo de execução sem necessidade de servidor externo.
- **Ambiente Containerizado:** `Dockerfile` com compilação multi-stage para caching inteligente de crates do Cargo e geração de imagens enxutas baseadas em Debian Slim.

---

## 🚀 Como Executar

### Pré-requisitos
- [Rust & Cargo](https://rustup.rs/) (versão estável mais recente)
- Dependências nativas do Tauri (GTK/WebKit no Linux, WebView2 no Windows)

### Modo de Desenvolvimento
```bash
# Entrar na pasta do projeto
cd Cerebrum-IA

# Rodar com cargo/tauri CLI
cargo tauri dev
```

### Build via Docker
```bash
docker build -t cerebrum-ia .
```

---

## 📄 Licença

Distribuído sob a licença **MIT**. Veja o arquivo [`LICENSE`](LICENSE) para mais informações.
