<div align="center">

<img src="static/img/libratrack-logo.svg" alt="LibraTrack Logo" width="88" height="88" />

# LibraTrack

### Modern Library Management System Powered by MongoDB & Flask

<p>
  <strong>Dual-Portal Architecture</strong> &middot;
  <strong>Role-Based Access Control</strong> &middot;
  <strong>Atomic Circulation Safety</strong> &middot;
  <strong>Real-Time Aggregation Insights</strong>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-1739C0?style=for-the-badge&logo=python&logoColor=F0E6DA" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Flask-3.1-0B1644?style=for-the-badge&logo=flask&logoColor=F9A73B" alt="Flask" />
  <img src="https://img.shields.io/badge/MongoDB-PyMongo_4-1739C0?style=for-the-badge&logo=mongodb&logoColor=F9A73B" alt="MongoDB" />
  <img src="https://img.shields.io/badge/Bootstrap-5.3-3236BD?style=for-the-badge&logo=bootstrap&logoColor=F0E6DA" alt="Bootstrap 5" />
  <img src="https://img.shields.io/badge/Tests-Pytest_Passing-F28500?style=for-the-badge&logo=pytest&logoColor=0B1644" alt="Pytest" />
</p>

</div>

---

## Overview

**LibraTrack** is a full-stack, dual-portal library management platform engineered with **Python, Flask, PyMongo, and MongoDB**. Designed around a warm editorial design system (**Royal Cobalt `#1739C0`**, **Oat Cream `#F0E6DA`**, and **Tangerine Glow `#F9A73B`**), it pairs a refined user experience with production-grade NoSQL database engineering:

* **Two Distinct Secure Portals** — a dedicated **Administrator Console** for top-level inventory, membership, circulation, and analytics control, alongside a **Student / Borrower Portal** for live book availability lookup, one-click borrowing, self-returns, and reading history.
* **Database-First Integrity** — strict server-side MongoDB `$jsonSchema` + `$expr` cross-field validators, 9 unique/single/compound indexes, conditional atomic `$inc` copy protection, multi-document ACID transaction support (on replica sets / Atlas), and 4 live MongoDB aggregation pipelines.
* **High-Craft Interactive UX** — custom SVG brand identity, morphing sticky header, floating glassmorphic dock, full-screen editorial index menu, live role-scoped **`Ctrl + K` Command Palette**, interactive loan-duration slider, borrower signature pad, live digital reader pass preview, and password strength meter.

---

## Key Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>Administrator Console</h3>
      <ul>
        <li><strong>Executive Dashboard:</strong> Live KPIs, active circulation queue, department breakdown, and featured volume gallery.</li>
        <li><strong>Catalog &amp; Subject Shelves:</strong> Add, edit, delete, filter, and switch between editorial cards and compact tables.</li>
        <li><strong>Member Directory:</strong> Register, edit, filter by department, and inspect chronological borrowing timelines.</li>
        <li><strong>Circulation Desk:</strong> Issue books with a live 3–30 day due-date slider, optional signature pad, and one-click atomic returns.</li>
        <li><strong>Library Insights:</strong> Real-time analytics powered by MongoDB aggregation pipelines.</li>
        <li><strong>Profile &amp; Security Settings:</strong> Update profile metadata and rotate passwords with verification.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>Student / Borrower Portal</h3>
      <ul>
        <li><strong>Interactive Auth Experience:</strong> Split-screen Sign In (email or Member ID) and Registration with bespoke illustrations, live digital Reader Pass preview, and password strength meter.</li>
        <li><strong>Personalized Reader Home:</strong> Active loans summary, due-soon alerts, return history count, and available-now shelf picks.</li>
        <li><strong>Live Availability Catalog:</strong> Real-time shelf copy counts, shelf pill filters, <code>Available Only</code> switch, preview sheet, and one-click self-borrowing.</li>
        <li><strong>My Loans &amp; Reading Timeline:</strong> Track active loans, view returned history, and process ownership-verified self-returns.</li>
        <li><strong>Private Role-Scoped Search:</strong> <code>Ctrl + K</code> searches books and shelves without exposing other members' data.</li>
      </ul>
    </td>
  </tr>
</table>

---

## System Architecture

