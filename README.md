# Cerebrum-IA — High-Performance Desktop AI Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Rust](https://img.shields.io/badge/Rust-1.75+-DEA584.svg?logo=rust)](https://www.rust-lang.org/)
[![Tauri](https://img.shields.io/badge/Tauri-v2-FFC131.svg?logo=tauri)](https://tauri.app/)
[![SQLite](https://img.shields.io/badge/SQLite-Embedded-003B57.svg?logo=sqlite)](https://sqlite.org/)
[![Docker](https://img.shields.io/badge/Docker-Multi--stage-2496ED.svg?logo=docker)](https://www.docker.com/)

Aplicação desktop de alta performance desenvolvida com **Tauri** e **Rust**, combinando interface moderna, processamento local seguro de dados com SQLite embarcado e empacotamento em container multi-stage com Docker.

---

## 🏛️ Arquitetura do Sistema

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
