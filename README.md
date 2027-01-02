# EduFinance ERP

### Fee and Financial Management System for ERP

EduFinance ERP is a role-based financial management application developed to simplify institutional fee administration, student payments, receipt generation and scholarship management.

## 1. Project Information

| Parameter | Details |
|---|---|
| Developer | Jagruti Patil |
| Programme | M.Tech Computer Engineering |
| Institute | Veermata Jijabai Technological Institute (VJTI) |
| Subject | Software Engineering |
| Project | Fee and Financial Management System |
| Release | v1.0-assignment-1 |

## 2. Implemented Services

| ID | Service | Development Approach |
|---|---|---|
| S00 | Authentication and Authorization | AI-assisted development |
| S01 | Fee Management | Conventional coding approach with AI guidance |
| S02 | Payment Management | AI Coding Assistant |
| S03 | Receipt Management | AI Coding Assistant |
| S04 | Scholarship and Concession Management | AI-Assisted Refactoring |

## 3. Key Features

### Authentication and Authorization

- Secure registration and login
- JWT access tokens and refresh tokens
- Argon2 password hashing
- Role-based access control
- User and session management

### Fee Management

- Fee category management
- Fee structure creation and activation
- Student fee allocation
- Outstanding balance calculation
- Fee status tracking

### Payment Management

- Full and partial payments
- Simulated UPI, card and net banking transactions
- Payment history
- Duplicate transaction prevention using idempotency keys
- Overpayment prevention

### Receipt Management

- Receipt generation for successful payments
- Unique receipt numbers
- PDF receipt generation and download
- Role-based receipt access

### Scholarship Management

- Fixed and percentage-based scholarship schemes
- Student scholarship applications
- Application approval and rejection
- Automatic fee concession calculation
- Integration with fee and payment services

### Integrated Dashboard

- Role-based financial statistics
- Fee settlement visualization
- Recent payment transactions
- Scholarship statistics
- Quick service navigation

## 4. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migration | Alembic |
| Authentication | JWT, Argon2 |
| API Documentation | Swagger UI |
| PDF Generation | ReportLab |
| Testing | Pytest, Pytest-Cov |
| Code Quality | Ruff |
| Security Analysis | Bandit |
| Version Control | Git and GitHub |

## 5. System Architecture

The application follows a modular service-based architecture. The React frontend communicates with REST APIs implemented using FastAPI. Business logic is organized into individual service modules, while PostgreSQL provides persistent data storage.

Authentication and role-based authorization protect the financial services.

## 6. Project Structure

```text
EduFinance-ERP/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── database/
│   │   ├── services/
│   │   │   ├── auth/
│   │   │   ├── fees/
│   │   │   ├── payments/
│   │   │   ├── receipts/
│   │   │   └── scholarships/
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── context/
│   │   ├── layouts/
│   │   └── pages/
│   └── package.json
├── docs/
└── README.md
```

## 7. Installation and Execution

### Clone the repository

```bash
git clone https://github.com/jbpatilm26-jags/EduFinance-ERP.git
cd EduFinance-ERP
```

### Backend setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a PostgreSQL database and configure the backend `.env` file with the appropriate database credentials and JWT secret.

Apply database migrations:

```powershell
python -m alembic upgrade head
```

Start the backend:

```powershell
python -m uvicorn app.main:app --reload
```

### Frontend setup

Open another terminal:

```powershell
cd frontend
npm install
```

Configure the frontend `.env` file:

```text
VITE_API_URL=http://127.0.0.1:8000/api
```

Start the frontend:

```powershell
npm run dev
```

## 8. Application URLs

| Application | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |

## 9. User Roles

| Role | Responsibilities |
|---|---|
| Admin | User administration and financial service management |
| Accountant | Fee, payment, receipt and scholarship management |
| Student | Access to own financial records and scholarship applications |
| Parent | Restricted account access pending verified student association |

## 10. Testing and Security

The project includes automated tests for authentication, fee management, payments, receipts, scholarship management and financial integration.

Use a dedicated disposable PostgreSQL test database named `edufinance_test` before executing the test suite.

```powershell
python -m pytest tests/ -q
python -m ruff check app/ tests/
python -m bandit -r app/
```

Recorded testing evidence is maintained in the `docs/testing/` directory.

## 11. AI-Assisted Refactoring

The Scholarship Management Service was developed using a baseline implementation followed by AI-assisted refactoring.

Major improvements include:

- Reduction of scholarship summary queries from seven to two.
- Centralized transaction management.
- Reusable financial validation.
- Separation of approval and rejection responsibilities.
- Case-insensitive database-level uniqueness protection.
- Preservation of existing API contracts.

The SQL query count reduction is approximately 71.43%, based on code inspection.

## 12. Git Version Control

Separate feature branches are maintained to document the development approaches and implementation history.

The Assignment 1 submission is identified using the Git tag:

`v1.0-assignment-1`

## 13. Current Limitations

- Payment processing uses a simulated payment gateway.
- Parent-student account association is not implemented.
- The application is intended for academic demonstration rather than production deployment.
- Additional production security, scalability and deployment controls are required.

## 14. Future Scope — Assignment 2

- Multi-agent software development workflow
- Fine and Late Fee Management
- Refund Management
- Automated testing and security review through specialized agents

## Author

**Jagruti Patil**

M.Tech Computer Engineering, VJTI

Developed as part of the Software Engineering academic assignments.