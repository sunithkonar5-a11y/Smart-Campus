# SmartCampus Setup Guide

## Prerequisites
- Python 3.11+ (tested on Python 3.13)
- Modern web browser

## Local Installation

1. Install backend packages:
   ```bash
   pip install -r backend/requirements.txt
   ```

2. Create environment config (optional for local dev):
   ```bash
   copy backend\.env.example backend\.env
   ```
   Edit `backend/.env` to set:
   - `SECRET_KEY`: a strong random secret for JWT signing
   - `GROQ_API_KEY`: your Groq API key (never commit this file!)
   - `GROQ_MODEL`: defaults to `openai/gpt-oss-120b`
   - `DATABASE_URL`: leave empty for local SQLite or set a PostgreSQL connection string for production

3. Start the server from the project root:
   ```bash
   python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```

4. Visit `http://127.0.0.1:8000/` (database tables and initial demo accounts are created automatically on first launch).

5. Run automated tests:
   ```bash
   pytest -v
   ```
