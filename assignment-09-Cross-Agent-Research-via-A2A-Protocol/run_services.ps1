# Start both agents for local development.
# Run this from the project root after activating the virtual environment.

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

Write-Host "Starting ResearchAgent on http://localhost:8001"
$research = Start-Process -FilePath $python -ArgumentList 'research_agent.py' -NoNewWindow -PassThru
Write-Host "ResearchAgent PID: $($research.Id)"

Write-Host "Starting WriterAgent on http://localhost:8002"
$writer = Start-Process -FilePath $python -ArgumentList 'writer_agent.py' -NoNewWindow -PassThru
Write-Host "WriterAgent PID: $($writer.Id)"

Write-Host "Services are running. Press Enter to stop both services."
Read-Host

Stop-Process -Id $research.Id -ErrorAction SilentlyContinue
Stop-Process -Id $writer.Id -ErrorAction SilentlyContinue
Write-Host "Services stopped."
