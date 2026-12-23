# SmartCampus Database Schema

Database Engine: SQLite (`database/smartcampus.db`) using SQLAlchemy 2.x ORM (PostgreSQL compatible via `DATABASE_URL`).

| Table | Purpose | Key Relationships |
|---|---|---|
| `departments` | Academic departments and HOD metadata | One-to-many with `users`, `notices`, `academic_records` |
| `users` | Accounts with roles (`student`, `faculty`, `admin`), bcrypt hashes | FK -> `departments.id` |
| `notices` | Official announcements with category, importance, attachment metadata | FK -> `users.id`, `departments.id` |
| `events` | Upcoming and past campus events | FK -> `users.id` |
| `academic_records` | Academic calendar, exam schedules, holidays, updates | FK -> `departments.id`, `users.id` |
| `complaints` | Student grievance tickets and assignment status | FK -> `users.id` (`student_id`, `assigned_to_id`) |
| `complaint_updates` | Timestamped complaint status/comment history | FK -> `complaints.id`, `users.id` |
| `documents` | Uploaded PDF/DOCX/XLSX metadata (files stored safely outside static mount) | FK -> `users.id`, `departments.id` |
| `notifications` | Per-user notification inbox and read state | FK -> `users.id` |
| `assistant_chats` | User AI assistant conversation history with JSON sources | FK -> `users.id` |
| `system_settings` | Admin-configurable campus metadata | Unique `key` |
| `college_info` | Verified college facts (`topic`, `details`, `updated_at`) used by the AI assistant | Unique `topic` |
| `sports_results` | Campus sports match outcomes (`game`, `result`, `match_date`) used by the AI assistant | Indexed `match_date` |
