# Application Settings
APP_NAME=DPDP Compliance Demo
APP_ENV=production
DEBUG=False
SECRET_KEY=your-super-secret-key-min-32-characters-long-change-this

# Server Configuration
HOST=0.0.0.0
PORT=8080
RELOAD=False

# Database Configuration (PostgreSQL)
DATABASE_URL=postgresql://username:password@hostname:5432/database_name

# JWT Configuration
JWT_SECRET_KEY=your-jwt-secret-key-change-this-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=168

# Email Configuration (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
FROM_EMAIL=dpo@dpdpdemo.com

# DPDP Configuration
DPO_EMAIL=dpo@dpdpdemo.com
DPO_NAME=Data Protection Officer
ORGANIZATION_NAME=DPDP Demo Organization

# SIEM Integration (optional)
SIEM_WEBHOOK_URL=
SIEM_API_KEY=

# Data Retention (in days)
RETENTION_ACTIVE_USER=365
RETENTION_CONSENT=1095
RETENTION_GRIEVANCE=1825

# Security
BCRYPT_ROUNDS=12
SESSION_LIFETIME_HOURS=24

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log