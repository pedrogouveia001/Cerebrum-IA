# Add-on Anki Desktop — Cerebrum.IA (RAG + Tutor Antigravity + Analytics)

Integração nativa do **Cerebrum.IA** para **Anki Desktop (Qt6 / WebView)** conectando seus cards diretamente ao índice **RAG local (SQLite FTS5)** e ao **Tutor IA via Antigravity CLI (`agy`)**.

> **Privacidade e segurança:** este repositório contém apenas o código-fonte do add-on. Nenhum PDF, banco `.db`, baralho exportado, chave de API ou conta de IA está incluído.

---

## Recursos

1. **Tutor IA conectado ao RAG (`Ctrl+Shift+R` / botão `Tutor IA` no topo)**
   - Painel lateral em `AnkiWebView` com o Design System do **Cerebrum.IA** (claro/escuro automático acompanhando o tema do Anki).
   - Busca lexical BM25 em `spaced_repetition.db` (`rag_chunks_fts`), priorizando a disciplina do sub-baralho em estudo (`DECK_DISCIPLINA_MAP`) e ignorando ruído de instrução.
   - Respostas com streaming em tempo real via Antigravity CLI (`agy acp`), renderização nativa de fórmulas LaTeX (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`), cards clicáveis para abrir o PDF na página exata no navegador e salvamento direto no campo **Verso** (com conversão automática para MathJax do Anki).
   - **Correção assistida de cards (`Corrigir`):** o Tutor analisa a Frente/Verso em HTML, gera uma prévia estruturada da correção (preservando imagens `<img>`, gabarito e notas salvas) com botões **Aplicar no Card** e **Desfazer**.
   - Seletor de modelos e alternância **Tutor IA | Só PDFs**.

2. **Botões rápidos no rodapé do Revisor**
   - Botões **Explicar IA** e **PDFs** inseridos discretamente ao lado de **Editar** na barra inferior do revisor.

3. **Layout Cerebrum.IA no Desktop e nas Questões**
   - Estilização suave para barra superior (`TopToolbar`), lista de baralhos (`DeckBrowser`), visão geral (`Overview`) e barras inferiores.
   - Cartão centralizado e legível no revisor (`Reviewer`), cabeçalho discreto com disciplina/assunto (`topico::`) e formatação automática ao vivo de blocos de alternativas `A`–`E` (sem alterar as notas no banco do Anki).

4. **Análise por Disciplina, Assunto, Baralho e Dia (`Ctrl+Shift+E` / botão `Análise`)**
   - KPIs dinâmicos recalculados automaticamente conforme o período (`Hoje`, `7d`, `30d`, `90d`, `Tudo`), baralho raiz e disciplina selecionados (taxa de acerto, variação comparativa em `pp`, revisões, cobertura estrutural, cards maduros e tempo médio/total).
   - Gráficos SVG interativos de **Evolução da Taxa de Acerto** e **Volume Acertos × Erros** com granularidade `Diário` / `Semanal`.
   - **Análise Diária (Raio-X do Dia)** com navegação de datas (`◀`, seletor de data, `▶`, `Hoje`), clique direto em pontos/barras dos gráficos temporais, distribuição por hora (`00h–23h`) e tabelas do dia.
   - Ranking dinâmico de **Pontos de Atenção** e tabela pesquisável por assunto (`topico::`).

5. **Simulados com IA e Dashboard Dedicado (`Ctrl+Shift+M` / botão `Simulados`)**
   - Gerador em lotes de questões inéditas ancoradas nos seus cards e nos PDFs do RAG (`Inéditas IA + RAG`, `Misto` ou `Banco do Anki`), com seleção de baralho, disciplinas, quantidade (`3`–`70`), foco em pontos fracos e estilos de banca (`Cesgranrio`, `Cebraspe` com nota líquida, `FGV`, `FCC`).
   - Modo Prova com cronômetro, marcador de revisão, gabarito comentado com LaTeX, links para o PDF fonte e envio opcional de questões erradas ao Anki (banco SQLite isolado `simulados.db` sem afetar seu FSRS).
   - **Dashboard de Simulados** com KPIs, evolução de notas, desempenho por banca/disciplina, pontos críticos e histórico completo.

---

## Pré-requisitos

1. **Anki Desktop** (testado no Anki 26.09+ com Qt6).
2. **Banco RAG do Cerebrum.IA** (`spaced_repetition.db` indexado localmente com seus próprios PDFs).
3. **Antigravity CLI (`agy`)** instalado e autenticado localmente com a **sua própria conta** (o add-on dispara `agy` sob demanda apenas ao clicar em **Explicar** ou enviar uma pergunta no chat).

---

## Instalação no Anki Desktop

1. Copie a pasta `cerebrum_anki_addon/` para o diretório de complementos do seu Anki:
   - **Windows:** `%APPDATA%\Anki2\addons21\cerebrum_anki_addon\`
   - **Linux:** `~/.local/share/Anki2/addons21/cerebrum_anki_addon/`
   - **macOS:** `~/Library/Application Support/Anki2/addons21/cerebrum_anki_addon/`
2. Reinicie o Anki Desktop.

---

## Configuração

Você pode configurar em **Ferramentas → Complementos → Cerebrum.IA → Configurar** (arquivo `config.json`), em um `config.local.json` (ignorado pelo Git) ou por variáveis de ambiente:

| Chave (`config.json`) | Variável de Ambiente | Descrição |
|---|---|---|
| `db_path` | `CEREBRUM_RAG_DB` | Caminho completo do `spaced_repetition.db` local |
| `allowed_pdf_roots` | `CEREBRUM_PDF_ROOTS` | Pastas locais autorizadas para abrir PDFs (no ambiente, separadas por `;` no Windows ou `:` no Unix) |
| `agy_executable` | `CEREBRUM_AGY_BIN` | Caminho opcional do binário `agy` / `agy.EXE` (vazio = auto-detecção) |
| `default_model` | `CEREBRUM_AGY_MODEL` | Modelo padrão do Tutor (`gemini-4-hydrogen-low` por padrão) |

Exemplo de `config.json` local:

```json
{
  "db_path": "C:\\caminho\\para\\Cerebrum-IA\\src-tauri\\spaced_repetition.db",
  "allowed_pdf_roots": [
    "C:\\caminho\\para\\seus\\PDFs"
  ],
  "agy_executable": "",
  "default_model": "gemini-4-hydrogen-low"
}
```

> Por segurança (`fail-closed`), cliques em PDFs fora de `allowed_pdf_roots` (ou com a lista vazia) são recusados.

---

## Atalhos

- `Ctrl+Shift+R`: abrir/ocultar o painel lateral **Cerebrum.IA Tutor**.
- `Ctrl+Shift+E`: abrir a janela **Análise por Disciplina e Assunto**.
- `Ctrl+Shift+M`: abrir a janela **Simulados com IA e Dashboard**.
- `Ctrl+Shift+D` (ou botão Sol/Lua na navbar): alternar rapidamente entre modo claro e modo escuro.
- `Enter` / `Shift+Enter` no compositor do Tutor: enviar pergunta / quebrar linha.