```mermaid
flowchart LR
    subgraph Client["Web Client (Bootstrap 5 + Custom UX Engine)"]
        A["Admin Console<br/>Dashboard • Books • Members • Desk • Insights"]
        S["Student Portal<br/>Home • Availability Catalog • My Loans • Profile"]
    end

    subgraph Flask["Flask Application Layer"]
        RBAC["RBAC & Session Guard<br/>@admin_required / @student_required"]
        SVC["Service Layer<br/>auth • book • member • borrow • report"]
    end

    subgraph Mongo["MongoDB (libratrack)"]
        C1[("categories<br/>$jsonSchema • unique name")]
        C2[("books<br/>$jsonSchema + $expr<br/>ISBN unique • title • categoryId+avail")]
        C3[("members<br/>$jsonSchema • regNo & email unique")]
        C4[("admins<br/>$jsonSchema • email unique")]
        C5[("borrowRecords<br/>$jsonSchema • member+status • book+date")]
    end

    A --> RBAC
    S --> RBAC
    RBAC --> SVC
    SVC --> C1 & C2 & C3 & C4 & C5
```

---

## Database Design & Engineering

### Collections & Schema Validation

All five collections enforce strict MongoDB server-side validation (`validationLevel: "strict"`, `validationAction: "error"`):

| Collection | Key Fields | Integrity Rules |
| :--- | :--- | :--- |
| **`categories`** | `name`, `description` | Required non-empty `name`; unique index on `name` |
| **`books`** | `title`, `author`, `ISBN`, `categoryId`, `category`, `totalCopies`, `availableCopies` | Non-negative integer copy counts + cross-field `$expr: { $lte: ["$availableCopies", "$totalCopies"] }` |
| **`members`** | `name`, `registrationNo`, `email`, `department`, `phone`, `passwordHash`, `role`, `bio` | Required strings, email regex validation, salted password hash, unique `registrationNo` & `email` |
| **`admins`** | `name`, `email`, `passwordHash`, `role`, `title`, `phone`, `bio`, `createdAt` | Required credentials, `role: "admin"`, unique `email` |
| **`borrowRecords`** | `memberId`, `bookId`, `issueDate`, `dueDate`, `returnDate`, `status` | Strict `ObjectId` references, BSON `date` timestamps, `status` enum `["Issued", "Returned"]` |

### Indexing Strategy

| Collection | Index Definition | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `books` | `{ ISBN: 1 }` | Unique | Prevents duplicate ISBNs & accelerates exact lookups |
| `books` | `{ title: 1 }` | Single | Accelerates title sorting and prefix lookups |
| `books` | `{ categoryId: 1, availableCopies: 1 }` | Compound | Finds available volumes inside a subject shelf |
| `members` | `{ registrationNo: 1 }` | Unique | Prevents duplicate member IDs & speeds sign-in |
| `members` | `{ email: 1 }` | Unique | Prevents duplicate emails & speeds sign-in |
| `admins` | `{ email: 1 }` | Unique | Enforces unique administrator accounts |
| `categories` | `{ name: 1 }` | Unique | Prevents duplicate subject shelves |
| `borrowRecords` | `{ memberId: 1, status: 1 }` | Compound | Fetches a reader's active vs. returned loans |
| `borrowRecords` | `{ bookId: 1, issueDate: -1 }` | Compound | Retrieves recent borrowing history for a book |

### Safe Circulation & Aggregation Pipelines

* **Conditional Atomic Updates & ACID Transactions:** Issuing a book executes `find_one_and_update({ _id, availableCopies: { $gt: 0 } }, { $inc: { availableCopies: -1 } })` so stock can never go negative under concurrent requests. When deployed on a MongoDB Replica Set or Atlas cluster, issue and return operations automatically run inside a **multi-document ACID transaction** (`session.with_transaction`); on standalone local MongoDB, a compensating atomic rollback protects stock consistency.
* **4 Real-Time Aggregation Reports:**
  1. **Currently Issued Books** — `$match`, `$lookup` (`books`, `members`), `$unwind`, `$sort`, `$project`
  2. **Top 5 Most Popular Books** — `$group`, `$sum`, `$sort`, `$limit`, `$lookup`
  3. **Activity by Department** — `$lookup` (`members`), `$unwind`, `$group` with conditional `$sum`, `$sort`
  4. **Monthly Circulation Summary** — `$group` by `$year` / `$month`, `$sum`, `$sort`

---

## Project Structure

