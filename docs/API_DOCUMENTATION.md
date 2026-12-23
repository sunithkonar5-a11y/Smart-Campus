# SmartCampus API Documentation

Base URL: `/api` (Interactive OpenAPI docs at `/docs`)

## Authentication
- `POST /api/auth/register` — Public student registration (always assigns `student` role)
- `POST /api/auth/login` — Authenticate and receive JWT bearer token (rate limited)
- `GET /api/auth/me` — Get authenticated user
- `POST /api/auth/logout` — Revoke active JWT token
- `POST /api/auth/forgot-password` — Log password reset request

## Users
- `GET /api/users/me`, `PATCH /api/users/me` — View/update own profile (role cannot be changed)
- `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}`, `DELETE /api/users/{id}` — Admin user management
- `GET /api/users/staff` — List assignable faculty/admin users

## Departments, Settings & Dashboard
- `GET /api/departments` (public for registration/filters), `POST/PATCH/DELETE /api/departments` (admin)
- `GET /api/settings`, `PUT /api/settings` (admin)
- `GET /api/public/overview` — Aggregate public landing page counters
- `GET /api/dashboard/stats` — Role-aware live dashboard stats
- `GET /api/activity/recent` — Admin recent activity feed

## Notices
- `GET /api/notices`, `GET /api/notices/{id}`, `GET /api/notices/{id}/attachment`
- `POST /api/notices`, `PATCH /api/notices/{id}`, `DELETE /api/notices/{id}` (faculty/admin; faculty can only edit/delete own)

## Events
- `GET /api/events`, `GET /api/events/{id}`
- `POST /api/events`, `PATCH /api/events/{id}`, `DELETE /api/events/{id}` (faculty/admin)

## Complaints
- `GET /api/complaints` — Scoped strictly by role (student: own, faculty: assigned, admin: all)
- `POST /api/complaints` — Submit complaint with optional attachment (student)
- `GET /api/complaints/{id}`, `GET /api/complaints/{id}/attachment`
- `PATCH /api/complaints/{id}/status` (assigned faculty/admin)
- `POST /api/complaints/{id}/updates` (owner/assigned faculty/admin)
- `POST /api/complaints/{id}/assign` (admin)

## Academics
- `GET /api/academics` — Filter by category, department, semester, search
- `POST /api/academics`, `PATCH /api/academics/{id}`, `DELETE /api/academics/{id}` (faculty/admin)

## Documents
- `GET /api/documents`, `GET /api/documents/{id}`, `GET /api/documents/{id}/download`
- `POST /api/documents`, `DELETE /api/documents/{id}` (admin; PDF/DOCX/XLSX only)

## Notifications
- `GET /api/notifications`, `PATCH /api/notifications/{id}/read`, `PATCH /api/notifications/read-all`

## College Info & Sports Results (Admin Only)
- `GET /api/college-info`, `POST /api/college-info`, `PATCH /api/college-info/{id}`, `DELETE /api/college-info/{id}`
- `GET /api/sports-results`, `POST /api/sports-results`, `PATCH /api/sports-results/{id}`, `DELETE /api/sports-results/{id}`

## AI Assistant
- `POST /api/assistant/ask` — Query verified campus database records via Groq pipeline (with DB fallback)
- `GET /api/assistant/history`, `DELETE /api/assistant/history`
