from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable
)


ROOT = Path('/home/khushboo/Documents/skill-sentinel')
OUT = ROOT / 'output/pdf/skill-sentinel-current-state.pdf'

NAVY = colors.HexColor('#10263f')
BLUE = colors.HexColor('#1f6feb')
TEAL = colors.HexColor('#0f766e')
INK = colors.HexColor('#1f2937')
MUTED = colors.HexColor('#5b6777')
LINE = colors.HexColor('#d8e0ea')
PALE = colors.HexColor('#f4f7fb')
PALE_BLUE = colors.HexColor('#eaf2ff')
PALE_GREEN = colors.HexColor('#e9f7f2')
PALE_AMBER = colors.HexColor('#fff7df')

styles = getSampleStyleSheet()
styles.add(ParagraphStyle('CoverTitle', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=29, leading=34, textColor=NAVY, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle('CoverSub', parent=styles['Normal'], fontName='Helvetica', fontSize=13, leading=19, textColor=MUTED, alignment=TA_CENTER, spaceAfter=18))
styles.add(ParagraphStyle('H1x', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=19, leading=23, textColor=NAVY, spaceBefore=8, spaceAfter=9))
styles.add(ParagraphStyle('H2x', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle('Bodyx', parent=styles['BodyText'], fontName='Helvetica', fontSize=9.2, leading=13.4, textColor=INK, spaceAfter=5))
styles.add(ParagraphStyle('Smallx', parent=styles['BodyText'], fontName='Helvetica', fontSize=7.8, leading=10.6, textColor=MUTED, spaceAfter=3))
styles.add(ParagraphStyle('Bulletx', parent=styles['BodyText'], fontName='Helvetica', fontSize=9, leading=12.5, leftIndent=12, firstLineIndent=-7, bulletIndent=0, textColor=INK, spaceAfter=3))
styles.add(ParagraphStyle('CodeX', parent=styles['BodyText'], fontName='Courier', fontSize=7.2, leading=9.4, textColor=INK, backColor=PALE, borderColor=LINE, borderWidth=.4, borderPadding=5, spaceAfter=5))
styles.add(ParagraphStyle('Callout', parent=styles['BodyText'], fontName='Helvetica', fontSize=9, leading=13, textColor=INK, backColor=PALE_BLUE, borderColor=BLUE, borderWidth=.6, borderPadding=7, spaceBefore=3, spaceAfter=8))


def P(text, style='Bodyx'):
    return Paragraph(text, styles[style])


def bullets(items):
    return [P('• ' + x, 'Bulletx') for x in items]


def table(rows, widths, header=True, font=7.7):
    data = [[P(str(c), 'Smallx') for c in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign='LEFT')
    ts = [
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('GRID', (0, 0), (-1, -1), .35, LINE),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    if header:
        ts += [('BACKGROUND', (0, 0), (-1, 0), NAVY), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white)]
        for c in range(len(rows[0])):
            data[0][c] = Paragraph(f'<font color="white"><b>{rows[0][c]}</b></font>', styles['Smallx'])
    for r in range(1 if header else 0, len(rows)):
        if r % 2 == (1 if header else 0):
            ts.append(('BACKGROUND', (0, r), (-1, r), PALE))
    t.setStyle(TableStyle(ts))
    return t


class Report(BaseDocTemplate):
    def __init__(self, filename, **kwargs):
        super().__init__(filename, pagesize=A4, rightMargin=17*mm, leftMargin=17*mm, topMargin=17*mm, bottomMargin=16*mm, **kwargs)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='normal')
        self.addPageTemplates([PageTemplate(id='main', frames=frame, onPage=self._page)])

    def _page(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(.5)
        canvas.line(self.leftMargin, h-12*mm, w-self.rightMargin, h-12*mm)
        canvas.setFont('Helvetica-Bold', 7.5)
        canvas.setFillColor(NAVY)
        canvas.drawString(self.leftMargin, h-9*mm, 'SKILL SENTINEL')
        canvas.setFont('Helvetica', 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(w-self.rightMargin, h-9*mm, 'Current project state | 17 December 2026')
        canvas.line(self.leftMargin, 11*mm, w-self.rightMargin, 11*mm)
        canvas.drawString(self.leftMargin, 7*mm, 'Repository snapshot documentation')
        canvas.drawRightString(w-self.rightMargin, 7*mm, f'Page {doc.page}')
        canvas.restoreState()


story = []

# Cover
story += [Spacer(1, 35*mm), P('Skill Sentinel', 'CoverTitle'), P('Full current-state project report', 'CoverSub'), HRFlowable(width='55%', thickness=2, color=BLUE, hAlign='CENTER'), Spacer(1, 13*mm)]
cover = [
    ['Snapshot date', '17 December 2026'],
    ['Purpose', 'Track skills from GitHub and LeetCode activity, score decay risk, forecast future strength, and recommend practice.'],
    ['Backend', 'FastAPI, SQLAlchemy 2, SQLite locally, PostgreSQL in production'],
    ['Frontend', 'React 18, Vite, Tailwind CSS, Recharts'],
    ['Delivery', 'Single Docker image for API + built frontend; Docker Compose adds PostgreSQL and Caddy HTTPS'],
    ['Current focus', 'GitHub OAuth account-linking flow; authorization requests now include prompt=select_account'],
]
story += [table(cover, [34*mm, 125*mm], header=False), Spacer(1, 13*mm), P('This report describes the repository as inspected, without exposing local secrets or environment values.', 'Callout'), PageBreak()]

# Contents and executive summary
story += [P('1. Executive summary', 'H1x'), P('Skill Sentinel is a personal skill-observability application. It converts authenticated activity from GitHub and LeetCode into dated activity logs, skill scores, risk categories, forecasts, and actionable recommendations. The product is organized around a protected dashboard with four main areas: Dashboard, Skills, Recommendations, and Settings.', 'Bodyx')]
story += [P('Current implementation is a coherent MVP with end-to-end authentication, ownership verification for external accounts, background synchronization, scoring, analytics, recommendations, account cleanup, database upgrades, and a production deployment path. The main operational constraint is intentional single-process execution: synchronization runs in-process and rate limiting is in memory.', 'Bodyx')]
story += [P('High-level status', 'H2x')]
story += [table([
    ['Area', 'Current state', 'Notes'],
    ['Product flow', 'Implemented', 'Sign up/sign in, connect sources, sync, score, forecast, recommend, provide feedback.'],
    ['GitHub OAuth', 'Implemented', 'Authorization-code flow; requests read:user; signed short-lived state; encrypted token storage.'],
    ['LeetCode ownership', 'Implemented', 'One-time code placed in profile Summary; unofficial GraphQL endpoint used for activity.'],
    ['Security posture', 'Implemented baseline', 'HttpOnly SameSite cookie, JWT session versioning, bcrypt, CSRF-style origin guard, security headers.'],
    ['Deployment', 'Documented', 'Dockerfile and compose setup with PostgreSQL and Caddy HTTPS.'],
    ['Verification', '49 tests collected', 'Frontend production build passes; full pytest run was not completed during this snapshot window.'],
], [35*mm, 32*mm, 92*mm]), Spacer(1, 5)]
story += [P('Important interpretation: an already-authorized GitHub app can return immediately to the callback. The current OAuth URL includes prompt=select_account to make the account picker visible, but GitHub may still not ask for a password when the browser session is already authenticated.', 'Callout'), PageBreak()]

# Architecture
story += [P('2. Architecture and runtime', 'H1x'), P('The application uses a same-origin web model in production. In local development, Vite serves the React app on port 5173 and proxies /api to FastAPI on port 8000. In production, FastAPI serves the built static frontend, while Caddy terminates HTTPS and forwards traffic to the app container.', 'Bodyx')]
story += [P('Runtime topology', 'H2x'), P('Browser → Caddy HTTPS → FastAPI application → SQLAlchemy → PostgreSQL (production). External calls go to GitHub REST/GraphQL, GitHub OAuth, Google token verification, LeetCode GraphQL, and SMTP when configured.', 'Callout')]
story += [table([
    ['Layer', 'Implementation', 'Responsibility'],
    ['Browser UI', 'React + React Router + Tailwind + Recharts', 'Auth screens, protected navigation, dashboards, charts, settings, feedback.'],
    ['HTTP client', 'Axios, frontend/src/api.js', 'JSON API calls, errors, 401 logout event.'],
    ['API', 'FastAPI routers under backend/app/routers', 'Auth, users, integrations, sync, skills, recommendations, analytics.'],
    ['Persistence', 'SQLAlchemy models + migrations', 'Users, tokens, logs, skills, recommendations, daily activity, LeetCode topics.'],
    ['Background work', 'FastAPI BackgroundTasks', 'Source sync and recomputation without a separate worker.'],
    ['Deployment', 'Dockerfile + docker-compose.yml + Caddyfile', 'Build frontend, run API, persist DB, automatic HTTPS.'],
], [31*mm, 61*mm, 67*mm]), Spacer(1, 5)]
story += [P('Application startup', 'H2x')] + bullets([
    'FastAPI lifespan checks production settings, applies additive database upgrades, and resets sync jobs left in running state after a restart.',
    'Production disables /docs and /openapi.json; development exposes them.',
    'Security headers include nosniff, frame denial, strict referrer policy, and HSTS when secure cookies are enabled.',
    'The SPA fallback serves index.html for non-API paths and safely serves built assets.',
]) + [PageBreak()]

# Product flows
story += [P('3. Product capabilities and user flows', 'H1x'), P('Authentication', 'H2x')] + bullets([
    'Email/password signup with username and email validation; bcrypt password hashes; minimum eight characters with a letter and number.',
    'Login accepts username or email and is rate limited. Sessions are signed JWTs stored in an HttpOnly, SameSite cookie.',
    'Email verification and password reset use single-use, hashed database tokens. In development, email links are logged if SMTP is absent.',
    'Google sign-in verifies Google ID tokens and links to an existing verified email account. Google-only accounts receive an unusable password hash until a password is added.',
    'Changing or resetting a password increments token_version, invalidating other sessions.',
])
story += [P('Source ownership and synchronization', 'H2x')] + bullets([
    'GitHub: Settings → Connect GitHub → GitHub OAuth authorization → callback exchanges code for token → identity is fetched → token is encrypted and linked to the user.',
    'LeetCode: user enters username → app generates a short-lived sentinel code → user places it in LeetCode Summary → app verifies ownership before syncing.',
    'A GitHub or LeetCode identity can be linked to only one Skill Sentinel account. Disconnecting purges source-owned logs, daily activity, and source-created skills as designed.',
    'Sync starts in the background and exposes idle/running/complete/failed state. The UI polls while running and refreshes user data when finished.',
])
story += [P('User-facing screens', 'H2x'), table([
    ['Route', 'Purpose'],
    ['/login', 'Email sign-in, account creation, Google sign-in, verification reminder.'],
    ['/forgot-password', 'Request a reset link.'],
    ['/reset-password', 'Set a new password from a single-use token.'],
    ['/verify-email', 'Consume the email-verification token.'],
    ['/', 'Dashboard: activity heatmap, streaks, skill scores, risk breakdown, forecasts, and up-next recommendations.'],
    ['/skills', 'List, add, inspect, and delete skills; deletion removes associated activity so recompute does not recreate it.'],
    ['/recommendations', 'Review pending recommendations, accept/dismiss them, and recompute.'],
    ['/settings', 'Connect/disconnect GitHub and LeetCode, sync sources, change password, resend verification, recompute.'],
], [37*mm, 122*mm]), PageBreak()]

# Data and scoring
story += [P('4. Data model and intelligence pipeline', 'H1x'), P('Core database entities', 'H2x'), table([
    ['Entity', 'Role', 'Notable fields'],
    ['User', 'Account, auth state, links, sync state', 'github_id, encrypted GitHub token, Google subject, LeetCode verification, sync status/error.'],
    ['AuthToken', 'Single-use verification/reset links', 'SHA-256 token hash, kind, expiry, used_at.'],
    ['ActivityLog', 'Per-skill dated activity', 'source, activity_type, skill_name, difficulty, timestamp.'],
    ['Skill', 'Computed or manual skill', 'category, score, decay probability, risk, half-life, activity count, last activity.'],
    ['Recommendation', 'Practice suggestion and feedback', 'type, title, content, target skill, priority, status.'],
    ['DailyActivity', 'Source calendar totals', 'source, day, count; used for heatmaps and streaks.'],
    ['SolvedTopic', 'LeetCode all-time topic totals', 'skill_name, solved; creates DSA skills but is undated.'],
], [30*mm, 48*mm, 81*mm]), Spacer(1, 5)]
story += [P('Scoring model', 'H2x'), P('The implementation follows the documented PRD formula: score = 0.5 × recency + 0.3 × frequency + 0.2 × consistency. Half-lives are 60 days for DSA topics, 45 days for languages, and 30 days for other skills. The score forecasts forward with exponential decay, and inactivity is defined below a score of 0.15.', 'Bodyx')]
story += [table([
    ['Signal', 'Meaning'],
    ['Recency', 'How recently dated activity occurred, decayed by category half-life.'],
    ['Frequency', 'Volume of activity in the recent window.'],
    ['Consistency', 'Regularity of activity across recent periods.'],
    ['Risk categories', 'Derived from days since activity, decay probability, recent activity trend, and current score.'],
    ['Forecast', 'Projected score at 30, 60, and 90 days without new practice.'],
], [38*mm, 121*mm]), Spacer(1, 5)]
story += [P('Source data rules', 'H2x')] + bullets([
    'GitHub contribution calendar provides daily totals for the last 365 days. Recent non-fork repositories provide languages; languages contributing at least 5% of repository bytes count. Jupyter Notebook is normalized to Python.',
    'Connected GitHub accounts inspect up to 50 recent repositories and add recent push activity from fork and organization repositories within the configured limits.',
    'LeetCode uses its yearly submission calendar for daily totals, all-time topic totals for DSA skills, recent accepted submissions for dated topic activity, and recent submissions for language activity.',
    'LeetCode integration is explicitly dependent on an unofficial endpoint that may change or rate-limit.',
]) + [PageBreak()]

# API
story += [P('5. Backend API surface', 'H1x'), P('All application endpoints are mounted beneath /api. Protected endpoints require the session cookie. The callback is intentionally excluded from the OpenAPI schema.', 'Bodyx')]
story += [table([
    ['Area', 'Endpoints', 'Behavior'],
    ['Auth', 'GET /auth/config; POST /auth/signup, /login, /logout, /google; GET /auth/me; POST /auth/forgot-password, /reset-password, /verify-email, /resend-verification, /change-password', 'Session lifecycle, Google, email verification and password recovery.'],
    ['Users', 'PUT /users/me', 'Update username.'],
    ['GitHub', 'GET /integrations/github/authorize; GET /integrations/github/callback; DELETE /integrations/github', 'OAuth link, callback, disconnect.'],
    ['LeetCode', 'POST /integrations/leetcode/start, /verify; DELETE /integrations/leetcode', 'Ownership proof, verification, disconnect.'],
    ['Sync', 'POST /sync/github, /leetcode, /all; GET /sync/status', 'Background source synchronization and status.'],
    ['Skills', 'GET /skills; GET /skills/{id}; POST /skills; DELETE /skills/{id}; POST /skills/recompute', 'CRUD, detail forecasts, recomputation.'],
    ['Recommendations', 'GET /recommendations; POST /recommendations/{id}/feedback', 'List and accept/dismiss.'],
    ['Analytics', 'GET /analytics/summary, /heatmap, /streaks', 'Dashboard aggregates.'],
    ['Operations', 'GET /health', 'Health check returns {"ok": true}.'],
], [28*mm, 72*mm, 59*mm]), Spacer(1, 5)]
story += [P('GitHub OAuth request', 'H2x'), P('The generated authorization URL is https://github.com/login/oauth/authorize with client_id, redirect_uri, scope=read:user, signed state, allow_signup=false, and prompt=select_account. The callback validates state, exchanges the code, fetches the GitHub identity, prevents duplicate account links, encrypts the token, and redirects to Settings with a success/error query parameter.', 'Callout'), PageBreak()]

# Files and operations
story += [P('6. Repository map', 'H1x'), table([
    ['Path', 'What it contains'],
    ['backend/app/main.py', 'FastAPI app, startup migration, sync reset, middleware, security headers, SPA serving.'],
    ['backend/app/config.py', 'Environment-backed settings and GitHub enablement check.'],
    ['backend/app/models.py', 'SQLAlchemy tables and indexes.'],
    ['backend/app/security.py', 'Password policy, bcrypt, JWT sessions, OAuth state, token hashing.'],
    ['backend/app/routers/', 'HTTP route modules for auth, users, integrations, sync, skills, recommendations, analytics.'],
    ['backend/app/services/', 'GitHub/LeetCode ingestion, Google verification, scoring, recommendations, email, source cleanup.'],
    ['backend/tests/', '49 collected tests covering auth, integrations, scoring, sync parsing, migration, cleanup, and isolation.'],
    ['frontend/src/App.jsx', 'Route tree and protected shell.'],
    ['frontend/src/pages/', 'Login/recovery/verification and protected product pages.'],
    ['frontend/src/components/', 'Charts, tables, panels, navigation, auth shell, recommendation UI.'],
    ['frontend/src/api.js', 'Axios API wrapper and error/401 behavior.'],
    ['Dockerfile', 'Multi-stage frontend build followed by Python runtime image.'],
    ['docker-compose.yml', 'PostgreSQL, app, Caddy, persistent volumes.'],
    ['DEPLOY.md', 'Domain, OAuth, SMTP, production, backup, restore, and hosting instructions.'],
], [47*mm, 112*mm]), Spacer(1, 5)]
story += [P('Development commands', 'H2x'), P('<font name="Courier">./start.sh</font> starts backend and frontend locally. Alternatively, run Uvicorn from backend and Vite from frontend. The frontend production build was run successfully during this report generation.', 'Bodyx'), P('Production command: <font name="Courier">docker compose up -d --build</font>. The application is designed to run as one app instance because sync jobs and the in-memory rate limiter are process-local.', 'Bodyx'), PageBreak()]

# Config/deploy
story += [P('7. Configuration and deployment', 'H1x'), table([
    ['Variable', 'Default / requirement', 'Use'],
    ['ENVIRONMENT', 'development; production enables checks', 'Controls production hardening and docs visibility.'],
    ['DATABASE_URL', 'SQLite locally; PostgreSQL in production', 'SQLAlchemy connection.'],
    ['SECRET_KEY', 'Development placeholder; production random 32+ chars', 'Signs sessions, OAuth state, encrypts GitHub tokens.'],
    ['BASE_URL', 'http://localhost:5173 locally; HTTPS in production', 'Public URL for email links and GitHub callback.'],
    ['GOOGLE_CLIENT_ID', 'Optional', 'Enables Google sign-in.'],
    ['GITHUB_CLIENT_ID / SECRET', 'Optional; both required', 'Enables Connect GitHub.'],
    ['REQUIRE_EMAIL_VERIFICATION', 'false', 'If true, blocks unverified email sign-in.'],
    ['SMTP_*', 'Optional locally; required for reliable production email', 'Verification, reset, and password-change notices.'],
], [48*mm, 51*mm, 60*mm]), Spacer(1, 5)]
story += [P('OAuth callback requirements', 'H2x')] + bullets([
    'Local callback: http://localhost:5173/api/integrations/github/callback.',
    'Production callback: https://<your-domain>/api/integrations/github/callback.',
    'The registered GitHub OAuth app and BASE_URL must agree exactly, including scheme, host, port, and path.',
    'A production start is refused for a weak SECRET_KEY or non-HTTPS BASE_URL.',
])
story += [P('Deployment assets', 'H2x')] + bullets([
    'Dockerfile builds the Vite frontend with Node 20 Alpine, then copies the output into a Python 3.12 slim image.',
    'docker-compose.yml runs PostgreSQL 16, the app, and Caddy 2 with persistent database and certificate/config volumes.',
    'Caddy is the only published service; the app is internal to the Compose network.',
    'DEPLOY.md includes backup/restore commands and notes that changing SECRET_KEY signs users out and requires GitHub reconnection.',
]) + [PageBreak()]

# Quality/security/risks
story += [P('8. Quality, security, and known limitations', 'H1x'), P('Implemented safeguards', 'H2x')] + bullets([
    'Passwords are bcrypt-hashed; raw password-reset and verification tokens are not stored, only hashes.',
    'Session cookies are HttpOnly and SameSite; state-changing API requests are checked against allowed origins.',
    'OAuth redirects carry short-lived signed state tied to the initiating user and purpose.',
    'GitHub tokens are encrypted at rest; API responses expose connection state and username but not the token.',
    'Account ownership is enforced before source sync, and duplicate external identities are rejected.',
    'Protected resources validate ownership before skill/recommendation operations.',
])
story += [P('Known limitations and operational risks', 'H2x'), table([
    ['Item', 'Impact / mitigation'],
    ['Single-process sync', 'A restart interrupts work; startup resets stuck running states. Multiple instances require a queue and shared limiter.'],
    ['In-memory rate limiter', 'Limits are per process and reset on restart. Horizontal scaling needs Redis or equivalent.'],
    ['Unofficial LeetCode API', 'Endpoint schema or availability may change; sync errors are surfaced and prior data is retained.'],
    ['SMTP dependency', 'Without SMTP, email links are logged; production verification/reset flows need a real mail provider.'],
    ['OAuth prior authorization', 'GitHub can skip consent; prompt=select_account now asks for account selection, but an existing GitHub session may remain.'],
    ['Database migration strategy', 'Startup migration is additive and lightweight; there is no full migration framework or rollback history.'],
    ['No visible CI workflow', 'Tests are present locally, but no CI configuration was found in the repository snapshot.'],
], [45*mm, 110*mm]), Spacer(1, 5)]
story += [P('Testing and verification snapshot', 'H2x')] + bullets([
    'Pytest collection found 49 tests across application behavior, auth, integrations, migration, scoring, sync parsing, cleanup, and data isolation.',
    'The frontend production build completed successfully with Vite. Vite emitted a bundle-size warning for the main JavaScript chunk, not a build failure.',
    'The modified GitHub OAuth service passed Python compilation. The full pytest execution did not finish within the observed verification window, so its final pass/fail result is not claimed here.',
]) + [PageBreak()]

# Workflows and next steps
story += [P('9. End-to-end workflows', 'H1x'), P('New user to insight', 'H2x'), P('Sign up or sign in → verify email if required → open Settings → prove ownership of GitHub and/or LeetCode → start sync → background job imports activity → recompute creates/updates skills → scoring derives risk and forecasts → recommender creates pending practice items → Dashboard and Recommendations present the result.', 'Callout')]
story += [P('GitHub connection sequence', 'H2x')] + [P('1. Frontend calls GET /api/integrations/github/authorize.<br/>2. Backend checks both GitHub credentials exist and creates a signed state token.<br/>3. Browser navigates to GitHub authorization endpoint with read:user and prompt=select_account.<br/>4. GitHub returns code/state or cancellation error.<br/>5. Backend validates state, exchanges code, fetches /user, prevents duplicate links, encrypts token, and redirects to Settings.<br/>6. Settings refreshes /api/auth/me and offers Sync GitHub.', 'Bodyx')]
story += [P('Recommended next engineering steps', 'H2x')] + bullets([
    'Complete a clean full pytest run and record the result in CI.',
    'Add CI for backend tests and frontend build, plus linting if desired.',
    'Introduce a migration history/tool if schema evolution becomes frequent.',
    'Move sync jobs to a durable queue and move rate limiting to shared storage before running multiple app instances.',
    'Add structured logging/monitoring around external API failures, sync duration, and OAuth callback errors.',
    'Consider GitHub App/OAuth token expiry changes and rotate/refresh credentials as GitHub platform policy evolves.',
    'Add end-to-end browser tests for signup, OAuth callback handling, sync polling, and account disconnect behavior.',
])
story += [P('10. Current-state conclusion', 'H1x'), P('The repository currently represents a working, security-conscious MVP for personal skill tracking. The core value chain is implemented end to end: authenticated ownership → external activity → normalized logs → skill intelligence → forecasts → recommendations. The strongest areas are the clear separation between routers/services, source ownership safeguards, production deployment documentation, and broad backend test coverage. The main gaps are operational maturity rather than missing core product functionality: durable background processing, shared rate limiting, CI, observability, and stronger verification of the full deployment path.', 'Bodyx'), Spacer(1, 8), P('Reference files: README.md, DEPLOY.md, backend/app/, backend/tests/, frontend/src/, Dockerfile, docker-compose.yml, Caddyfile, and start.sh.', 'Smallx')]

doc = Report(str(OUT), title='Skill Sentinel - Current State')
doc.build(story)
print(OUT)