```text
adbproject/
├── app.py                        # Flask application factory, filters & session hardening
├── config.py                     # Environment configuration (.env support)
├── requirements.txt              # Python dependencies
├── db/
│   ├── connection.py             # Shared PyMongo client & cached deployment detection
│   ├── setup_db.py               # Collections + strict $jsonSchema / $expr validators
│   ├── create_indexes.py         # All unique, single-field & compound indexes
│   ├── seed_data.py              # Deterministic sample catalog, loans & demo accounts
│   └── SCHEMA_VERSION.md         # Schema changelog
├── services/
│   ├── auth_service.py           # Password hashing, profile management & RBAC decorators
│   ├── book_service.py           # Book & Category CRUD + search queries
│   ├── member_service.py         # Member directory & borrowing history queries
│   ├── borrow_service.py         # Atomic $inc + transaction-safe issue/return engine
│   └── report_service.py         # Dashboard metrics & 4 MongoDB aggregation pipelines
├── routes/
│   ├── auth.py                   # /login, /register, /admin/login, /logout, /profile
│   ├── dashboard.py              # Admin dashboard & role-scoped /api/search
│   ├── books.py                  # Admin catalog & category management
│   ├── members.py                # Admin member directory & detail views
│   ├── borrow.py                 # Admin circulation desk
│   ├── reports.py                # Admin library insights
│   └── student.py                # Student portal (/student/dashboard, /catalog, /loans)
├── templates/                    # Editorial Jinja2 templates (Admin, Student, Auth, Profile)
├── static/
│   ├── css/style.css             # Royal Cobalt, Oat Cream & Tangerine Glow design system
│   ├── js/libratrack.js          # 60fps interactive UX engine (Cmd+K, dock, slider, pad)
│   └── img/                      # Custom SVG logo & bespoke editorial auth illustrations
├── demos/                        # Standalone CLI verification & benchmark scripts
│   ├── demo_validation.py        # Proves 8/8 schema & unique-index rejections
│   ├── demo_indexes.py           # COLLSCAN vs. IXSCAN benchmark via explain()
│   ├── demo_transaction.py       # Atomic $inc guard & forced-failure rollback test
│   └── demo_aggregations.py      # Formatted table outputs for all 4 pipelines
└── tests/
    └── test_app.py               # Pytest suite covering auth, RBAC & circulation flows
```

---

## Getting Started

### Prerequisites
* **Python 3.10+**
* **MongoDB Community Server** running locally on `mongodb://localhost:27017/` (or a MongoDB Atlas connection string in `.env`)

### 1. Clone & Install
```powershell
git clone https://github.com/argentium0/libratrack.git
cd libratrack
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env` if you want to customize `MONGO_URI`, `MONGO_DB_NAME`, or `FLASK_SECRET_KEY`:
```powershell
Copy-Item .env.example .env
```

### 3. Initialize Schema, Indexes & Seed Data
```powershell
python -m db.seed_data --force
```
This creates all 5 collections with strict validators, builds all 9 indexes, and seeds 5 categories, 15 books, 10 reader accounts, 1 administrator account, and 20 borrowing records.

### 4. Launch the Application
```powershell
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## Demo Accounts

| Portal | URL | Identifier / Email | Password |
| :--- | :--- | :--- | :--- |
| **Student / Borrower** | `/login` | `abdul.ahad@cuiatd.edu.pk` *(or `FA23-BCS-005`)* | `Student@123` |
| **New Reader Sign-Up** | `/register` | Register any new student/member account | *(min 8 chars + letters & numbers)* |
| **Administrator Console** | `/admin/login` | `admin@libratrack.io` | `Admin@123` |

---

## Verification & Database Benchmarks

Run the automated test suite and standalone MongoDB verification scripts anytime:

```powershell
# Automated RBAC, auth, profile & circulation tests
pytest -v

# 1. Schema Validation ($jsonSchema + $expr) & Unique Indexes (8/8 rejected)
python -m demos.demo_validation

# 2. Index Performance Benchmark: COLLSCAN vs. IXSCAN / EXPRESS_IXSCAN
python -m demos.demo_indexes

# 3. Conditional Atomic $inc Guard & Forced-Error Rollback Test
python -m demos.demo_transaction

# 4. Live Output for All 4 Aggregation Pipelines
python -m demos.demo_aggregations
```

<details>
<summary><strong>Optional: Enable Native Multi-Document Transactions on Local MongoDB</strong></summary>

1. Add the following to your local `mongod.cfg`:
   ```yaml
   replication:
     replSetName: "rs0"
   ```
2. Restart the MongoDB service (PowerShell as Administrator):
   ```powershell
   Restart-Service MongoDB
   ```
3. Initialize the single-node replica set once:
   ```powershell
   .\.venv\Scripts\python.exe -c "from pymongo import MongoClient; c=MongoClient('mongodb://localhost:27017/?directConnection=true'); print(c.admin.command('replSetInitiate', {'_id': 'rs0', 'members': [{'_id': 0, 'host': 'localhost:27017'}]}))"
   ```
LibraTrack automatically detects the replica set and executes issue/return operations inside native MongoDB ACID transactions.

</details>

---

<div align="center">
  <sub>Built with craft using Python, Flask, PyMongo, MongoDB, and Bootstrap 5.</sub>
</div>
