# SmartCampus — Product Requirements Document (v1.0)

**Product Name:** SmartCampus – AI-Powered Campus Assistance System  
**Tagline:** One Campus. One Platform. Smarter Experiences.  
**Institution:** JIS College of Engineering  
**Department:** Information Technology  
**Team Members:** Suman Jana, Sunith Konar, Supratik Sinha, Surya Shekhar Bose

## Core Features Implemented

- **FR-001 Authentication & Authorization:** bcrypt hashing, JWT tokens, logout revocation, login rate limiting, strict role-based backend authorization, public signup forced to `student`.
- **FR-002 Student Dashboard:** Live stats, latest notices, exam reminders, upcoming events, complaint tracker, notifications, and AI assistant access.
- **FR-003 Faculty Dashboard:** Published notices, assigned complaints, status updates, academic records, and quick announcement publishing.
- **FR-004 Admin Dashboard:** Live database KPIs, Chart.js analytics, recent activity feed, user/notice/event/academic/document/complaint/department/settings management.
- **FR-005 Smart Notice Board:** Reverse chronological order, categories, important flags, search, filters, and validated attachments.
- **FR-006 Events Management:** Upcoming and past events, venue, date/time, category filters, and CRUD controls.
- **FR-007 Academic Information:** Academic calendar, exam schedules, holidays, semester info, and department filtering.
- **FR-008 Complaint Management:** Unique ticket numbers, strict student privacy isolation, admin staff assignment, 6 complaint statuses, and timestamped progress history.
- **FR-009 AI Campus Assistant:** Query classifier -> structured DB retriever (including `college_info` and `sports_results`) -> controlled prompt -> Groq API (`openai/gpt-oss-120b`, low reasoning effort, DB fallback on error/rate limit) -> response validator -> source references.
- **FR-010 Document Management:** Admin-only PDF/DOCX/XLSX uploads stored outside public directories with authorized download routes.
- **FR-011 Notification System:** Role-specific and user-specific notifications with read/unread tracking and timestamps.
