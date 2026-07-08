# 🚀 Insurance Claim Support AI Agent

An **Agentic AI-powered insurance claim support system** that combines **LangMem**, **Retrieval-Augmented Generation (RAG)**, and **LLM-powered agents** to help support teams generate **faster, policy-aware, and context-rich claim responses**.

The system leverages customer history, insurance policy documents, and operational data to assist claim adjusters in drafting accurate responses while maintaining consistency with company policies.

---

## 📌 Problem Statement

Insurance claim processing often requires support teams to combine multiple sources of information, including:

- Customer profile and previous interactions
- Insurance policy and regulatory documents
- Open tickets and workload information
- Company-specific support guidelines

Searching across these sources manually is time-consuming and often leads to inconsistent responses.

This project centralizes all relevant information into a single AI-powered workflow, enabling support agents to respond more efficiently and accurately.

---

# ✨ Features

- 🤖 AI-generated insurance claim response drafts
- 🧠 Long-term customer memory using **LangMem**
- 📚 RAG-based semantic search over policy documents using **ChromaDB**
- 🔍 Tool-enabled reasoning for customer plan and workload lookup
- ⚡ FastAPI backend with modular REST APIs
- 📊 Streamlit dashboard for support agents
- 💾 SQLite-based ticket and customer management

---

# 🛠 Tech Stack

| Category | Technologies |
|-----------|--------------|
| Language | Python |
| Backend | FastAPI |
| AI Framework | LangChain, LangGraph |
| Memory | LangMem |
| Vector Database | ChromaDB |
| Database | SQLite |
| Frontend | Streamlit |
| LLMs | Groq, Google AI APIs |

---

# 🏗 Architecture

```
                 ┌──────────────────────┐
                 │   Streamlit UI       │
                 └──────────┬───────────┘
                            │
                     FastAPI REST APIs
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
 LangGraph Agent      LangMem Memory      RAG Retriever
        │                   │                   │
        └──────────────┬────┴──────────────┬────┘
                       ▼                   ▼
                 ChromaDB Vector DB    SQLite Database
```

---

# 📂 Project Structure

```
Insurance-Claim-Support-AI-Agent/
│
├── app.py                     # Streamlit dashboard
├── main.py                    # FastAPI entry point
│
├── customer_support_agent/
│   ├── api/                   # API routes
│   ├── services/              # Business logic
│   ├── integrations/          # RAG, Memory & AI tools
│   ├── repositories/          # SQLite data access
│   └── schemas/               # Request/Response models
│
├── knowledge_base/            # Insurance policy documents
└── README.md
```

---

# ⚙️ Prerequisites

- Python 3.12+
- Groq API Key
- *(Optional)* Google AI API Key

---

# 🚀 Installation

```bash
git clone https://github.com/your-username/insurance-claim-support-ai-agent.git

cd insurance-claim-support-ai-agent

python -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate

pip install -e .
```

---

# 🔐 Environment Variables

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
```

---

# ▶️ Running the Application

## Start the FastAPI Server

```bash
python main.py
```

API Endpoint:

```
http://localhost:8000
```

---

## Launch the Streamlit Dashboard

```bash
streamlit run app.py
```

---

# 🔄 Workflow

```text
Customer Ticket
       │
       ▼
Retrieve Customer Memory
       │
       ▼
Search Relevant Policy Documents
       │
       ▼
LLM + LangGraph Agent
       │
       ▼
Generate Claim Response Draft
       │
       ▼
Review & Approve
       │
       ▼
Store Important Information in Memory
```

---

# 📡 API Modules

The application provides APIs for:

- Customer ticket management
- AI draft generation
- Knowledge base ingestion
- Memory retrieval
- Health monitoring

---

# 🚀 Future Improvements

- Multi-turn conversational support
- Human-in-the-loop approval workflow
- Advanced observability and analytics
- Cloud deployment with authentication
- Multi-agent orchestration for complex claim scenarios

---

# 📄 License

This project is licensed under the **MIT License**.
