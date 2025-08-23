@echo off
echo 🎓 Study Buddy - Starting Services...
echo ==================================================

echo 🚀 Starting FastAPI Backend...
cd backend
start "Backend API" python api_chroma.py

echo ⏳ Waiting for backend to initialize...
timeout /t 3 /nobreak >nul

echo 🎨 Starting Streamlit Frontend...
cd ..\app
start "Streamlit Frontend" streamlit run streamlit_app.py

echo.
echo 🎉 Both services started successfully!
echo ==================================================
echo 📱 Open your browser and go to: http://localhost:8501
echo 🔧 Backend API: http://localhost:8000
echo 📚 API Documentation: http://localhost:8000/docs
echo.
echo ⚠️  Close the terminal windows to stop the services
pause
