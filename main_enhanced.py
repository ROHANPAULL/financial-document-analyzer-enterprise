# Enhanced FastAPI Application with Redis Queue and Database Integration

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import os
import uuid
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
import json

# Database imports
from database import get_db, create_tables, User, AnalysisJob, AnalysisResult, DocumentMetadata, AnalysisStatus

# Queue imports
from queue_manager import queue_manager, create_job_data

# Original crew imports for backwards compatibility
from crewai import Crew, Process
from agents import financial_analyst
from task import analyze_financial_document_task

app = FastAPI(
    title="Financial Document Analyzer - Professional Edition",
    description="AI-powered financial document analysis with concurrent processing and database storage",
    version="2.0.0"
)

# Initialize database tables on startup
@app.on_event("startup")
async def startup_event():
    create_tables()
    print("✅ Database tables initialized")

# Legacy synchronous processing function (kept for backward compatibility)
def run_crew(query: str, file_path: str="data/TSLA-Q2-2025-Update.pdf"):
    """Legacy function to run the crew synchronously"""
    financial_crew = Crew(
        agents=[financial_analyst],
        tasks=[analyze_financial_document_task],
        process=Process.sequential,
    )
    
    result = financial_crew.kickoff({'query': query, 'file_path': file_path})
    return result

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Financial Document Analyzer API v2.0 is running",
        "features": [
            "Concurrent request processing with Redis Queue",
            "Database storage for analysis results",
            "User management",
            "Job status tracking",
            "Comprehensive financial analysis"
        ],
        "endpoints": {
            "health": "GET /",
            "analyze_async": "POST /analyze",
            "analyze_sync": "POST /analyze_document", 
            "job_status": "GET /jobs/{job_id}",
            "user_jobs": "GET /users/{user_id}/jobs",
            "queue_status": "GET /queue/status"
        }
    }

@app.post("/analyze")
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    priority: bool = Form(default=False),
    user_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db)
):
    """
    Analyze financial document asynchronously using Redis Queue
    Returns job ID for status tracking
    """
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Validate file
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        if len(file_content) > 50 * 1024 * 1024:  # 50MB limit
            raise HTTPException(status_code=400, detail="File size exceeds 50MB limit")
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
        
        # Create job record in database
        job_record = AnalysisJob(
            job_id=job_id,
            user_id=user_id,
            filename=file.filename,
            query=query,
            status=AnalysisStatus.PENDING
        )
        db.add(job_record)
        db.commit()
        
        # Create job data for queue
        job_data = create_job_data(
            job_id=job_id,
            filename=file.filename,
            file_content=file_content,
            query=query,
            user_id=user_id
        )
        
        # Enqueue the job
        queue_job_id = queue_manager.enqueue_analysis(job_data, priority=priority)
        
        return {
            "status": "accepted",
            "job_id": job_id,
            "queue_job_id": queue_job_id,
            "message": f"Analysis job queued successfully. Use GET /jobs/{job_id} to check status.",
            "estimated_completion": "5-15 minutes depending on queue load",
            "priority": priority
        }
        
    except Exception as e:
        # Clean up database record if created
        if 'job_record' in locals():
            try:
                db.delete(job_record)
                db.commit()
            except:
                pass
        
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """Get the status and results of an analysis job"""
    
    # Get job from database
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get queue status
    queue_status = queue_manager.get_job_status(job_id)
    
    # Get analysis results if completed
    results = []
    if job.status == AnalysisStatus.COMPLETED:
        results = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).all()
        results = [
            {
                "analysis_type": r.analysis_type,
                "executive_summary": r.executive_summary,
                "key_metrics": r.key_metrics,
                "recommendations": r.recommendations,
                "risk_factors": r.risk_factors,
                "created_at": r.created_at
            }
            for r in results
        ]
    
    # Get document metadata
    metadata = db.query(DocumentMetadata).filter(DocumentMetadata.job_id == job_id).first()
    
    return {
        "job_id": job_id,
        "filename": job.filename,
        "query": job.query,
        "status": job.status.value,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "error_message": job.error_message,
        "queue_status": queue_status,
        "document_metadata": {
            "original_filename": metadata.original_filename if metadata else None,
            "file_size": metadata.file_size if metadata else None,
            "document_type": metadata.document_type if metadata else None,
            "company_name": metadata.company_name if metadata else None,
            "reporting_period": metadata.reporting_period if metadata else None
        } if metadata else None,
        "results": results
    }

