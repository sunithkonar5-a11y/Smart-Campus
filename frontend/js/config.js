/** SmartCampus Runtime Configuration (zero secrets, zero hardcoded campus data). */
window.SC_CONFIG = {
  APP_NAME: 'SmartCampus',
  INSTITUTION: 'JIS College of Engineering',
  API_BASE: `${window.location.origin}/api`,
  CONTACT_EMAIL: 'support@smartcampus-jis.ac.in',
  CONTACT_PHONE_DISPLAY: '+91 33 2582 2865',
  CONTACT_PHONE_TEL: '+913325822865',
  TOKEN_KEY: 'smartcampus_access_token',
  USER_KEY: 'smartcampus_user',
  NOTICE_CATEGORIES: [
    'General', 'Academic', 'Examination', 'Placement',
    'Events', 'Department', 'Scholarship', 'Important Announcements'
  ],
  EVENT_CATEGORIES: [
    'Technical', 'Workshop', 'Seminar', 'Hackathon', 'Cultural', 'Sports', 'General'
  ],
  COMPLAINT_CATEGORIES: [
    'Infrastructure', 'Classroom', 'Laboratory', 'Hostel',
    'Library', 'Internet and Wi-Fi', 'Administrative', 'Other'
  ],
  COMPLAINT_STATUSES: [
    'Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved', 'Rejected'
  ],
  ACADEMIC_CATEGORIES: [
    'Academic Calendar', 'Examination Schedule', 'Semester Info',
    'Important Date', 'Holiday', 'Department Update'
  ]
};
