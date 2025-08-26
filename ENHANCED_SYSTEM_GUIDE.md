# Enhanced Financial Document Analyzer - Architecture & Usage Guide

## 🚀 System Architecture Overview

The Financial Document Analyzer has been upgraded to a professional-grade system with:

### **Core Enhancements**

1. **Concurrent Processing**: Redis Queue for handling multiple requests
2. **Database Integration**: SQLAlchemy with SQLite/PostgreSQL support
3. **Job Management**: Track analysis progress and results
4. **User Management**: Multi-user support with job history
5. **Scalable Workers**: Background processing with multiple workers

### **System Components**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │───▶│  Redis Queue    │───▶│   Worker Pool   │
│  (main_enhanced)│    │ (queue_manager) │    │   (worker.py)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       │                       ▼
┌─────────────────┐              │              ┌─────────────────┐
│   Database      │              │              │   AI Agents     │
│  (SQLAlchemy)   │              │              │ (CrewAI Tasks)  │
└─────────────────┘              │              └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Analysis Results│    │  Job Status     │    │  PDF Processing │
│   & Metadata    │    │   Tracking      │    │ & AI Analysis   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📋 Quick Start Guide

### **1. Installation**

```bash
# Run the automated setup
python setup.py

# Or manual installation:
pip install -r requirements.txt
```

### **2. Start Redis Server**

```bash
# macOS (with Homebrew)
brew install redis
brew services start redis

# Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis

# Check if Redis is running
redis-cli ping  # Should return "PONG"
```

### **3. Initialize Database**

```bash
python -c "from database import create_tables; create_tables()"
```

### **4. Start the Enhanced API Server**

```bash
python main_enhanced.py
```

### **5. Start Background Workers**

```bash
# Start worker for all queues
python worker.py

# Start worker for specific queue
python worker.py --queues financial_analysis

# Process existing jobs and exit
python worker.py --burst
```

## 🔌 API Endpoints

### **Health & Status**

- `GET /` - API health check and feature overview
- `GET /queue/status` - Queue statistics and failed jobs

### **Asynchronous Analysis**

- `POST /analyze` - Submit document for async analysis (recommended)
- `GET /jobs/{job_id}` - Check job status and progress
- `GET /jobs/{job_id}/results` - Get detailed analysis results
- `DELETE /jobs/{job_id}` - Cancel pending job

### **User Management**

- `GET /users/{user_id}/jobs` - Get user's job history
- `POST /queue/retry/{job_id}` - Retry failed job

### **Legacy Support**

- `POST /analyze_document` - Synchronous analysis (backward compatibility)

## 💡 Usage Examples

### **Async Analysis (Recommended)**

```bash
# Submit document for analysis
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@financial_report.pdf" \
  -F "query=Analyze revenue growth and profitability" \
  -F "priority=false" \
  -F "user_id=123"

# Response:
{
  "status": "accepted",
  "job_id": "abc-123-def",
  "message": "Analysis job queued successfully",
  "estimated_completion": "5-15 minutes"
}

# Check job status
curl "http://localhost:8000/jobs/abc-123-def"

# Get results when completed
curl "http://localhost:8000/jobs/abc-123-def/results"
```

### **Python Client Example**

```python
import requests
import time

# Submit analysis job
with open('financial_report.pdf', 'rb') as f:
    response = requests.post('http://localhost:8000/analyze',
        files={'file': f},
        data={
            'query': 'What are the key investment risks?',
            'user_id': 123,
            'priority': False
        }
    )

job_data = response.json()
job_id = job_data['job_id']

# Poll for completion
while True:
    status_response = requests.get(f'http://localhost:8000/jobs/{job_id}')
    status = status_response.json()

    if status['status'] == 'completed':
        # Get detailed results
        results = requests.get(f'http://localhost:8000/jobs/{job_id}/results')
        print(results.json())
        break
    elif status['status'] == 'failed':
        print(f"Analysis failed: {status['error_message']}")
        break

    time.sleep(30)  # Check every 30 seconds
```

## 🗄️ Database Schema

### **Tables**

1. **users** - User account information
2. **analysis_jobs** - Job tracking and metadata
3. **analysis_results** - Detailed analysis outputs
4. **document_metadata** - PDF file information

