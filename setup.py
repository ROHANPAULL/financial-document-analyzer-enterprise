# Setup and Installation Script for Enhanced Financial Document Analyzer

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def check_redis():
    """Check if Redis is installed and running"""
    print("🔍 Checking Redis installation...")
    
    # Check if Redis is installed
    try:
        result = subprocess.run("redis-cli --version", shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Redis is installed")
        else:
            print("❌ Redis is not installed")
            return False
    except:
        print("❌ Redis is not installed")
        return False
    
    # Check if Redis server is running
    try:
        result = subprocess.run("redis-cli ping", shell=True, capture_output=True, text=True)
        if "PONG" in result.stdout:
            print("✅ Redis server is running")
            return True
        else:
            print("❌ Redis server is not running")
            return False
    except:
        print("❌ Redis server is not running")
        return False

def setup_database():
    """Initialize the database"""
    print("🔄 Setting up database...")
    try:
        from database import create_tables
        create_tables()
        print("✅ Database tables created successfully")
        return True
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False

def create_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(".env")
    
    if env_file.exists():
        print("✅ .env file already exists")
        return True
    
    print("🔄 Creating .env file...")
    
    env_content = """# OpenAI API Key for LLM
OPENAI_API_KEY=your_openai_api_key_here

# Serper API Key for web search (optional)
SERPER_API_KEY=your_serper_api_key_here

# CrewAI Settings
CREW_TELEMETRY=false

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Database Configuration
DATABASE_URL=sqlite:///./financial_analyzer.db

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=false
"""
    
    try:
        with open(env_file, "w") as f:
            f.write(env_content)
        print("✅ .env file created successfully")
        print("📝 Please update the API keys in .env file")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Setting up Enhanced Financial Document Analyzer")
    print("=" * 60)
    
    success_count = 0
    total_steps = 5
    
    # Step 1: Create .env file
    if create_env_file():
        success_count += 1
    
    # Step 2: Install Python dependencies
    if run_command("pip install -r requirements.txt", "Installing Python dependencies"):
        success_count += 1
    
    # Step 3: Check Redis
    if check_redis():
        success_count += 1
    else:
        print("📋 Redis installation instructions:")
        print("   macOS: brew install redis && brew services start redis")
        print("   Ubuntu: sudo apt-get install redis-server")
        print("   Windows: Download from https://redis.io/download")
    
    # Step 4: Setup database
    if setup_database():
        success_count += 1
    
    # Step 5: Test imports
    if run_command("python -c 'import main_enhanced; print(\"Enhanced app imports successful\")'", "Testing enhanced application imports"):
        success_count += 1
    
    print("\n" + "=" * 60)
    print(f"📊 Setup Results: {success_count}/{total_steps} steps completed successfully")
    
    if success_count == total_steps:
        print("🎉 Setup completed successfully!")
        print("\n📋 Next steps:")
        print("1. Update your OpenAI API key in .env file")
        print("2. Start the application: python main_enhanced.py")
        print("3. Start workers: python worker.py")
        print("4. Access API at: http://localhost:8000")
    else:
        print("⚠️  Setup completed with some issues. Please resolve the failed steps.")
    
    print("\n🔧 Available commands:")
    print("   Start API server: python main_enhanced.py")
    print("   Start worker: python worker.py")
    print("   Start worker (burst mode): python worker.py --burst")
    print("   Start specific queue worker: python worker.py --queues financial_analysis")

if __name__ == "__main__":
    main()
