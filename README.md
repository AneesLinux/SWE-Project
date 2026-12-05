# SWE-Project — Shared Expense & Budget Tracker

CSAI 203 (Introduction to Software Engineering) course project,
Fall 2026, Zewail City.

## Team Members

- Abdulrahman Qenawi — 202401717 (architecture, auth sequence diagrams)
- Khaled Mohamed — 202511627 (technology stack, MVC mapping, class diagram)
- Anas Abdulmoghny — 202402154 (groups, splitting, ER diagram)
- Abdelrahman Sayed — 202300978 (budgets, alerts, analytics, reports, exports)

## Description

A Flask web application where users log personal expenses, create shared
groups to split bills, set monthly category budgets with 80%/100%
threshold alerts, view spending analytics (Chart.js) and export monthly
reports as PDF or CSV. Built on a strict MVC structure.

## Setup

```bash
python -m pip install -r requirements.txt
python src/seed.py        # optional: demo data (demo@tracker.com / demo123)
python src/app.py        # runs on http://127.0.0.1:5000
```

Run the tests:

```bash
python -m pytest tests -q
```

## Repository Structure

- `/docs` — SRS, Design Document, traceability and phase reports
  (see `docs/Phase4_Traceability_Abdelrahman.md` for the budgets/reports slice)
- `/src` — application source (models, controllers, services, view/templates)
- `/tests` — automated unit tests
- `/deployment` — deployment instructions and environment setup

## Features (Phase 4)

- **Auth & personal expenses** (branch `feature/auth-and-personal-expenses`):
  FR 1–2 (register/login), FR 4–5 (add/edit/delete personal expenses)
- **Budgets & reports** (branch `feature/abdelrahman-budgets-and-reports`):
  FR 12/15 (monthly category budgets), FR 13/16 (threshold alerts with
  deduplication), FR 17 (over-budget confirmation), FR 14/18 (analytics
  and monthly report), FR 19/20 (PDF/CSV export)
