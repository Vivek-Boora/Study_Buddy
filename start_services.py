#!/usr/bin/env python3
"""
Startup script for Study Buddy - launches both backend API and Streamlit frontend
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def start_backend():
    """Start the FastAPI backend server."""
    print("🚀 Starting FastAPI Backend...")
    backend_dir = Path("backend")
    
    if not backend_dir.exists():
        print("❌ Backend directory not found!")
        return None
    
    try:
        # Start backend server
        backend_process = subprocess.Popen(
            [sys.executable, "api_chroma.py"],
            cwd=backend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        print("✅ Backend started successfully!")
        print("🌐 Backend API running on: http://localhost:8000")
        print("📚 API Documentation: http://localhost:8000/docs")
        
        return backend_process
        
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return None

def start_frontend():
    """Start the Streamlit frontend."""
    print("🎨 Starting Streamlit Frontend...")
    app_dir = Path("app")
    
    if not app_dir.exists():
        print("❌ App directory not found!")
        return None
    
    try:
        # Start Streamlit
        frontend_process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "streamlit_app.py"],
            cwd=app_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        print("✅ Frontend started successfully!")
        print("🌐 Streamlit app running on: http://localhost:8501")
        
        return frontend_process
        
    except Exception as e:
        print(f"❌ Failed to start frontend: {e}")
        return None

def main():
    """Main startup function."""
    print("🎓 Study Buddy - Starting Services...")
    print("=" * 50)
    
    # Start backend first
    backend_process = start_backend()
    if not backend_process:
        print("❌ Cannot start frontend without backend!")
        return
    
    # Wait a moment for backend to initialize
    print("⏳ Waiting for backend to initialize...")
    time.sleep(3)
    
    # Start frontend
    frontend_process = start_frontend()
    if not frontend_process:
        print("❌ Failed to start frontend!")
        backend_process.terminate()
        return
    
    print("\n🎉 Both services started successfully!")
    print("=" * 50)
    print("📱 Open your browser and go to: http://localhost:8501")
    print("🔧 Backend API: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("\n⏹️  Press Ctrl+C to stop both services...")
    
    try:
        # Keep both processes running
        while True:
            time.sleep(1)
            
            # Check if processes are still running
            if backend_process.poll() is not None:
                print("❌ Backend process stopped unexpectedly!")
                break
                
            if frontend_process.poll() is not None:
                print("❌ Frontend process stopped unexpectedly!")
                break
                
    except KeyboardInterrupt:
        print("\n🛑 Shutting down services...")
        
        # Terminate both processes
        if backend_process:
            backend_process.terminate()
            print("✅ Backend stopped")
            
        if frontend_process:
            frontend_process.terminate()
            print("✅ Frontend stopped")
            
        print("👋 Goodbye!")

if __name__ == "__main__":
    main()
