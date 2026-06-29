import sqlite3
import os

DB_PATH = "platform.db"

def get_db_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Conversation history (agent memory)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 2. Background task queue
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
    
    # 3. Reference DB data to allow querying via query_database tool
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS product_inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            stock_count INTEGER NOT NULL,
            unit_price REAL NOT NULL
        )
    ''')
    
    # Insert some dummy records if empty
    cursor.execute("SELECT COUNT(*) FROM product_inventory")
    if cursor.fetchone()[0] == 0:
        cursor.executemany('''
            INSERT INTO product_inventory (product_name, stock_count, unit_price)
            VALUES (?, ?, ?)
        ''', [
            ("Indus-Large API Token Pack", 5000, 15.00),
            ("Samvaad Voice Credits", 250000, 0.05),
            ("Content Studio Minutes", 1200, 4.50),
            ("ARYA Agent Nodes", 85, 120.00)
        ])
        
    cursor.execute("SELECT COUNT(*) FROM system_metrics")
    if cursor.fetchone()[0] == 0:
        cursor.executemany('''
            INSERT INTO system_metrics (metric_name, metric_value)
            VALUES (?, ?)
        ''', [
            ("api_latency_ms", 185.2),
            ("agent_success_rate", 0.94),
            ("queue_backlog_size", 0.0),
            ("voice_stt_accuracy", 0.912)
        ])
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
