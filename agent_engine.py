import sqlite3
import json
import subprocess
import os
import sys
import logging
from db import get_db_connection

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

MCP_SERVER_PATH = os.path.join(os.path.dirname(__file__), "mcp_server.py")

class AgentOrchestrator:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.history = self._load_history()
        
    def _load_history(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT role, content FROM conversation_history WHERE session_id = ? ORDER BY id ASC",
            (self.session_id,)
        )
        history = [{"role": row[0], "content": row[1]} for row in cursor.fetchall()]
        conn.close()
        return history

    def _save_message(self, role: str, content: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO conversation_history (session_id, role, content) VALUES (?, ?, ?)",
            (self.session_id, role, content)
        )
        conn.commit()
        conn.close()
        self.history.append({"role": role, "content": content})

    def run_mcp_tool(self, tool_name: str, arguments: dict) -> str:
        """Invokes a tool on our custom MCP Server running as a subprocess (JSON-RPC stdio)."""
        logging.info(f"Orchestrator invoking MCP tool: {tool_name}")
        try:
            # Build JSON-RPC request payload
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            # Start MCP server subprocess
            p = subprocess.Popen(
                [sys.executable, MCP_SERVER_PATH],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Send tool call request
            stdout, stderr = p.communicate(input=json.dumps(payload) + "\n")
            
            if stderr:
                logging.warning(f"MCP Stderr logs: {stderr}")
                
            response = json.loads(stdout.strip())
            if "error" in response:
                return f"Error: {response['error'].get('message')}"
            
            # Extract content text output
            content = response["result"]["content"][0]["text"]
            return content
        except Exception as e:
            logging.error(f"Error calling MCP Tool: {e}")
            return f"Failed to execute tool: {str(e)}"

    def process_input(self, text: str) -> dict:
        """Processes user input, runs agent loops, invokes MCP tools, and returns response."""
        self._save_message("user", text)
        
        reasoning_steps = []
        reasoning_steps.append("Classifying intent & routing workflow...")
        
        # 1. Routing classification logic (Simulated LLM router)
        text_lower = text.lower()
        route = "chat"
        tool_to_call = None
        args = {}
        
        if "select" in text_lower or "inventory" in text_lower or "metrics" in text_lower or "database" in text_lower:
            route = "database_query"
            tool_to_call = "query_database"
            # Simple query extraction
            if "select" in text_lower:
                start_idx = text_lower.find("select")
                sql = text[start_idx:]
                # strip ending question mark if any
                if sql.endswith("?"):
                    sql = sql[:-1]
                args = {"sql_query": sql.strip()}
            else:
                args = {"sql_query": "SELECT * FROM product_inventory LIMIT 5;"}
                
        elif "dub" in text_lower or "translate" in text_lower or "enqueue" in text_lower:
            route = "async_job"
            tool_to_call = "enqueue_dubbing_job"
            
            # Extract target language
            target_lang = "Hindi"
            if "tamil" in text_lower:
                target_lang = "Tamil"
            elif "telugu" in text_lower:
                target_lang = "Telugu"
            elif "english" in text_lower:
                target_lang = "English"
                
            args = {"source_text": text, "target_lang": target_lang}
            
        elif "specs" in text_lower or "latency" in text_lower or "mcp" in text_lower or "how to" in text_lower or "documentation" in text_lower:
            route = "kb_search"
            tool_to_call = "search_knowledge_base"
            args = {"query": text}

        # 2. Tool Execution Step
        if tool_to_call:
            reasoning_steps.append(f"Intent classified as '{route}'. Triggering MCP tool '{tool_to_call}'...")
            tool_result = self.run_mcp_tool(tool_to_call, args)
            reasoning_steps.append(f"MCP tool response received. Generating final synthesized response...")
            
            # Generate response incorporating tool results
            if route == "database_query":
                final_response = f"Here is the database output for your query:\n\n{tool_result}"
            elif route == "async_job":
                final_response = f"Your async dubbing job has been scheduled successfully!\n\nDetails: {tool_result}"
            else:
                final_response = f"Based on the product documentation:\n\n{tool_result}"
        else:
            reasoning_steps.append("Intent classified as standard conversational response. Generating reply...")
            final_response = f"I am the Sarvam AI FDSE Practice Agent. I can query our SQLite databases, search product specifications, or queue translations. Try asking: 'Show all product inventory' or 'Translate this sentence to Hindi'."

        self._save_message("agent", final_response)
        
        return {
            "response": final_response,
            "reasoning_steps": reasoning_steps
        }
