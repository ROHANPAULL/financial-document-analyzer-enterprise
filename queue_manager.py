# Redis Queue Configuration and Job Management

import redis
from rq import Queue, Worker
import os
from dotenv import load_dotenv
import json
from datetime import datetime
import hashlib
from typing import Dict, Any, Optional

load_dotenv()

# Redis Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_conn = redis.from_url(REDIS_URL)

# Create queues for different types of analysis
analysis_queue = Queue('financial_analysis', connection=redis_conn, default_timeout=1800)  # 30 minutes
priority_queue = Queue('priority_analysis', connection=redis_conn, default_timeout=3600)  # 1 hour
verification_queue = Queue('document_verification', connection=redis_conn, default_timeout=600)  # 10 minutes

class QueueManager:
    """Manages Redis queues for financial document analysis"""
    
    def __init__(self):
        self.redis_conn = redis_conn
        self.analysis_queue = analysis_queue
        self.priority_queue = priority_queue
        self.verification_queue = verification_queue
    
    def enqueue_analysis(self, job_data: Dict[str, Any], priority: bool = False) -> str:
        """Enqueue a financial analysis job"""
        queue = self.priority_queue if priority else self.analysis_queue
        
        job = queue.enqueue(
            'worker_tasks.process_financial_analysis',
            job_data,
            job_id=job_data['job_id'],
            retry=3,
            job_timeout=1800 if not priority else 3600
        )
        
        return job.id
    
    def enqueue_verification(self, job_data: Dict[str, Any]) -> str:
        """Enqueue a document verification job"""
        job = self.verification_queue.enqueue(
            'worker_tasks.verify_document',
            job_data,
            job_id=f"verify_{job_data['job_id']}",
            retry=2,
            job_timeout=600
        )
        
        return job.id
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get the status of a job"""
        try:
            from rq.job import Job
            job = Job.fetch(job_id, connection=self.redis_conn)
            
            return {
                "id": job.id,
                "status": job.get_status(),
                "result": job.result,
                "created_at": job.created_at,
                "started_at": job.started_at,
                "ended_at": job.ended_at,
                "exc_info": job.exc_info,
                "meta": job.meta
            }
        except Exception as e:
            return None
    
    def get_queue_info(self) -> Dict[str, Any]:
        """Get information about all queues"""
        return {
            "analysis_queue": {
                "length": len(self.analysis_queue),
                "jobs": [job.id for job in self.analysis_queue.jobs]
            },
            "priority_queue": {
                "length": len(self.priority_queue),
                "jobs": [job.id for job in self.priority_queue.jobs]
            },
            "verification_queue": {
                "length": len(self.verification_queue),
                "jobs": [job.id for job in self.verification_queue.jobs]
            }
        }
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job"""
        try:
            from rq.job import Job
            job = Job.fetch(job_id, connection=self.redis_conn)
            job.cancel()
            return True
        except Exception as e:
            return False
    
    def get_failed_jobs(self) -> list:
        """Get all failed jobs"""
        from rq.registry import FailedJobRegistry
        failed_job_registry = FailedJobRegistry(connection=self.redis_conn)
        return failed_job_registry.get_job_ids()
    
    def retry_failed_job(self, job_id: str) -> bool:
        """Retry a failed job"""
        try:
            from rq.job import Job
            job = Job.fetch(job_id, connection=self.redis_conn)
            job.retry()
            return True
        except Exception as e:
            return False

def generate_file_hash(file_content: bytes) -> str:
    """Generate SHA256 hash of file content"""
    return hashlib.sha256(file_content).hexdigest()

def create_job_data(
    job_id: str,
    filename: str,
    file_content: bytes,
    query: str,
    user_id: Optional[int] = None
) -> Dict[str, Any]:
    """Create job data dictionary for queue processing"""
    
    file_hash = generate_file_hash(file_content)
    
    return {
        "job_id": job_id,
        "filename": filename,
        "file_hash": file_hash,
        "file_size": len(file_content),
        "query": query,
        "user_id": user_id,
        "created_at": datetime.utcnow().isoformat(),
        "file_content": file_content.hex()  # Convert bytes to hex string for serialization
    }

# Initialize queue manager
queue_manager = QueueManager()

if __name__ == "__main__":
    # Test Redis connection
    try:
        redis_conn.ping()
        print("✅ Redis connection successful!")
        print(f"Queue info: {queue_manager.get_queue_info()}")
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        print("Make sure Redis server is running on localhost:6379")
