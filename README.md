# Prompt Toolkit

[![CI](https://github.com/Levalt1/prompt-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Levalt1/prompt-toolkit/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-2ea44f)
![License: MIT](https://img.shields.io/badge/license-MIT-c084fc)

A lightweight, zero-dependency Python CLI to search, manage, import, export, and execute AI prompts — compatible with [`prompts.chat`](https://github.com/Levalt1/prompts.chat) (`prompts.csv`) and **Azure OpenAI / OpenAI-compatible** APIs.

---

## Features
- **Zero external dependencies:** built strictly on the Python 3.11+ standard library (`argparse`, `csv`, `json`, `urllib.request`).
- **Local Prompt Library:** `list`, `search`, `add`, and `remove` prompts stored cleanly in JSON.
- **`prompts.chat` CSV Import:** pull community prompts directly from local CSV files or raw URLs with automatic deduplication.
- **Markdown Export:** export your curated collection to a clean Markdown document.
- **API Execution (`run`):** run any saved prompt against **Azure OpenAI** or any **OpenAI-compatible** chat completions endpoint.
- **Tested & Automated:** full `unittest` suite verified across Python 3.11–3.13 via GitHub Actions.

---

## Quick Start

```bash
git clone https://github.com/Levalt1/prompt-toolkit.git
cd prompt-toolkit

# List built-in prompts
python3 prompt_cli.py list

# Search by keyword
python3 prompt_cli.py search "assembly"

# Add or remove a prompt
python3 prompt_cli.py add "Code Reviewer" "Review the code for bugs, clarity, and edge cases."
python3 prompt_cli.py remove "Code Reviewer"

# Import prompts from prompts.chat CSV (local file or URL)
python3 prompt_cli.py import-csv https://raw.githubusercontent.com/Levalt1/prompts.chat/main/prompts.csv --limit 25

# Export saved prompts to Markdown
python3 prompt_cli.py export-md prompts.md
```

### Running Prompts with Azure OpenAI / OpenAI

```bash
# Azure OpenAI
export AZURE_OPENAI_ENDPOINT="https://<your-resource>.openai.azure.com"
export AZURE_OPENAI_API_KEY="<your-key>"
export AZURE_OPENAI_DEPLOYMENT="gpt-4o-mini"

python3 prompt_cli.py run "Python Code Reviewer" --input "def add(a,b): return a+b"
```

*(Alternatively, set `OPENAI_API_KEY`, plus optional `OPENAI_BASE_URL` and `OPENAI_MODEL`.)*

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## Project Structure

```text
.
├── .github/workflows/ci.yml   # Multi-version Python test matrix
├── tests/test_prompt_cli.py   # Unit tests for CLI commands & CSV import
├── prompt_cli.py              # CLI implementation (stdlib only)
├── requirements.txt           # Optional SDK notes
├── LICENSE                    # MIT License
└── README.md
```
