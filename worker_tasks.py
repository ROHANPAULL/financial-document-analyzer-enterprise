# Worker Tasks for Background Processing

import os
import tempfile
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from crewai import Crew, Process
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from task import analyze_financial_document_task, investment_analysis_task, risk_assessment_task, verification_task
from database import SessionLocal, AnalysisJob, AnalysisResult, DocumentMetadata, AnalysisStatus
from tools import read_financial_document
import json
import traceback

def get_db_session() -> Session:
    """Get database session"""
    return SessionLocal()

def update_job_status(job_id: str, status: AnalysisStatus, error_message: Optional[str] = None):
    """Update job status in database"""
    db = get_db_session()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
        if job:
            job.status = status
            if status == AnalysisStatus.PROCESSING:
                job.started_at = datetime.utcnow()
            elif status in [AnalysisStatus.COMPLETED, AnalysisStatus.FAILED]:
                job.completed_at = datetime.utcnow()
            if error_message:
                job.error_message = error_message
            db.commit()
    except Exception as e:
        print(f"Error updating job status: {e}")
    finally:
        db.close()

def save_analysis_result(job_id: str, analysis_type: str, result_data: Dict[str, Any]):
    """Save analysis result to database"""
    db = get_db_session()
    try:
        # Extract key components from result
        executive_summary = result_data.get('executive_summary', '')
        key_metrics = result_data.get('key_metrics', {})
        recommendations = result_data.get('recommendations', '')
        risk_factors = result_data.get('risk_factors', {})
        
        analysis_result = AnalysisResult(
            job_id=job_id,
            analysis_type=analysis_type,
            result_data=result_data,
            executive_summary=executive_summary,
            key_metrics=key_metrics,
            recommendations=recommendations,
            risk_factors=risk_factors
        )
        
        db.add(analysis_result)
        db.commit()
        return analysis_result.id
    except Exception as e:
        print(f"Error saving analysis result: {e}")
        return None
    finally:
        db.close()

def save_document_metadata(job_id: str, filename: str, file_size: int, file_hash: str, extracted_info: Dict[str, Any]):
    """Save document metadata to database"""
    db = get_db_session()
    try:
        metadata = DocumentMetadata(
            job_id=job_id,
            original_filename=filename,
            file_size=file_size,
            file_hash=file_hash,
            document_type=extracted_info.get('document_type'),
            company_name=extracted_info.get('company_name'),
            reporting_period=extracted_info.get('reporting_period'),
            extracted_text_length=extracted_info.get('text_length')
        )
        
        db.add(metadata)
        db.commit()
        return metadata.id
    except Exception as e:
        print(f"Error saving document metadata: {e}")
        return None
    finally:
        db.close()