@app.get("/jobs/{job_id}/results")
async def get_job_results(
    job_id: str, 
    analysis_type: Optional[str] = Query(None, description="Filter by analysis type"),
    db: Session = Depends(get_db)
):
    """Get detailed results for a completed analysis job"""
    
    # Verify job exists and is completed
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != AnalysisStatus.COMPLETED:
        raise HTTPException(status_code=400, detail=f"Job is not completed. Current status: {job.status.value}")
    
    # Query results
    query = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id)
    
    if analysis_type:
        query = query.filter(AnalysisResult.analysis_type == analysis_type)
    
    results = query.all()
    
    if not results:
        raise HTTPException(status_code=404, detail="No results found for this job")
    
    return {
        "job_id": job_id,
        "filename": job.filename,
        "query": job.query,
        "completed_at": job.completed_at,
        "results": [
            {
                "analysis_type": r.analysis_type,
                "result_data": r.result_data,
                "executive_summary": r.executive_summary,
                "key_metrics": r.key_metrics,
                "recommendations": r.recommendations,
                "risk_factors": r.risk_factors,
                "created_at": r.created_at
            }
            for r in results
        ]
    }

@app.get("/users/{user_id}/jobs")
async def get_user_jobs(
    user_id: int,
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(10, description="Number of jobs to return"),
    offset: int = Query(0, description="Number of jobs to skip"),
    db: Session = Depends(get_db)
):
    """Get analysis jobs for a specific user"""
    
    query = db.query(AnalysisJob).filter(AnalysisJob.user_id == user_id)
    
    if status:
        try:
            status_enum = AnalysisStatus(status.lower())
            query = query.filter(AnalysisJob.status == status_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    
    total = query.count()
    jobs = query.order_by(AnalysisJob.created_at.desc()).offset(offset).limit(limit).all()
    
    return {
        "user_id": user_id,
        "total_jobs": total,
        "jobs": [
            {
                "job_id": job.job_id,
                "filename": job.filename,
                "query": job.query,
                "status": job.status.value,
                "created_at": job.created_at,
                "completed_at": job.completed_at
            }
            for job in jobs
        ],
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": total
        }
    }

@app.get("/queue/status")
async def get_queue_status():
    """Get current queue status and statistics"""
    
    queue_info = queue_manager.get_queue_info()
    failed_jobs = queue_manager.get_failed_jobs()
    
    return {
        "queue_info": queue_info,
        "failed_jobs_count": len(failed_jobs),
        "failed_jobs": failed_jobs[:10],  # Show first 10 failed jobs
        "system_status": "operational",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/queue/retry/{job_id}")
async def retry_failed_job(job_id: str):
    """Retry a failed job"""
    
    success = queue_manager.retry_failed_job(job_id)
    
    if success:
        return {"message": f"Job {job_id} has been queued for retry"}
    else:
        raise HTTPException(status_code=404, detail="Job not found or cannot be retried")

@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str, db: Session = Depends(get_db)):
    """Cancel a pending or processing job"""
    
    # Get job from database
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status in [AnalysisStatus.COMPLETED, AnalysisStatus.FAILED]:
        raise HTTPException(status_code=400, detail=f"Cannot cancel job with status: {job.status.value}")
    
    # Cancel in queue
    success = queue_manager.cancel_job(job_id)
    
    if success:
        # Update database
        job.status = AnalysisStatus.FAILED
        job.error_message = "Job cancelled by user"
        job.completed_at = datetime.utcnow()
        db.commit()
        
        return {"message": f"Job {job_id} has been cancelled"}
    else:
        raise HTTPException(status_code=500, detail="Failed to cancel job")

# Legacy endpoint for backward compatibility
@app.post("/analyze_document")
async def analyze_document_sync(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    """
    Legacy synchronous endpoint for backward compatibility
    Note: This processes immediately and may cause timeouts for large files
    """
    
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"
    
    try:
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
            
        # Process the financial document with all analysts
        response = run_crew(query=query.strip(), file_path=file_path)
        
        return {
            "status": "success",
            "query": query,
            "analysis": str(response),
            "file_processed": file.filename,
            "note": "This is the legacy synchronous endpoint. Consider using POST /analyze for better performance."
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing financial document: {str(e)}")
    
    finally:
        # Clean up uploaded file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass  # Ignore cleanup errors

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_enhanced:app", host="0.0.0.0", port=8000, reload=False)
