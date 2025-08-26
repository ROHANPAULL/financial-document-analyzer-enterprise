# Redis Queue Worker Script

import os
import sys
from rq import Worker
from queue_manager import redis_conn, analysis_queue, priority_queue, verification_queue
import worker_tasks
from dotenv import load_dotenv

load_dotenv()

def start_worker(queue_names=None, burst=False):
    """Start Redis Queue worker"""
    
    if queue_names is None:
        # Default to all queues with priority order
        queues = [priority_queue, analysis_queue, verification_queue]
        queue_names = ['priority_analysis', 'financial_analysis', 'document_verification']
    else:
        # Map queue names to queue objects
        queue_map = {
            'priority_analysis': priority_queue,
            'financial_analysis': analysis_queue,
            'document_verification': verification_queue
        }
        queues = [queue_map[name] for name in queue_names if name in queue_map]
    
    print(f"🚀 Starting worker for queues: {queue_names}")
    print(f"📊 Redis connection: {redis_conn}")
    
    worker = Worker(queues, connection=redis_conn, name=f"financial-analyzer-worker-{os.getpid()}")
    
    if burst:
        print("⚡ Running in burst mode (process existing jobs and exit)")
        worker.work(burst=True)
    else:
        print("🔄 Running in continuous mode (waiting for new jobs)")
        worker.work()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Redis Queue Worker for Financial Document Analyzer")
    parser.add_argument(
        "--queues", 
        nargs="+", 
        choices=['priority_analysis', 'financial_analysis', 'document_verification'],
        help="Specific queues to process"
    )
    parser.add_argument(
        "--burst", 
        action="store_true", 
        help="Process existing jobs and exit (don't wait for new jobs)"
    )
    
    args = parser.parse_args()
    
    try:
        # Test Redis connection
        redis_conn.ping()
        print("✅ Redis connection successful!")
        
        # Start worker
        start_worker(queue_names=args.queues, burst=args.burst)
        
    except KeyboardInterrupt:
        print("\n🛑 Worker stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error starting worker: {e}")
        print("Make sure Redis server is running and accessible")
        sys.exit(1)
