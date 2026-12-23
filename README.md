# SmartCampus — AI-Powered Campus Assistance System

**One Campus. One Platform. Smarter Experiences.**

SmartCampus is a centralized, role-based campus management and AI assistance web application built for **JIS College of Engineering (Department of Information Technology)**.

**Team Members:** Suman Jana, Sunith Konar, Supratik Sinha, Surya Shekhar Bose

---

## Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js
- **Backend:** Python 3.13, FastAPI, SQLAlchemy, Pydantic, PyJWT, bcrypt, httpx
- **Database:** SQLite (`database/smartcampus.db`, PostgreSQL-ready via `DATABASE_URL`)
- **AI Integration:** Groq API (`openai/gpt-oss-120b`, server-side only, grounded strictly on structured database records — no RAG, no vector DB, no embeddings)
- **Testing:** Pytest

## Quick Start

```bash
# 1. Install dependencies
pip install -r backend/requirements.txt

# 2. (Optional) Configure environment variables
cp backend/.env.example backend/.env
# Add GROQ_API_KEY in backend/.env to enable live Groq phrasing

# 3. Run the application (serves both API and frontend)
uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/` in your browser. Interactive Swagger API docs are available at `http://127.0.0.1:8000/docs`.

## Demo Accounts (Seeded Automatically)

| Role | Email | Password |
|---|---|---|
| Student | `student@jiscollege.ac.in` | `Student@123` |
| Faculty | `faculty@jiscollege.ac.in` | `Faculty@123` |
| Admin | `admin@jiscollege.ac.in` | `Admin@123` |

## Run Automated Tests

```bash
pytest -v
```

## Documentation

- [PRD](docs/PRD.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Setup Guide](docs/SETUP_GUIDE.md)
