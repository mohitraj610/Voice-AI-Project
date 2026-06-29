import sys
import json
import logging
import sqlite3

# Configure logging to stderr so it doesn't corrupt stdout JSON-RPC channel
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)

DB_PATH = "platform.db"

def query_database(sql_query: str) -> str:
    """Executes a read-only SQL query on the system SQLite database."""
    logging.info(f"Executing SQL query: {sql_query}")
    try:
        # Keep queries read-only for safety
        upper_query = sql_query.upper()
        if any(keyword in upper_query for keyword in ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER"]):
            return json.dumps({"error": "Read-only query execution allowed."})
            
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(sql_query)
        columns = [description[0] for description in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return json.dumps({"results": results}, indent=2)
    except Exception as e:
        logging.error(f"SQL execution error: {e}")
        return json.dumps({"error": str(e)})

def search_knowledge_base(query: str) -> str:
    """Searches a mock vector/text knowledge base for documentation answers."""
    logging.info(f"Searching knowledge base for: {query}")
    mock_kb = [
        {"title": "Samvaad Voice Specs", "content": "Sarvam Samvaad supports TTS and STT in 10+ Indian languages. Average voice response latency is < 200ms."},
        {"title": "Content Studio Dubbing Flow", "content": "Dubbing is completed asynchronously. Use /api/queue/status to track. Translation supports custom translation glossaries."},
        {"title": "Model Context Protocol Info", "content": "MCP uses JSON-RPC over stdio. Tool calling lists tools, runs calls, and pipes stdout/stdin inputs."},
        {"title": "ARYA Agent Systems", "content": "ARYA leverages SQLite conversation tables for state management and memory retention across multi-turn runs."}
    ]
    # Tokenized keyword search
    matches = []
    stopwords = {"what", "is", "the", "of", "in", "to", "for", "and", "a", "an", "on", "with"}
    query_tokens = [w.strip("?,.!") for w in query.lower().split() if w.strip("?,.!") not in stopwords]
    
    for doc in mock_kb:
        doc_text = (doc["title"] + " " + doc["content"]).lower()
        if any(token in doc_text for token in query_tokens):
            matches.append(doc)
            
    return json.dumps({"matches": matches if matches else "No matching documents found."}, indent=2)


def enqueue_dubbing_job(source_text: str, target_lang: str) -> str:
    """Simulates enqueuing a high-throughput dubbing/translation workflow."""
    logging.info(f"Enqueuing dubbing job: {source_text[:30]}... -> {target_lang}")
    try:
        import uuid
        job_id = str(uuid.uuid4())
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Ensure table exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS background_jobs (
                id TEXT PRIMARY KEY,
                task_type TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL,
                result TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        payload_data = json.dumps({"source_text": source_text, "target_lang": target_lang})
        cursor.execute(
            "INSERT INTO background_jobs (id, task_type, status, payload) VALUES (?, ?, ?, ?)",
            (job_id, "dubbing", "pending", payload_data)
        )
        conn.commit()
        conn.close()
        return json.dumps({"status": "success", "job_id": job_id, "message": "Job successfully enqueued."})
    except Exception as e:
        logging.error(f"Failed to enqueue dubbing job: {e}")
        return json.dumps({"error": str(e)})

# List of all available tools
TOOLS = [
    {
        "name": "query_database",
        "description": "Execute a read-only SQL SELECT query on the platform's SQLite database.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sql_query": {"type": "string", "description": "The exact SQL select statement to run."}
            },
            "required": ["sql_query"]
        }
    },
    {
        "name": "search_knowledge_base",
        "description": "Search the local product knowledge base for documentation, guides, or specifications.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keywords or semantic questions."}
            },
            "required": ["query"]
        }
    },
    {
        "name": "enqueue_dubbing_job",
        "description": "Trigger an async background dubbing/translation process for audio content.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_text": {"type": "string", "description": "The script text to dub or translate."},
                "target_lang": {"type": "string", "description": "Target language (e.g. Hindi, Tamil, Telugu, English)."}
            },
            "required": ["source_text", "target_lang"]
        }
    }
]

def handle_request(req):
    method = req.get("method")
    params = req.get("params", {})
    req_id = req.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "serverInfo": {"name": "sarvam-fdse-mcp-server", "version": "1.0.0"}
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": TOOLS}
        }

    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        logging.info(f"Calling tool: {tool_name} with arguments: {arguments}")
        
        if tool_name == "query_database":
            res_content = query_database(arguments.get("sql_query"))
        elif tool_name == "search_knowledge_base":
            res_content = search_knowledge_base(arguments.get("query"))
        elif tool_name == "enqueue_dubbing_job":
            res_content = enqueue_dubbing_job(arguments.get("source_text"), arguments.get("target_lang"))
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{tool_name}' not found."}
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": res_content}]
            }
        }

    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method '{method}' not found."}
        }

def main():
    logging.info("Starting MCP stdio server...")
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            
            logging.info(f"Received raw data: {line}")
            req = json.loads(line)
            resp = handle_request(req)
            
            # Send response to stdout
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
        except Exception as e:
            logging.error(f"Error in stdio loop: {e}")
            err_resp = {
                "jsonrpc": "2.0",
                "error": {"code": -32603, "message": str(e)}
            }
            sys.stdout.write(json.dumps(err_resp) + "\n")
            sys.stdout.flush()

if __name__ == "__main__":
    main()
