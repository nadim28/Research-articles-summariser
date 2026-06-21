# Research Article Summariser

An AI-powered tool that summarises research articles from a **PMCID** (PubMed Central ID) or a **direct article URL**. It extracts the article content, intelligently chunks long texts, and generates a clear, domain-agnostic summary using a local LLM — with the option to use cloud APIs as well.

Available as both a **Jupyter notebook** (for experimentation) and a **Gradio web app** (for quick, interactive use).

## Features

- 🔎 **Flexible input** — accepts a PMCID or a full article URL
- 🧹 **Smart content extraction** — uses `trafilatura` and `BeautifulSoup4` to pull clean article text from HTML, stripping out navigation, ads, and boilerplate
- 🧩 **Map-reduce chunking** — long articles are split into chunks, summarised individually, then combined into a final coherent summary, avoiding context-length limits
- 🌐 **Domain-agnostic prompting** — works across biomedical and general research articles, not tuned to a single field
- 🤖 **Local-first LLM inference** — runs on a local [Ollama](https://ollama.com/) model (`llama3.2`) by default, with support for cloud APIs when needed
- 🖥️ **Two interfaces** — a notebook for step-by-step exploration and a Gradio app for a simple browser-based UI
- 📊 **Progress tracking** — `tqdm` progress bars for long-running summarisation tasks
- 🪵 **Structured logging** — `loguru`-based logging for easier debugging

## How it works

1. **Input** — provide a PMCID (e.g. `PMC1234567`) or a direct URL to the article
2. **Fetch** — the tool retrieves the page via `requests`
3. **Extract** — `trafilatura` (with `BeautifulSoup4` as a fallback) pulls out the main article text, discarding irrelevant HTML
4. **Chunk** — if the article is long, it's split into manageable chunks
5. **Summarise (map)** — each chunk is summarised independently by the LLM
6. **Combine (reduce)** — the chunk summaries are merged into a single, coherent final summary
7. **Output** — the summary is returned in the notebook or displayed in the Gradio UI

## Project structure

```
research-articles-summariser/
├── app.py                      # Gradio web app
├── research_summariser.ipynb   # Jupyter notebook version
├── requirements.txt            # Python dependencies
├── run_app.bat / run_app.ps1   # Convenience scripts to launch the app on Windows
└── README.md
```

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/download) installed locally, with the `llama3.2` model pulled:
  ```bash
  ollama pull llama3.2
  ```
- (Optional) API keys for any cloud LLM provider you choose to use instead of, or alongside, the local model

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/nadim28/research-articles-summariser.git
   cd research-articles-summariser
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. If using cloud APIs, create a `.env` file in the project root and add your API key(s):
   ```
   OPENAI_API_KEY=your_key_here
   ```

## Usage

### Option 1 — Gradio Web App

```bash
python app.py
```

This launches a local web interface (and optionally a temporary public share link) where you can paste a PMCID or article URL and get a summary.

### Option 2 — Jupyter Notebook

```bash
jupyter notebook research_summariser.ipynb
```

Run the cells step by step to see the extraction, chunking, and summarisation process in detail.

## Tech Stack

| Purpose | Library |
|---|---|
| HTTP requests | `requests` |
| Logging | `loguru` |
| Local LLM inference | `ollama` |
| Web UI | `gradio` |
| HTML/XML parsing | `beautifulsoup4` |
| Content extraction | `trafilatura` |
| Progress bars | `tqdm` |
| Notebook support | `ipykernel`, `IPython` |

## Roadmap / Ideas

- [ ] Support for batch summarisation (multiple articles at once)
- [ ] Export summaries to PDF/Markdown
- [ ] Add citation/reference extraction
- [ ] Support additional local models beyond `llama3.2`

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Author

**Nadim Ibne Akhtar**
[GitHub](https://github.com/nadim28)
