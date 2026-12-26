# SkillBridge

SkillBridge matches a resume against entry-level tech jobs in India and shows why each job fits. It's built for students, fresh graduates and people looking for their first technical role. They often have projects and coursework rather than years of experience, and their resumes rarely use the same words as the job descriptions.

You upload a PDF or DOCX resume. SkillBridge reads it into a structured profile (skills, experience, projects, education), and you check that profile and fix anything it got wrong before confirming it. Matching then ranks the job catalogue against the confirmed profile. Every result lists the skills you have, the required and preferred skills you're missing, and a short explanation of how the score was put together.

The score measures how relevant a job is to your profile. It is not a prediction of whether you'll be hired, and the interface is designed not to suggest otherwise.

## How matching works

Each job gets two scores, which are combined into one.

The semantic score compares the meaning of your profile with the meaning of the job description, using sentence embeddings from [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). The model is pinned to one exact revision so results can be reproduced. This is what lets "built REST endpoints with FastAPI" count towards a job asking for backend API experience.

The skill score checks your skills against the job's required and preferred skills, weighting required skills at 0.70 and preferred at 0.30. A skill SkillBridge only inferred from your resume doesn't count until you accept it in profile review.

The final score is 60% semantic and 40% skills. Every run records which profile revision, model and algorithm versions it used, so an old result can always be explained later.

A small evaluation set of 14 fictional candidates compares this hybrid ranking with keyword-only and embedding-only ranking. In the top 5 results the hybrid has the best precision, recall and NDCG. In the top 10, all three find the same relevant jobs, and the hybrid orders them best. The weights are a reasonable starting point, not calibrated values.

## What's built

The backend is a FastAPI app on PostgreSQL. It handles accounts and sign-in, resume upload with file validation, parsing into a profile, and profile review with a full revision history. It also has the job catalogue with search and filters, and matching, whose results and history are stored and can't be changed afterwards.

The frontend is React with Vite. It has a public landing page with a small sample you can click through, sign-in and registration, resume upload, profile review, the job catalogue, and match results with the resume lines behind each matched skill. You can delete a resume, or your whole account, from inside the app. There's a light and a dark theme: the site starts with whichever your device uses, and the switch in the header changes it and remembers your choice.

The job catalogue is currently 32 sample listings with fictional companies, flagged as samples in the API. Loading real jobs from an external provider is planned but not started; no provider has been chosen.

## Running it locally

You'll need Python 3.14, Node 24 and PostgreSQL. The commands below are for a Unix-style shell; on Windows, use `.venv\Scripts\` instead of `.venv/bin/`.

The backend:

```sh
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # then fill in DATABASE_URL and SECRET_KEY
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m app.modules.jobs.seed                # the 32 sample jobs
.venv/bin/python -m app.modules.ai.embeddings.download   # model weights, about 90 MB, once
.venv/bin/uvicorn app.main:app --reload
```

The API runs on http://localhost:8000, with interactive docs at `/docs`. `.env.example` explains every setting.

The frontend:

```sh
cd frontend
npm ci
cp .env.example .env.local    # points at http://localhost:8000
npm run dev
```

It runs on http://localhost:5173, which is the origin the backend allows by default.

## Tests

The backend tests need a PostgreSQL database of their own, separate from the one the app uses. Its name has to end in `_test`. As a PostgreSQL superuser:

```sql
CREATE ROLE skillbridge_test LOGIN PASSWORD '<another password>';
CREATE DATABASE skillbridge_test OWNER skillbridge_test;
REVOKE CONNECT ON DATABASE skillbridge_test FROM PUBLIC;
```

Then add `TEST_DATABASE_URL` to `backend/.env` (see `.env.example`). A separate role means the tests' credentials can't open your development database even by mistake.

```sh
cd backend && .venv/bin/python -m pytest
cd frontend && npm test
```

pytest brings the test database up to the latest migration itself, and every test is rolled back, so it stays empty between runs. It never reads `DATABASE_URL`. It won't start at all if `APP_ENV` is `staging` or `production`, if the test database's name doesn't end in `_test`, or if it's the same database as `DATABASE_URL`. Without `TEST_DATABASE_URL`, the tests that need a database are skipped.

To rerun the matching evaluation and write a report to `backend/evaluation/reports/`:

```sh
cd backend && .venv/bin/python -m evaluation.run
```

## Known limitations

This is a side project, and a few things are worth knowing before you rely on it.

- Every resume and job used to evaluate matching is made up. The numbers above say the ranking behaves sensibly on that set, not that it works on real resumes.
- The scores aren't calibrated. A 72 is more relevant than a 60, but there's nothing special about either number.
- The embedding model reads at most 256 tokens, so a long resume or job description is cut short before it's compared. The test resumes never reach that limit.
- The job catalogue is the 32 sample listings. There are no real openings.
- There's no password reset and no email verification. If you forget your password, the account is lost.
- Each account can keep up to 10 resumes. Delete one to upload another.
- The demo runs on free hosting. The server goes to sleep when nobody has used it for a while, and the first request after that can take up to a minute.

## Documentation

- [docs/PRD.md](docs/PRD.md) has the product requirements. Requirement IDs that appear in code comments, such as FR-EXT-03, are defined there.
- [docs/FRONTEND_DESIGN_SYSTEM.md](docs/FRONTEND_DESIGN_SYSTEM.md) covers how the interface looks and behaves, and why.
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) covers running SkillBridge on a server as a demo.

## Licence

No licence has been chosen for SkillBridge yet. One thing to know before choosing: PDF reading uses [PyMuPDF](https://pymupdf.readthedocs.io/), which is licensed under AGPL-3.0. Running SkillBridge as a public web service means offering its source code to the people who use it.