def process_financial_analysis(job_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main worker function for processing financial document analysis
    This function runs in the background via Redis Queue
    """
    job_id = job_data['job_id']
    
    try:
        # Update job status to processing
        update_job_status(job_id, AnalysisStatus.PROCESSING)
        
        # Extract file content from hex string
        file_content = bytes.fromhex(job_data['file_content'])
        
        # Create temporary file for processing
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name
        
        try:
            # Save document metadata
            extracted_info = {
                'text_length': len(file_content),
                'document_type': 'financial_report',  # This could be enhanced with actual detection
                'company_name': 'Unknown',  # This could be extracted from the document
                'reporting_period': 'Unknown'  # This could be extracted from the document
            }
            
            save_document_metadata(
                job_id=job_id,
                filename=job_data['filename'],
                file_size=job_data['file_size'],
                file_hash=job_data['file_hash'],
                extracted_info=extracted_info
            )
            
            # Run comprehensive financial analysis
            results = {}
            
            # 1. Document Verification
            verification_crew = Crew(
                agents=[verifier],
                tasks=[verification_task],
                process=Process.sequential,
            )
            verification_result = verification_crew.kickoff({
                'query': f"Verify this financial document: {job_data['filename']}",
                'file_path': temp_file_path
            })
            
            results['verification'] = {
                'status': 'completed',
                'result': str(verification_result),
                'analysis_type': 'verification'
            }
            
            # Save verification result
            save_analysis_result(job_id, 'verification', results['verification'])
            
            # 2. Financial Analysis
            financial_crew = Crew(
                agents=[financial_analyst],
                tasks=[analyze_financial_document_task],
                process=Process.sequential,
            )
            financial_result = financial_crew.kickoff({
                'query': job_data['query'],
                'file_path': temp_file_path
            })
            
            results['financial_analysis'] = {
                'status': 'completed',
                'result': str(financial_result),
                'analysis_type': 'financial_analysis',
                'executive_summary': f"Financial analysis of {job_data['filename']}",
                'key_metrics': {'analysis_completed': True},
                'recommendations': str(financial_result)[:500] + "..."
            }
            
            # Save financial analysis result
            save_analysis_result(job_id, 'financial_analysis', results['financial_analysis'])
            
            # 3. Investment Analysis
            investment_crew = Crew(
                agents=[investment_advisor],
                tasks=[investment_analysis_task],
                process=Process.sequential,
            )
            investment_result = investment_crew.kickoff({
                'query': f"Provide investment recommendations based on: {job_data['query']}",
                'file_path': temp_file_path
            })
            
            results['investment_analysis'] = {
                'status': 'completed',
                'result': str(investment_result),
                'analysis_type': 'investment_analysis',
                'recommendations': str(investment_result)[:500] + "..."
            }
            
            # Save investment analysis result
            save_analysis_result(job_id, 'investment_analysis', results['investment_analysis'])
            
            # 4. Risk Assessment
            risk_crew = Crew(
                agents=[risk_assessor],
                tasks=[risk_assessment_task],
                process=Process.sequential,
            )
            risk_result = risk_crew.kickoff({
                'query': f"Assess financial risks for: {job_data['query']}",
                'file_path': temp_file_path
            })
            
            results['risk_assessment'] = {
                'status': 'completed',
                'result': str(risk_result),
                'analysis_type': 'risk_assessment',
                'risk_factors': {'comprehensive_risk_analysis': True}
            }
            
            # Save risk assessment result
            save_analysis_result(job_id, 'risk_assessment', results['risk_assessment'])
            
            # Compile final comprehensive report
            comprehensive_report = {
                'job_id': job_id,
                'filename': job_data['filename'],
                'query': job_data['query'],
                'analysis_completed_at': datetime.utcnow().isoformat(),
                'verification': results['verification'],
                'financial_analysis': results['financial_analysis'],
                'investment_analysis': results['investment_analysis'],
                'risk_assessment': results['risk_assessment'],
                'executive_summary': f"Comprehensive analysis of {job_data['filename']} completed successfully with verification, financial analysis, investment recommendations, and risk assessment.",
                'status': 'completed'
            }
            
            # Update job status to completed
            update_job_status(job_id, AnalysisStatus.COMPLETED)
            
            return comprehensive_report
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        error_message = f"Error processing financial analysis: {str(e)}\n{traceback.format_exc()}"
        print(error_message)
        
        # Update job status to failed
        update_job_status(job_id, AnalysisStatus.FAILED, error_message)
        
        return {
            'job_id': job_id,
            'status': 'failed',
            'error': error_message,
            'failed_at': datetime.utcnow().isoformat()
        }

def verify_document(job_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worker function for document verification only
    """
    job_id = job_data['job_id']
    
    try:
        # Extract file content from hex string
        file_content = bytes.fromhex(job_data['file_content'])
        
        # Create temporary file for processing
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name
        
        try:
            # Run document verification
            verification_crew = Crew(
                agents=[verifier],
                tasks=[verification_task],
                process=Process.sequential,
            )
            verification_result = verification_crew.kickoff({
                'query': f"Verify this financial document: {job_data['filename']}",
                'file_path': temp_file_path
            })
            
            result = {
                'job_id': job_id,
                'filename': job_data['filename'],
                'verification_result': str(verification_result),
                'status': 'completed',
                'verified_at': datetime.utcnow().isoformat()
            }
            
            return result
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        error_message = f"Error verifying document: {str(e)}"
        print(error_message)
        
        return {
            'job_id': job_id,
            'status': 'failed',
            'error': error_message,
            'failed_at': datetime.utcnow().isoformat()
        }

if __name__ == "__main__":
    print("Worker tasks module loaded successfully!")
    print("Available functions:")
    print("- process_financial_analysis(job_data)")
    print("- verify_document(job_data)")
