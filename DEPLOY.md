# Deploying Skill Sentinel

This sets it up on one small server (1 GB RAM is enough) with automatic HTTPS. The same Dockerfile also works on Render, Railway or Fly.io; see the end.

You need: a domain name, a Linux server with a public IP, and about an hour for the one-time account setup below.

## 1. Point the domain at the server

Create a DNS **A record** for the (sub)domain you'll use, e.g. `skills.example.com`, pointing at the server's IP. Wait until `ping skills.example.com` shows that IP.

## 2. Prepare the server

```bash
curl -fsSL https://get.docker.com | sh
sudo ufw allow 22 && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
```

Copy this project to the server (`git clone`, or `scp` the zip and unzip it), then:

```bash
cd skill-sentinel
cp .env.example .env
```

Keep `.env` open; the next steps fill it in. In `.env` set `DOMAIN`, `BASE_URL` (with `https://`), `POSTGRES_PASSWORD` (letters and digits), and `SECRET_KEY` (`openssl rand -base64 48`).

## 3. Google sign-in

1. Go to https://console.cloud.google.com and create a project.
2. **APIs & Services → OAuth consent screen**: choose External, fill in the app name and your email, add your own email as a test user while testing, then **Publish app** when ready for everyone.
3. **Credentials → Create credentials → OAuth client ID → Web application**.
4. Under **Authorized JavaScript origins** add `https://skills.example.com`. For local development also add `http://localhost:5173`. No redirect URI is needed.
5. Copy the **Client ID** into `GOOGLE_CLIENT_ID`. There's no secret to store.

## 4. GitHub connection

1. https://github.com/settings/developers → **New OAuth App**.
2. Homepage URL: `https://skills.example.com`.
3. **Authorization callback URL: `https://skills.example.com/api/integrations/github/callback`**
4. Create it, copy the **Client ID**, then **Generate a new client secret** and copy it.
5. Put both in `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`.

For local development make a second OAuth App with callback `http://localhost:5173/api/integrations/github/callback`. The app only asks for `read:user`, so it can't see private repos or code.

## 5. Email (password reset and verification)

Use any SMTP provider. Verify your sending domain with them (SPF/DKIM records), or mail will land in spam.

| Provider | SMTP_HOST | SMTP_PORT | SMTP_SECURITY | SMTP_USER / SMTP_PASSWORD |
|---|---|---|---|---|
| Resend | `smtp.resend.com` | 465 | `ssl` | `resend` / your API key |
| Brevo | `smtp-relay.brevo.com` | 587 | `starttls` | your Brevo login / SMTP key |
| Amazon SES | your region's SMTP endpoint | 587 | `starttls` | SMTP credentials |

Set `SMTP_FROM` to an address on the verified domain.

## 6. Start it

```bash
docker compose up -d --build
docker compose logs -f app      # Ctrl+C to leave
```

Open `https://skills.example.com`. Caddy fetches the HTTPS certificate on first request (DNS must already point at the server).

The app refuses to start in production with a weak `SECRET_KEY` or a non-https `BASE_URL`, and says why in the log.

## 7. Check it works

Do these once, in a private window:

1. Sign up with email and password, and open the verification link from the email.
2. Sign out, use **Forgot password**, and complete the reset.
3. **Continue with Google**.
4. Settings → **Connect GitHub**, then Sync.
5. Settings → **Get code** for LeetCode, paste it in your LeetCode profile Summary, Verify, Sync.

## Running it

- **Update:** `git pull && docker compose up -d --build`. Missing database columns are added on start.
- **Logs:** `docker compose logs -f app`
- **Backup (do this on a schedule):**
  `docker compose exec -T db pg_dump -U skillsentinel skillsentinel | gzip > backup-$(date +%F).sql.gz`
- **Restore:** `gunzip -c backup.sql.gz | docker compose exec -T db psql -U skillsentinel skillsentinel`
- **Changing `SECRET_KEY`** signs everyone out and users must reconnect GitHub, since stored GitHub tokens are encrypted with it.

## Limits to know about

- **One app instance.** Syncs run inside the process and the login rate limiter is in memory. Running several copies needs Redis and a task queue (items 5 on your later-versions list).
- **Email is a dependency.** Without working SMTP, nobody can reset a password. With `REQUIRE_EMAIL_VERIFICATION=true`, nobody new can sign up by email either (Google sign-in still works).
- **Unofficial LeetCode API.** It can change or rate-limit without notice.

## Render, Railway, Fly.io

Skip Caddy and Postgres in the compose file. Create a web service from the `Dockerfile`, add a managed Postgres, and set the same variables from `.env.example`, with `DATABASE_URL` as `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB` and `BASE_URL` as the https address the platform gives you (or your custom domain). Use that address when registering the Google and GitHub apps. Keep it at one instance.
