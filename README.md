# 🌱 GreenCampus Cloud
### Smart Campus Energy Monitoring and Optimization System

![CI](https://github.com/Ppalak03/greencampus-cloud/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![PostgreSQL](https://img.shields.io/badge/Database-Neon%20PostgreSQL-green)
![Docker](https://img.shields.io/badge/Container-Docker-blue)
![License](https://img.shields.io/badge/Project-Academic%20Prototype-purple)

**GreenCampus Cloud** is a cloud-based web application that helps educational institutions record, monitor, compare and analyse electricity consumption across campus buildings.

The application calculates estimated electricity costs, displays daily, monthly and building-wise consumption trends through interactive charts, identifies unusually high electricity usage using transparent rules, and allows users to export reports in CSV format.

🔗 **Live Demo:** https://greencampus-cloud.onrender.com

💻 **Source Code:** https://github.com/Ppalak03/greencampus-cloud

> **Note:** This is an academic prototype. Electricity readings are entered manually, and the bundled sample data is generated for demonstration purposes. The system does not measure real-time electricity consumption. All costs and recommendations are estimates and do not represent verified energy wastage or proven savings.

---

## 📑 Table of Contents

1. [Sustainable Development Goal](#-sustainable-development-goal)
2. [Features](#-features)
3. [Screenshots](#-screenshots)
4. [Cloud Architecture](#-cloud-architecture)
5. [Technology Stack](#-technology-stack)
6. [Project Structure](#-project-structure)
7. [Database Design](#-database-design)
8. [Business Rules](#-business-rules)
9. [Recommendation Rules](#-recommendation-rules)
10. [Security](#-security)
11. [Getting Started](#-getting-started-local-setup)
12. [Environment Variables](#-environment-variables)
13. [Running Tests](#-running-tests)
14. [Docker](#-docker)
15. [Deployment on Render](#-deployment-on-render)
16. [CI/CD Pipeline](#-cicd-pipeline)
17. [Limitations](#-limitations)
18. [Future Enhancements](#-future-enhancements)

---

## 🎯 Sustainable Development Goal

**Selected SDG: SDG 9 – Industry, Innovation and Infrastructure**

GreenCampus Cloud contributes to SDG 9 by applying digital technology to improve campus infrastructure monitoring and resource management.

| SDG Target | Meaning | Project Contribution |
|---|---|---|
| 9.1 | Quality, reliable, sustainable and resilient infrastructure | Provides administrators with a centralized view of electricity consumption across campus buildings. |
| 9.4 | Upgrade infrastructure to make it more sustainable and resource-efficient | Identifies unusually high consumption and highlights areas that may require energy-efficiency improvements. |
| 9.5 | Enhance technological capabilities and encourage innovation | Demonstrates cloud computing, containerization and automated testing through a practical application. |

**Secondary SDG Connections:**
- SDG 7 – Affordable and Clean Energy.
- SDG 13 – Climate Action.

---

## ✨ Features

### 1. User Authentication
- User registration and login.
- Secure password hashing.
- Session-based authentication.
- Protected application routes.
- Secure logout functionality.

### 2. Role-Based Access Control
- Administrator: Manages campus buildings and electricity consumption records.
- Campus User: Views buildings, consumption records, analytics and recommendations.

### 3. Interactive Dashboard
- Six statistical cards.
- Daily electricity consumption charts.
- Monthly electricity consumption charts.
- Building-wise consumption comparison.
- Recent energy records.
- Top energy-saving recommendations.

### 4. Building Management
- Add new campus buildings.
- View building details.
- Edit building information.
- Delete buildings when no consumption records exist.
- Manage active and inactive building status.

### 5. Energy Consumption Management
- Add, edit and delete electricity readings.
- Live estimated cost preview.
- Filter records by building and date.
- Search and pagination functionality.
- Maintain centralized consumption history.

### 6. Analytics and Reports
- Daily and monthly consumption analysis.
- Building-wise energy comparison.
- Interactive line, bar and doughnut charts.
- Summary statistics.
- CSV report downloading.

### 7. Energy-Saving Recommendations
- Rule-based consumption analysis.
- Identification of unusually high electricity usage.
- Comparison of recent and previous consumption.
- Priority-based recommendations.
- Explanation of each recommendation with suggested actions.

### 8. Responsive Design
- Responsive dashboard layout.
- Desktop sidebar navigation.
- Slide-in navigation menu for tablets and mobile devices.

### 9. Cloud and DevOps Integration
- Docker containerization.
- Cloud deployment using Render.
- Managed PostgreSQL database using Neon.
- GitHub version control.
- GitHub Actions CI/CD pipeline.
- Automated application testing.

---

## 📸 Screenshots

The following screenshots demonstrate the major features and interfaces of GreenCampus Cloud.

> Add the corresponding screenshot files inside the `docs/screenshots/` directory.

### Dashboard and Analytics

| Dashboard | Analytics |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Analytics](docs/screenshots/analytics.png) |

### Energy Records and Recommendations

| Energy Records | Recommendations |
|---|---|
| ![Energy Records](docs/screenshots/history.png) | ![Recommendations](docs/screenshots/recommendations.png) |

### Building Management and Energy Entry

| Buildings | Add Energy Record |
|---|---|
| ![Buildings](docs/screenshots/buildings.png) | ![Add Record](docs/screenshots/add-record.png) |

---

## ☁️ Cloud Architecture

GreenCampus Cloud follows a **three-tier cloud architecture** consisting of:

1. Presentation Layer
2. Application Layer
3. Database Layer

The supporting infrastructure includes source control, continuous integration, containerization and cloud hosting.

### Architecture Diagram

```mermaid
flowchart TD
    U["Users (Browser)"]
    P["Presentation Layer<br/>HTML, CSS, JavaScript, Bootstrap, Chart.js"]
    A["Application Layer<br/>Python Flask and Gunicorn"]
    D[("Database Layer<br/>Neon PostgreSQL")]
    G["GitHub Repository"]
    C["GitHub Actions<br/>Testing and Docker Build"]
    R["Render<br/>Cloud Deployment"]

    U -->|HTTPS| P
    P --> A
    A -->|SQL over SSL| D

    G --> C
    C --> R
    R --> A
```

### Architecture Components

| Layer | Responsibility | Technology |
|---|---|---|
| Presentation Layer | Pages, forms, responsive layout and charts | HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js |
| Application Layer | Authentication, validation, calculations, analytics and recommendations | Python, Flask, Flask-SQLAlchemy, Flask-Login |
| Database Layer | Stores users, buildings and electricity consumption records | PostgreSQL on Neon |
| Cloud Hosting | Hosts the application | Render |
| Containerization | Packages the application and dependencies | Docker |
| CI/CD | Version control, automated testing and deployment workflow | Git, GitHub, GitHub Actions |

### Application Request Flow

1. Users access the application through a web browser using HTTPS.
2. Render forwards requests to the Gunicorn application server.
3. Flask handles authentication, sessions and access permissions.
4. Application services communicate with PostgreSQL through SQLAlchemy.
5. The application processes the requested information and returns the response.
6. Chart.js displays analytical information through interactive visualizations.

---

## 🛠️ Technology Stack

The project uses free and open-source technologies wherever possible.

| Category | Technology | Purpose |
|---|---|---|
| Frontend | HTML5 | Web page structure |
| Frontend | CSS3 | Styling and layout |
| Frontend | JavaScript | Interactive functionality |
| Frontend | Bootstrap 5.3 | Responsive interface |
| Frontend | Bootstrap Icons | Interface icons |
| Frontend | Chart.js 4.4 | Interactive charts |
| Backend | Python 3.13 | Backend programming |
| Backend | Flask 3.0 | Web application framework |
| Backend | Flask-SQLAlchemy | Database ORM |
| Backend | Flask-Migrate | Database migrations |
| Backend | Flask-Login | User authentication |
| Backend | Flask-WTF | Forms and CSRF protection |
| Backend | Werkzeug | Password hashing and security |
| Database | PostgreSQL | Relational database |
| Database | Neon | Managed cloud database |
| Server | Gunicorn | Production WSGI server |
| Cloud | Render | Application hosting |
| Containerization | Docker | Application packaging |
| Version Control | Git and GitHub | Source code management |
| CI/CD | GitHub Actions | Automated testing and Docker builds |
| Testing | pytest | Automated testing |
| Development Tools | Visual Studio Code | Application development |
| Development Tools | Python Virtual Environment | Dependency management |

### Why These Technologies?

- **Flask:** Lightweight Python web framework suitable for developing modular web applications.
- **PostgreSQL:** Reliable relational database with support for data integrity and constraints.
- **Neon:** Provides managed PostgreSQL database hosting.
- **Docker:** Packages the application and its dependencies into a portable container.
- **Render:** Provides cloud hosting for deploying the application.
- **GitHub Actions:** Automates testing and Docker image builds.

---

## 📂 Project Structure

```text
greencampus-cloud/
│
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── forms.py
│   ├── energy_forms.py
│   ├── utils.py
│   │
│   ├── routes/
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   ├── buildings.py
│   │   ├── energy.py
│   │   ├── analytics.py
│   │   └── recommendations.py
│   │
│   ├── services/
│   │   ├── calculations.py
│   │   ├── stats.py
│   │   ├── analytics.py
│   │   ├── recommendations.py
│   │   └── login_guard.py
│   │
│   ├── templates/
│   └── static/
│       ├── css/
│       └── js/
│
├── tests/
│
├── migrations/
│
├── docs/
│   └── screenshots/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── config.py
├── run.py
├── seed.py
├── Dockerfile
├── .dockerignore
├── render.yaml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🗄️ Database Design

GreenCampus Cloud uses PostgreSQL hosted on Neon.

The application contains three main database tables.

### 1. Users Table

Stores user account information.

| Field | Description |
|---|---|
| id | Primary key |
| name | User's full name |
| email | Unique email address |
| password_hash | Hashed password |
| role | Administrator or Campus User |
| created_at | Account creation timestamp |

### 2. Buildings Table

Stores campus building information.

| Field | Description |
|---|---|
| id | Primary key |
| name | Unique building name |
| building_type | Type of building |
| description | Building description |
| location | Building location |
| status | Active or inactive |
| monthly_threshold_kwh | Monthly electricity consumption threshold |
| created_at | Record creation timestamp |

### 3. Energy Records Table

Stores electricity consumption information.

| Field | Description |
|---|---|
| id | Primary key |
| building_id | Foreign key referencing buildings |
| consumption_kwh | Electricity consumption in kWh |
| reading_date | Date of electricity reading |
| electricity_rate | Electricity rate per kWh |
| estimated_cost | Calculated electricity cost |
| remarks | Optional remarks |
| created_at | Record creation timestamp |

**Database Relationship:**

One building can have multiple electricity consumption records.

A unique constraint on building ID and reading date prevents duplicate daily readings for the same building.

The foreign key uses `ON DELETE RESTRICT` to prevent deleting buildings that have existing consumption records.

Database tables are managed through Flask-Migrate migrations.

---

## 📊 Business Rules

The application follows predefined business rules to maintain accurate and consistent data.

1. Estimated electricity cost is calculated using:

   **Estimated Cost = Consumption (kWh) × Electricity Rate (₹ per kWh)**

   Example:

   250 kWh × ₹8 = ₹2,000.00

2. Values are rounded to two decimal places before calculating the estimated cost.

3. The server always recalculates the estimated cost to prevent incorrect values submitted by users.

4. One energy record represents one building's total electricity consumption for one day.

5. A building can have only one consumption record per date.

6. Electricity consumption must be between 0 and 100,000 kWh.

7. Electricity rates must be between ₹0.01 and ₹100 per kWh.

8. Reading dates cannot be earlier than the year 2000 or more than one day ahead.

9. Inactive buildings cannot receive new electricity readings.

---

## 💡 Recommendation Rules

GreenCampus Cloud uses a transparent, rule-based recommendation system to identify unusual electricity consumption patterns.

The system compares each active building's latest 30 days of readings with the previous 30 days.

A building requires at least 10 readings in the latest 30-day period. Otherwise, the system displays a data note instead of generating a recommendation.

### Recommendation Logic

| Rule | Trigger Condition | Priority |
|---|---|---|
| Above Threshold | Estimated monthly consumption exceeds the building's monthly threshold | High if 20% or more above the threshold; otherwise Medium |
| Increased Consumption | Average daily consumption increases by 15% or more compared with the previous 30 days | High at 30% or more; otherwise Medium |
| Consistently High | 70% or more of reading days exceed the daily consumption allowance | Medium |
| Efficient Usage | Estimated 30-day consumption is 80% or less of the monthly threshold | Low |

**Important:**

- Recommendations are generated using predefined rules.
- Every recommendation includes a reason, suggested action and priority.
- Recommendations are labelled as estimated observations, not verified findings.
- The application does not use machine learning or paid AI services.

These recommendations help administrators identify areas that may require further investigation.

---

## 🔐 Security

Security is an important part of GreenCampus Cloud.

The application implements the following security measures:

- Password hashing using Werkzeug.
- Session-based authentication.
- HttpOnly and SameSite cookie settings.
- Secure cookies in production.
- Role-based access control.
- Login protection for private routes.
- CSRF protection on application forms.
- Server-side input validation.
- SQL injection protection through ORM queries.
- Content Security Policy.
- X-Frame-Options and other security headers.
- HSTS in production.
- Login lockout after five failed attempts within ten minutes.
- CSV export protection against spreadsheet formula injection.
- Friendly error pages when the database is unavailable.
- Environment variables for storing sensitive configuration.
- `.env` excluded from Git and Docker images.

The application also includes automated security tests to verify important security controls.

---

## 🚀 Getting Started (Local Setup)

Follow these instructions to run GreenCampus Cloud on your local machine.

### Prerequisites

Install the following tools before starting:

- Python 3.13
- Git
- Visual Studio Code (recommended)
- A free Neon account and PostgreSQL project

### Step 1: Clone the Repository

Open PowerShell or the terminal and execute:

```bash
git clone https://github.com/Ppalak03/greencampus-cloud.git
```

Navigate into the project directory:

```bash
cd greencampus-cloud
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 3: Activate the Virtual Environment

For Windows PowerShell:

```powershell
venv\Scripts\activate
```

For macOS/Linux:

```bash
source venv/bin/activate
```

If PowerShell blocks script execution, run the following command once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Then activate the virtual environment again.

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Copy `.env.example` to `.env`.

Add your own configuration values, including:

- SECRET_KEY
- DATABASE_URL
- FLASK_ENV
- ADMIN_EMAIL
- ADMIN_PASSWORD

Generate a secure secret key using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never upload your `.env` file to GitHub.

### Step 6: Create Database Tables

Run the following command:

```bash
flask --app run db upgrade
```

If the migrations directory does not exist, initialize it first:

```bash
flask --app run db init
flask --app run db migrate -m "create users, buildings, energy_records"
flask --app run db upgrade
```

### Step 7: Load Sample Data

Configure `ADMIN_EMAIL` and `ADMIN_PASSWORD` in your `.env` file.

Then execute:

```bash
python seed.py
```

This creates:

- Four sample campus buildings.
- Sixty days of sample electricity readings for each building.
- A total of 240 sample electricity records.
- An administrator account.

The sample readings are generated for demonstration purposes and are not actual campus measurements.

### Step 8: Run the Application

Start the application using:

```bash
python run.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

Log in using the administrator credentials configured during setup.

**Health Check Endpoints:**

- `/health` – Checks application availability.
- `/health/db` – Checks database connectivity.

---

## ⚙️ Environment Variables

The application uses environment variables to manage configuration and sensitive information.

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Secret key used for session signing and CSRF tokens |
| `DATABASE_URL` | Yes | Neon PostgreSQL connection string |
| `FLASK_ENV` | No | Application environment configuration |
| `ADMIN_EMAIL` | Seeding only | Email address for the administrator account |
| `ADMIN_PASSWORD` | Seeding only | Password for the administrator account |
| `PORT` | No | Application port; automatically configured by Render |

Example PostgreSQL connection string:

```text
postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require
```

**Security Reminder:**

Never commit database credentials, secret keys or administrator passwords to your public GitHub repository.

---

## 🧪 Running Tests

GreenCampus Cloud includes **123 automated tests** implemented using pytest.

The tests use an in-memory SQLite database, allowing them to execute without connecting to the production cloud database.

Run the complete test suite using:

```bash
python -m pytest
```

### Test Coverage

| Module | Number of Tests | What Is Tested |
|---|---:|---|
| Authentication | 10 | Registration, login, logout, protected pages and role permissions |
| Buildings | 13 | Building creation, editing, deletion, validation and permissions |
| Energy Records | 29 | Input validation, cost calculation, duplicate records, filtering and pagination |
| Calculations and Models | 5 | Cost formulas, password hashing and database constraints |
| Dashboard | 9 | Statistics, chart data and empty database handling |
| Analytics | 12 | Consumption summaries, monthly totals, filters and CSV exports |
| Recommendations | 18 | Recommendation rules, priority levels and estimated observations |
| Security | 19 | Security headers, cookies, CSRF, login lockout and injection protection |
| Deployment | 7 | Docker configuration, CI workflow and production settings |
| Health | 1 | Application health endpoint |
| **Total** | **123** | **Automated test cases** |

The automated tests also run through GitHub Actions whenever code is pushed or a pull request is created.

---

## 🐳 Docker

GreenCampus Cloud uses Docker to package the application and its dependencies into a container.

### Prerequisites

Install Docker Desktop before executing the following commands.

### Build Docker Image

```bash
docker build -t greencampus-cloud .
```

### Run Docker Container

```bash
docker run --rm -p 8000:10000 --env-file .env greencampus-cloud
```

Open the following address:

```text
http://localhost:8000/health
```

The Docker configuration:

- Uses Gunicorn as the production application server.
- Runs the application as a non-root user.
- Uses the port provided through the `PORT` environment variable.
- Excludes `.env` from the Docker image.
- Packages application dependencies into a container.

Keep `FLASK_ENV=development` in your local `.env` when testing over plain HTTP.

---

## ☁️ Deployment on Render

GreenCampus Cloud is deployed using Render, with Neon PostgreSQL as the managed cloud database.

### Deployment Steps

1. Push the project repository to GitHub.
2. Open Render.
3. Select **New → Web Service**.
4. Connect your GitHub repository.
5. Select Docker as the runtime.
6. Choose the `main` branch.
7. Select the Singapore region.
8. Choose the Free instance type.
9. Configure the required environment variables.

### Required Environment Variables

```text
FLASK_ENV=production
SECRET_KEY=your_secure_secret_key
DATABASE_URL=your_neon_database_connection_string
```

### Health Check Configuration

Under Advanced Settings, configure:

```text
Health Check Path: /health
```

Leave the Docker Command empty because the Dockerfile already starts Gunicorn.

Click **Create Web Service** to deploy the application.

### Deployment Verification

After deployment, verify the following endpoints:

**Application Health:**

```text
/health
```

Expected response:

```json
{
  "app": "GreenCampus Cloud",
  "status": "ok"
}
```

**Database Health:**

```text
/health/db
```

Expected response:

```json
{
  "database": "connected"
}
```

You can also log in using the administrator account and add an electricity consumption record to verify database connectivity.

### Free-Tier Hosting Notes

The project uses free-tier cloud services.

**Render:**
- Free web services can spin down after approximately 15 minutes of inactivity.
- The first request after inactivity can take around a minute to respond.
- Free instance hours are limited.
- Local files are not persistent between restarts.

**Neon:**
- Provides managed PostgreSQL database hosting.
- Free-plan storage and compute usage are limited.
- Database compute can suspend after inactivity.

Cloud service limits and pricing may change over time. Check the providers' official documentation before relying on specific limits.

---

## 🔄 CI/CD Pipeline

GreenCampus Cloud uses GitHub Actions to automate testing and Docker image builds.

The workflow is configured in:

```text
.github/workflows/ci.yml
```

The pipeline runs automatically on every push and pull request.

### CI/CD Workflow

**1. Test Job**
- Installs project dependencies.
- Executes automated pytest test cases.
- Verifies application functionality.

**2. Docker Job**
- Builds the Docker image.
- Starts the application container.
- Checks the application health endpoint.

### Workflow

```mermaid
flowchart TD
    A["Developer Pushes Code"]
    B["GitHub Repository"]
    C["GitHub Actions"]
    D["Run Automated Tests"]
    E["Build Docker Image"]
    F["Health Check"]
    G["Render Deployment"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
```

The workflow uses an in-memory database and temporary configuration values for testing. No production database credentials are required by the CI workflow.

---

## ⚠️ Limitations

The current version of GreenCampus Cloud has the following limitations:

1. Electricity consumption readings are entered manually.
2. Sample electricity data is generated for demonstration purposes.
3. The application does not support real-time electricity measurement.
4. Electricity costs and recommendations are estimates.
5. Free-tier hosting may cause slower initial loading after inactivity.
6. The login lockout counter is stored in memory and resets when the server restarts.
7. Email verification, password reset and two-factor authentication are not implemented.
8. Bootstrap, Bootstrap Icons and Chart.js are loaded through CDNs, requiring internet connectivity.
9. Recommendation thresholds are adjustable assumptions rather than engineering standards.
10. Buildings are not normalized according to floor area, occupancy or weather conditions.
11. Some dependency versions are not pinned exactly.

---

## 🔮 Future Enhancements

GreenCampus Cloud can be further improved through the following enhancements:

### 1. IoT Integration
Integrate IoT-based smart electricity meters to automatically collect real-time electricity consumption data.

### 2. AI and Machine Learning
Introduce predictive analytics and machine learning models to forecast future electricity consumption when sufficient historical data becomes available.

### 3. Automated Alerts
Implement email and notification alerts when unusual electricity consumption patterns are detected.

### 4. Mobile Application
Develop a mobile application to provide convenient access to energy monitoring information.

### 5. Renewable Energy Monitoring
Extend the platform to monitor renewable energy generation, including solar power.

### 6. Advanced Analytics
Introduce additional analytical features based on building floor area, occupancy, weather conditions and electricity tariff structures.

### 7. Enhanced Security
Implement password reset, two-factor authentication, audit logging and shared rate limiting.

### 8. Advanced Reporting
Introduce PDF reports and carbon-emission estimates using official emission factors.

---

## 🌍 Project Impact

GreenCampus Cloud demonstrates how cloud computing and digital innovation can support more efficient infrastructure management in educational institutions.

By providing centralized electricity consumption records, interactive analytics and transparent recommendations, the application helps administrators identify consumption patterns and areas that may require further investigation.

The project supports **SDG 9 – Industry, Innovation and Infrastructure** by demonstrating an affordable and scalable digital solution for campus resource monitoring.

---

**GreenCampus Cloud – Learn, Monitor, Analyse and Optimize. 🌱**