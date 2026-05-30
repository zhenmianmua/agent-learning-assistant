# Smart Learning Assistant Agent

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

An AI-powered learning assistant built with DeepSeek API and Function Calling.
The agent autonomously searches the web, fetches articles, queries a local
knowledge base, and maintains multi-turn conversations.

## Features

- **Autonomous Tool Use**: LLM decides when to search, fetch, or query the knowledge base
- **Web Search**: DuckDuckGo integration for real-time information retrieval
- **Content Extraction**: Fetch and parse web pages for detailed reading
- **Conversation Memory**: Sliding-window context with optional summarization
- **Knowledge Base (RAG)**: Local document retrieval via ChromaDB + Sentence Transformers
- **Extensible Tools**: Modular tool system — add new tools by registering a function and its JSON Schema

## Architecture

```text
User Query → Agent Core (Think → Act → Observe loop) → Tools → Response
                                ↕
                       Conversation Memory
                                ↕
                         Knowledge Base (RAG)
```

## Project Structure

```text
agent-learning-assistant/
├── agent.py                 # Agent main loop (with memory + KB tools)
├── agent(no_memory).py      # Agent variant without memory/KB
├── memory.py                # Conversation memory system
├── config.py                # API key and configuration loader
├── tools/
│   ├── __init__.py
│   ├── web_search.py        # DuckDuckGo search tool
│   ├── web_fetch.py         # Web page content extractor
│   └── knowledge_base.py    # ChromaDB-based local knowledge base
├── all-MiniLM-L6-v2/        # Local embedding model files
├── kb_data/                 # Persisted ChromaDB storage
├── 01_basic_chat.py         # Tutorial: basic DeepSeek API chat
├── 02_first_tool_call.py    # Tutorial: first Function Calling example
├── test.py                  # Unit tests for KB tools
├── test_kb_integration.py   # Integration tests (pipeline + LLM E2E)
├── requirements.txt         # Python dependencies
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.10+
- A [DeepSeek API key](https://platform.deepseek.com/)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd agent-learning-assistant

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root (or copy the existing one):

```ini
DEEPSEEK_API_KEY=sk-your-api-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

### Usage

**Interactive chat (with memory + knowledge base):**

```bash
python agent.py
```

**Single-turn agent (no memory):**

```bash
python agent(no_memory).py
```

**Run tests:**

```bash
python test.py
python test_kb_integration.py
```

## Tech Stack

| Component | Technology | Purpose |
| --- | --- | --- |
| LLM | DeepSeek API (deepseek-v4-flash) | Function Calling, reasoning |
| SDK | openai | OpenAI-compatible API client |
| Search | ddgs (DuckDuckGo) | Free web search, no API key needed |
| Web Scraping | requests + BeautifulSoup4 | Content extraction |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) | Document vectorization |
| Vector DB | ChromaDB | Local persistent vector storage |
| Config | python-dotenv | Environment variable management |

## License

MIT
