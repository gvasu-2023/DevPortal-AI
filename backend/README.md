# DevPortal AI Backend

FastAPI backend for the DevPortal AI research project.

## Requirements

- Python 3.12
- pip

## 1. Create the virtual environment

Run from the `backend` directory:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv
```

## 2. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

## 4. Start the development server

```powershell
python -m uvicorn app.main:app --reload
```

The API will be available at:

- API base URL: http://127.0.0.1:8000
- Health endpoint: http://127.0.0.1:8000/health
- Interactive API documentation: http://127.0.0.1:8000/docs

## 5. Run automated tests

Open a separate terminal, navigate to the `backend` directory, activate the virtual environment, and run:

```powershell
python -m pytest -v
```

## Current API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Returns API health status |

## Current implementation status

The initial FastAPI foundation and health endpoint are implemented. Additional platform modules will be developed in subsequent project tasks.