import time
import json
import statistics
import logging
from agent_engine import AgentOrchestrator
from db import init_db

logging.basicConfig(level=logging.ERROR) # Suppress standard worker logging for clean output

# Benchmark test cases
TEST_CASES = [
    {
        "input": "Show all product inventory",
        "expected_route": "query_database",
        "keywords_in_output": ["results", "Indus-Large API Token Pack", "Samvaad Voice Credits"]
    },
    {
        "input": "SELECT stock_count, unit_price FROM product_inventory WHERE stock_count < 10000;",
        "expected_route": "query_database",
        "keywords_in_output": ["results", "unit_price"]
    },
    {
        "input": "What is the average latency of Samvaad?",
        "expected_route": "search_knowledge_base",
        "keywords_in_output": ["Samvaad supports TTS", "latency"]
    },
    {
        "input": "Translate: We are deploying AI for India to Hindi",
        "expected_route": "enqueue_dubbing_job",
        "keywords_in_output": ["job_id", "enqueued"]
    },
    {
        "input": "Hello agent! Tell me who you are.",
        "expected_route": "chat",
        "keywords_in_output": ["Practice Agent", "Sarvam"]
    }
]

def run_evaluation():
    print("=" * 60)
    print("SARVAM FDSE EVALUATION & BENCHMARK SUITE")
    print("=" * 60)
    print("Initializing test database...")
    init_db()
    
    session_id = "eval-session-101"
    orchestrator = AgentOrchestrator(session_id)
    
    latencies = []
    correct_routes = 0
    keyword_matches = 0
    total_tests = len(TEST_CASES)
    
    print(f"Running {total_tests} evaluation scenarios...\n")
    
    for idx, test in enumerate(TEST_CASES, 1):
        print(f"Test #{idx}: Input: '{test['input']}'")
        
        start_time = time.perf_counter()
        result = orchestrator.process_input(test["input"])
        end_time = time.perf_counter()
        
        latency = (end_time - start_time) * 1000 # convert to ms
        latencies.append(latency)
        
        # Verify routing correctness by parsing reasoning logs
        trace = result["reasoning_steps"]
        detected_route = "chat"
        for step in trace:
            if "query_database" in step:
                detected_route = "query_database"
            elif "search_knowledge_base" in step:
                detected_route = "search_knowledge_base"
            elif "enqueue_dubbing_job" in step:
                detected_route = "enqueue_dubbing_job"
                
        is_route_correct = (detected_route == test["expected_route"])
        if is_route_correct:
            correct_routes += 1
            
        # Verify output content keywords
        output_lower = result["response"].lower()
        match_success = True
        for kw in test["keywords_in_output"]:
            if kw.lower() not in output_lower:
                match_success = False
                break
                
        if match_success:
            keyword_matches += 1
            
        status = "PASSED" if (is_route_correct and match_success) else "FAILED"
        print(f"  -> Latency: {latency:.2f}ms")
        print(f"  -> Detected Route: '{detected_route}' (Expected: '{test['expected_route']}') - {'OK' if is_route_correct else 'FAIL'}")
        print(f"  -> Output keyword check: {'OK' if match_success else 'FAIL'}")
        print(f"  -> Case Overall Status: {status}\n")

    # Calculate statistics
    avg_latency = statistics.mean(latencies)
    p95_latency = statistics.quantiles(latencies, n=20)[18] # 95th percentile
    routing_accuracy = (correct_routes / total_tests) * 100
    keyword_accuracy = (keyword_matches / total_tests) * 100
    
    print("=" * 60)
    print("EVALUATION SUMMARY & METRICS")
    print("=" * 60)
    print(f"Total Tests Executed: {total_tests}")
    print(f"Agent Intent Routing Accuracy : {routing_accuracy:.1f}%")
    print(f"Response Content Accuracy      : {keyword_accuracy:.1f}%")
    print(f"Average Turn Latency           : {avg_latency:.2f}ms")
    print(f"P95 Turn Latency               : {p95_latency:.2f}ms")
    print("=" * 60)

if __name__ == "__main__":
    run_evaluation()
