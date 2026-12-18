# Skill Sentinel

Tracks your skills from GitHub and LeetCode activity, scores each one, predicts which are decaying from inactivity, and recommends what to practice next.

Stack: FastAPI, SQLAlchemy 2, SQLite (Postgres in production), JWT session cookies · React, Vite, Tailwind, Recharts.

## Run it locally

You need Python 3.10 or newer and Node 18+. If `python3 --version` says older (common on a Mac), install a newer one first (`brew install python@3.12`); `start.sh` finds it by itself.

```bash
./start.sh
```

First run creates `backend/.venv` (Python 3.10+, found automatically), installs `backend/requirements.txt`, copies `backend/.env.example` to `backend/.env`, installs the frontend packages, and starts both servers. Open http://localhost:5173. Ctrl+C stops both. (Needs bash: macOS, Linux, WSL or Git Bash.)

Or run them yourself in two terminals:

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload

cd frontend && npm install && npm run dev
```

Create an account, then connect GitHub and LeetCode in Settings. In development, verification and password-reset emails are printed in the backend terminal, so those flows work without any email setup.

## Accounts and sign-in

- **Email and password**, with bcrypt hashing, a password policy (8+ characters, a letter and a number), login rate limiting, and email verification (set `REQUIRE_EMAIL_VERIFICATION=true` to make it mandatory).
- **Forgot password:** emailed single-use link, valid for 1 hour. Resetting or changing a password signs out every other device.
- **Sign in with Google:** needs `GOOGLE_CLIENT_ID`. An existing account with the same verified email is linked automatically.
- **Sessions** are an httpOnly, SameSite cookie, not something JavaScript can read. State-changing API calls from other sites are refused.

## Syncing only your own data

Typing someone else's username does nothing; accounts must be proven:

- **GitHub:** Settings → Connect GitHub (OAuth). Needs `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. Only `read:user` is requested: public repos and the contribution graph, no private code. The token is stored encrypted and gives 5,000 API calls an hour.
- **LeetCode:** Settings → enter your username → paste the one-time code into your LeetCode profile Summary → Verify. LeetCode has no OAuth, so this is the proof of ownership.
- Each GitHub or LeetCode account can be linked to one Skill Sentinel account. Disconnecting removes the data that came from it.

How the data is read:

- **GitHub:** the heatmap and streaks come from your contribution graph (last 365 days). Skills come from your most recently pushed non-fork repos (50 when connected): every language making up at least 5% of a repo counts (Jupyter Notebook counts as Python), dated by your own commits. Your last 90 days of pushes to forks and organisation repos are added too.
- **LeetCode:** the heatmap comes from your yearly submission calendar. Every topic you've solved becomes a DSA skill using LeetCode's all-time per-topic totals; those have no dates, so a topic's score moves only when it shows up in your 50 most recent accepted submissions. Each recent submission also counts towards the language you wrote it in. The endpoint is unofficial and can change.

## Configuration (`backend/.env` locally, `.env` in production)

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `production` turns on safety checks and hides `/docs` |
| `DATABASE_URL` | SQLite file | Any SQLAlchemy URL; production uses Postgres |
| `SECRET_KEY` | dev value | Signs sessions and encrypts GitHub tokens. 32+ random characters in production |
| `BASE_URL` | `http://localhost:5173` | The address people open; used in emails and the GitHub callback |
| `REQUIRE_EMAIL_VERIFICATION` | `false` | Block sign-in until the email is verified |
| `GOOGLE_CLIENT_ID` | empty | Enables the Google button |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | empty | Enables Connect GitHub |
| `RESEND_API_KEY` | empty | Resend API key for outgoing email |
| `EMAIL_FROM` | `Skill Sentinel <onboarding@resend.dev>` | Sender shown on verification and reset emails |

How to get the Google and GitHub keys is in **DEPLOY.md**. For local OAuth testing, register the localhost URLs listed there.

## Deploy

See **DEPLOY.md**: `docker compose up -d --build` gives you the app, Postgres and automatic HTTPS on one server.

## Tests

```bash
cd backend && source .venv/bin/activate && pytest
```

Covers auth (sessions, verification, reset, Google, rate limits, cross-site blocking), account linking, sync gating, scoring, database upgrades and the cleanup tool.

## Dependencies

`backend/requirements.txt` lists the backend packages (with minimum versions) and `frontend/package-lock.json` locks the frontend.

## Removing accounts

```bash
cd backend && source .venv/bin/activate
python -m scripts.cleanup --email person@example.com            # dry run: shows what would be deleted
python -m scripts.cleanup --email person@example.com --apply --revoke-github
```

Deletes the account and everything it owns (activity, skills, recommendations, calendars, tokens, Google/GitHub/LeetCode links, sessions), then verifies nothing is left and no other user's data changed. It always also clears any leftover demo data from older versions.

## How scoring works

Exactly as in the PRD (`backend/app/services/scoring.py`): score = 0.5 · recency + 0.3 · frequency + 0.2 · consistency, with half-lives of 60 days (DSA topics), 45 (languages) and 30 (other).

## Notes

- Databases from earlier versions are upgraded automatically on start (new columns and tables are added). Usernames typed in before this version are ignored until you connect or verify the account.
- Deleting a skill also deletes its activity, otherwise the next recompute would recreate it.
- A skill shows as inactive until dated activity for it appears.
- Dismissed and accepted recommendations are never recreated; pending ones are rebuilt on every recompute.
- Run a single app instance: syncs run in the process and the rate limiter is in memory.