### **Job Statuses**

- `pending` - Job queued, waiting for worker
- `processing` - Currently being analyzed
- `completed` - Analysis finished successfully
- `failed` - Analysis encountered an error

## ⚙️ Configuration

### **Environment Variables (.env)**

```env
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional
REDIS_URL=redis://localhost:6379/0
DATABASE_URL=sqlite:///./financial_analyzer.db
API_HOST=0.0.0.0
API_PORT=8000
SERPER_API_KEY=your_serper_api_key_here
```

### **Queue Configuration**

- **financial_analysis**: Standard analysis jobs (30min timeout)
- **priority_analysis**: High-priority jobs (60min timeout)
- **document_verification**: Document validation (10min timeout)

## 🔧 Worker Management

### **Starting Workers**

```bash
# Single worker, all queues
python worker.py

# Multiple workers (separate terminals)
python worker.py --queues priority_analysis &
python worker.py --queues financial_analysis &
python worker.py --queues document_verification &

# Burst mode (process existing jobs and exit)
python worker.py --burst
```

### **Monitoring Workers**

```bash
# Check queue status
curl http://localhost:8000/queue/status

# View failed jobs
curl http://localhost:8000/queue/status | jq '.failed_jobs'

# Retry failed job
curl -X POST http://localhost:8000/queue/retry/{job_id}
```

## 📊 Performance & Scaling

### **Capacity Planning**

- **Small Load**: 1 API server + 1 worker
- **Medium Load**: 1 API server + 3-5 workers
- **High Load**: Load-balanced API servers + worker pool

### **Database Scaling**

```env
# PostgreSQL for production
DATABASE_URL=postgresql://user:password@localhost/financial_analyzer

# SQLite for development
DATABASE_URL=sqlite:///./financial_analyzer.db
```

### **Redis Scaling**

```env
# Redis Cluster
REDIS_URL=redis://redis-cluster:6379/0

# Redis Sentinel
REDIS_URL=redis://sentinel:26379/0
```

## 🔍 Monitoring & Debugging

### **Health Checks**

```bash
# API health
curl http://localhost:8000/

# Queue health
curl http://localhost:8000/queue/status

# Redis health
redis-cli ping
```

### **Logs**

- **API logs**: stdout/stderr from main_enhanced.py
- **Worker logs**: stdout/stderr from worker.py
- **Database logs**: SQLAlchemy logging

### **Common Issues**

1. **Redis not running**: Start Redis server
2. **Worker not processing**: Check worker logs
3. **Database errors**: Verify DATABASE_URL
4. **API key errors**: Check OPENAI_API_KEY

## 🚦 Production Deployment

### **Recommended Stack**

- **Web Server**: Nginx + Gunicorn
- **Database**: PostgreSQL
- **Queue**: Redis
- **Monitoring**: Prometheus + Grafana
- **Logging**: ELK Stack

### **Docker Deployment**

```yaml
# docker-compose.yml
version: "3.8"
services:
  redis:
    image: redis:alpine

  postgres:
    image: postgres:13
    environment:
      POSTGRES_DB: financial_analyzer

  api:
    build: .
    command: uvicorn main_enhanced:app --host 0.0.0.0
    ports:
      - "8000:8000"
    depends_on:
      - redis
      - postgres

  worker:
    build: .
    command: python worker.py
    depends_on:
      - redis
      - postgres
```

## 📈 Features & Benefits

### **Concurrent Processing**

- ✅ Handle multiple document uploads simultaneously
- ✅ Priority queue for urgent analysis
- ✅ Scalable worker pool
- ✅ Fault tolerance and retry mechanisms

### **Database Integration**

- ✅ Persistent storage of all analyses
- ✅ User job history and tracking
- ✅ Structured result storage
- ✅ Document metadata and versioning

### **Professional Analysis**

- ✅ Comprehensive financial analysis
- ✅ Investment recommendations
- ✅ Risk assessment
- ✅ Document verification
- ✅ Structured reporting

### **API Improvements**

- ✅ RESTful design
- ✅ Job status tracking
- ✅ Error handling
- ✅ Pagination support
- ✅ Filtering and search

---

**🎉 The Enhanced Financial Document Analyzer is now ready for production use with enterprise-grade features!**
