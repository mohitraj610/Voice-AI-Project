# Voice & Agentic Workflow Platform (SVAWP) - Technical Architecture

This document describes the complete architecture, data flow, component specifications, and step-by-step implementation guide for the **Sovereign Voice & Agentic Workflow Platform**. This project serves as a showcase of the production-grade Python engineering, custom multi-agent routing, Model Context Protocol (MCP) tool interaction, voice-streaming pipelines, and async event queues required for the Forward Deployed Software Engineer (FDSE) role at Sarvam AI.

---

## 1. System Architecture

The platform is designed to be fully modular, running entirely in Python with zero high-level agent frameworks (no LangChain, CrewAI, or LangGraph) to show absolute mastery over low-level AI engineering patterns.

```mermaid
flowchart TB
    subgraph Client Space
        UI[Glassmorphism Web UI] <-->|WebSocket: Audio / Reasoning | API[FastAPI Web Server]
    end

    subgraph Service Layer (FastAPI)
        API <-->|Route Requests| Engine[Agent Engine]
        API -->|Enqueue Audio/Jobs| Queue[Task Queue / Worker]
    end

    subgraph Agent Core
        Engine <-->|Router Agent| DB[(SQLite State & Memory)]
        Engine <-->|Orchestrator Agent| MCPServer[Custom MCP Server]
        MCPServer <-->|JSON-RPC over stdio| DB
    end

    subgraph Background Execution
        Queue -->|Processes Async Tasks| Worker[Queue Worker Thread]
        Worker -->|Simulate TTS/STT/Dubbing| Voice[Voice Pipeline Engine]
    end
```

---

## 2. Component Specifications

### 2.1 Custom MCP Server (`mcp_server.py`)
Model Context Protocol (MCP) is an open-standard JSON-RPC protocol allowing foundation models to access data sources and tools.
- **Protocol**: JSON-RPC 2.0 over standard I/O (stdin/stdout).
- **Supported Schema**:
  - `list_tools`: Returns available tools (JSON schemas).
  - `call_tool`: Invokes a specified tool with arguments and returns a text/JSON result.
- **Exposed Tools**:
  - `query_database(sql_query: str)`: Read-only access to query database contents.
  - `search_knowledge_base(query: str)`: Basic semantic text search (simulating RAG over files).
  - `enqueue_dubbing_job(source_text: str, target_lang: str)`: Triggers long-running background translation/dubbing.

### 2.2 Agent Orchestration Engine (`agent_engine.py`)
Designed from scratch using plain Python classes and raw LLM API calls.
- **Router Agent**: Analyzes incoming messages, classifies intent (e.g., Q&A, Voice/Dubbing trigger, direct SQL query), and extracts key parameters.
- **Execution Agent**: Interacts with the MCP server using JSON-RPC, parsing tool requests from LLM outputs, executing them, and feeding the tool responses back to the LLM context.
- **Memory Manager**: Automatically logs conversations, system states, and agent execution steps to SQLite. Uses short-term sliding window context and long-term search-based memory retrieval.

### 2.3 Event-Driven Async Queue (`task_queue.py`)
- Emulates production brokers like SQS/Kafka using a thread-safe SQLite-backed queue table.
- A background daemon worker fetches pending items, executes long-running translation or dubbing jobs, and writes status logs.
- Prevents blocking the main FastAPI thread, keeping API endpoints fast and reliable.

### 2.4 Voice Processing & Dubbing Pipeline (`voice_pipeline.py`)
- Emulates Sarvam’s translation, TTS (Text-to-Speech), and STT (Speech-to-Text) APIs.
- Simulates real-time audio chunking, translating audio-to-text, and generating localized audio files for download/playback.

### 2.5 FastAPI Web Service (`main.py`)
- Standard FastAPI application exposing:
  - `/api/chat` (HTTP POST) for agent interactions.
  - `/api/voice/process` (HTTP POST) for uploading raw audio files.
  - `/api/queue/status` (HTTP GET) for checking background task progress.
  - `/api/mcp/invoke` (HTTP POST) to run tools directly.
- Serves the frontend folder containing a beautiful glassmorphism dashboard.

---

## 3. Data & Communication Flows

### 3.1 Voice Chat Execution Flow
1. **Audio Recording**: User records voice on the Web UI.
2. **Audio Upload**: Raw audio is POSTed to `/api/voice/process`.
3. **STT (Speech-to-Text)**: Audio is transcribed to text.
4. **Router Execution**: The transcribed text is sent to the `Router Agent` to determine the workflow.
5. **Tool Calling Loop (MCP)**:
   - The `Execution Agent` discovers that external database querying or knowledge search is needed.
   - It issues a tool call request.
   - The platform executes the tool on `mcp_server.py` and feeds the result back to the LLM.
6. **Synthesis**: The LLM constructs the final answer in the user's language.
7. **TTS (Text-to-Speech)**: The answer is converted back into synthesized speech.
8. **Response**: UI plays the audio and displays the step-by-step agent reasoning logs.

---

## 4. Database Schema (SQLite)

```sql
-- Conversations Table (Memory)
CREATE TABLE IF NOT EXISTS conversation_history (
    id INTEGER PRIMARY KEY AUTOCTINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL, -- 'user', 'agent', 'system', 'tool'
    content TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Background Queue Jobs
CREATE TABLE IF NOT EXISTS background_jobs (
    id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL, -- 'dubbing', 'translation'
    status TEXT NOT NULL, -- 'pending', 'processing', 'completed', 'failed'
    payload TEXT NOT NULL, -- JSON formatted data
    result TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 5. Implementation Roadmap

1. **Phase 1: Setup & Custom MCP Server**:
   - Establish the project folder layout.
   - Implement `mcp_server.py` handling JSON-RPC input/output.
2. **Phase 2: Database & Async Queue**:
   - Write SQLite schemas.
   - Implement background daemon workers and queue managers in `task_queue.py`.
3. **Phase 3: Agent Orchestration Engine**:
   - Develop custom prompts and the execution loop.
   - Integrate tool execution via the MCP Server.
4. **Phase 4: Voice & Web Application**:
   - Build STT/TTS mock pipeline.
   - Implement FastAPI server (`main.py`).
   - Create HTML/CSS/JS frontend dashboard.
5. **Phase 5: Evaluation & Metrics**:
   - Create `evaluator.py` to benchmark latency and correctness.
