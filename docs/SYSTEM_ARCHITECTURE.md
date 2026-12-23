# SmartCampus System Architecture

SmartCampus follows a clean **three-layer architecture**:

1. **Frontend Layer (`frontend/`)**
   - HTML5, CSS3, Vanilla JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js
   - Modular CSS design system (`variables.css`, `reset.css`, `components.css`, `dashboard.css`, `responsive.css`, plus page styles)
   - Reusable JS components (`sidebar.js`, `navbar.js`, `footer.js`, `notification-panel.js`, `modal.js`, `loader.js`)
   - Communicates exclusively via Fetch API with JWT Bearer headers (`js/api.js`)
   - Zero exposed API keys and zero hardcoded campus data

2. **Backend Layer (`backend/`)**
   - FastAPI modular REST API (`routes/` -> `services/` -> `models/`)
   - Security middleware: bcrypt hashing, PyJWT signing & logout revocation, sliding-window login rate limiter, role enforcement dependencies, upload validation
   - Verified AI pipeline (`ai/`): `query_classifier.py` -> `data_retriever.py` -> `prompt_templates.py` -> `groq_client.py` -> `response_validator.py` (with DB-only fallback on error or HTTP 429 rate limit)

3. **Database Layer (`database/`)**
   - SQLAlchemy ORM with foreign keys enabled on SQLite and drop-in PostgreSQL migration support
   - Single source of truth for all campus records and AI assistant responses
