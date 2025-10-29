# run_server.ps1
# --------------------------------------------
# Starts the FastAPI server in the background
# and writes logs to server_log.txt

# Path to Python executable
$pythonPath = "C:\Users\icsscommon1.ICONCEPT\llava_env\Scripts\pythonw.exe"

# Path to your FastAPI entry point (no .py extension)
$appModule = "Main_RAGIntentSearch:app"

# Host & Port
$host = "127.0.0.1"
$port = "8000"

# Log file path
$logFile = "server_log.txt"

# Build uvicorn command
$arguments = "-m uvicorn $appModule --host $host --port $port --reload"

# Start the process in background and redirect output to log file
Start-Process -FilePath $pythonPath `
    -ArgumentList $arguments `
    -RedirectStandardOutput $logFile `
    -RedirectStandardError $logFile `
    -NoNewWindow `
    -WindowStyle Hidden
