# Deploying SkillBridge

This guide puts SkillBridge on a single Linux server as a demo. People can register, upload a resume, review and confirm their profile, and match it against the 32 sample job listings, each of which the API flags as `is_sample`.

It's worth reading the whole thing once before you start.

For a free demo without a server of your own, section 12 covers Render and Neon instead.

## 1. Choose the environment

`APP_ENV` decides two things. It has no default: if it isn't set, the app refuses to start rather than run as `development` and skip the checks.

| `APP_ENV` | Startup safety checks | Sample job listings |
|---|---|---|
| `development`, `test` | the basic ones: known `APP_ENV` and `LOG_LEVEL`, an HMAC `JWT_ALGORITHM`, a token lifetime of 1 to 1440 minutes, a readable `DATABASE_URL` (and under `test`, one whose name ends in `_test`) | shown; `seed` loads them |
| `staging` (this guide) | all of them (section 4) | shown; `seed` loads them |
| `production` | all of them | hidden everywhere, matching included; `seed` refuses to run |

There is no way to load real job listings yet. Under `production` the catalogue is empty, so every matching run returns no results. Use `staging` until a real job source exists.

## 2. What you need

You need a Linux x86_64 server with Python 3.14 (the tested version is in `backend/.python-version`) and PostgreSQL, either on the same machine or managed; development uses version 18. There's no GPU code: the embedding model runs on ONNX Runtime on the CPU, and PyTorch isn't installed. You'll also need a domain name with a TLS certificate, and nginx or Caddy as a reverse proxy. Node.js (24 in development) is only needed to build the frontend, and that can happen on any machine.

Memory is the number to watch. Each API worker loads its own copy of the embedding model. On the development machine one worker sits at about 270 MB once the model is loaded and peaks at about 340 MB during a matching run, so a 512 MB server can run one worker. Measure your own after the first match before adding more. For disk, allow about 90 MB for the model files, about 350 MB for the Python packages, and room for uploaded resumes at up to 5 MB each.

## 3. One-time setup

Run these as an administrator. The paths are examples; use them consistently.

```sh
# A system user that owns the app. No login shell.
sudo useradd --system --home /opt/skillbridge --shell /usr/sbin/nologin skillbridge

# Code, plus two folders that must survive code updates.
sudo mkdir -p /opt/skillbridge /var/lib/skillbridge/resumes /var/lib/skillbridge/models
sudo chown -R skillbridge: /opt/skillbridge /var/lib/skillbridge
sudo chmod 700 /var/lib/skillbridge/resumes   # resumes are personal data
```

Put the repository in `/opt/skillbridge/app`, then install the backend from the lock file rather than `requirements.txt`:

```sh
cd /opt/skillbridge/app/backend
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.lock
```

The lock file pins every package at the version the tests ran with. One package can't be pinned from the Windows development machine: `uvloop`, which is Linux-only. pip installs a current version of it.

### Database

Create a role and a database for the app. Don't use a superuser, and don't give the role `CREATEDB`:

```sql
CREATE ROLE skillbridge LOGIN PASSWORD '<a long random password>';
CREATE DATABASE skillbridge_db OWNER skillbridge;
```

Don't install the test requirements on the server, and don't give this database a name ending in `_test`: deployments refuse one. The test suite never reads `DATABASE_URL`. It only uses `TEST_DATABASE_URL`, whose database name must end in `_test`, and it won't start when `APP_ENV` is `staging` or `production`.

## 4. Settings

Settings are environment variables. Keep them in one file that only root can read, for example `/etc/skillbridge/backend.env` with permissions `600 root:root`. systemd reads it and passes the values to the app. There must be no `backend/.env` on the server: the app would read it alongside the real settings, so under `staging` and `production` it refuses to start when one exists.

| Setting | Value for this deployment | Notes |
|---|---|---|
| `APP_ENV` | `staging` | See section 1. Missing or unknown values stop the app. |
| `SECRET_KEY` | 64+ random characters | Generate with `python3 -c "import secrets; print(secrets.token_urlsafe(64))"`. Under 32 characters stops the app. Changing it signs everyone out. |
| `DATABASE_URL` | `postgresql+psycopg://skillbridge:<password>@localhost:5432/skillbridge_db` | URL-encode special characters in the password. Database on another machine: add `?sslmode=require`. Not set, or a name ending in `_test`, stops the app. |
| `CORS_ORIGINS` | `https://<your domain>` | The site's own `https://` origin. `*`, `http://` or localhost stops the app. |
| `EMBEDDING_ALLOW_DOWNLOAD` | `false` | `true` stops the app. Download the model in section 5. |
| `RESUME_STORAGE_BACKEND` | `local` | `local` keeps resume files in `RESUME_STORAGE_DIR`. `database` keeps them in the `resume_files` table instead, for hosts whose disk doesn't survive a restart (section 12). |
| `RESUME_STORAGE_DIR` | `/var/lib/skillbridge/resumes` | Never served by the web server. Not set, a relative path, a folder inside the repository, or one other users can read (anything but `chmod 700`) stops the app. |
| `EMBEDDING_CACHE_DIR` | `/var/lib/skillbridge/models` | |
| `EMBEDDING_THREADS` | `1` | CPU threads for the model. `0` lets ONNX Runtime use every core, which only helps on a machine the app has to itself. |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. |
| `JWT_ALGORITHM` | `HS256` | `HS384` and `HS512` are also accepted; anything else stops the app. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | There is no refresh token, so users sign in again after this long. Outside 1 to 1440 stops the app. |
| `RESUME_MAX_SIZE_MB` | `5` | The app refuses any request body over this plus 1 MB as it arrives. Keep the proxy's limit (section 7) the same. |
| `TRUSTED_PROXY_HOPS` | `1` | How many proxies in front of the app add to `X-Forwarded-For`; the app reads the client's address from that end of the header. 1 behind nginx. Too high, and a client can pick its own address and escape the rate limits; `check_deployment.py` catches that. |
| `CLIENT_IP_HEADER` | empty | Behind nginx, leave it empty. On a host behind Cloudflare, such as Render, set `CF-Connecting-IP`: Cloudflare writes it, and the number of `X-Forwarded-For` entries there isn't fixed. Never name a header the client can set itself. |
| `PASSWORD_HASH_CONCURRENCY` | `2` | How many passwords are hashed or checked at once, each using about 64 MB for a moment. Others wait for a turn. 2 suits a 512 MB server. |
| `PASSWORD_HASH_WAIT_SECONDS` | `10` | How long a sign-in waits for a turn before getting 503 "busy, try again". |
| `RATE_LIMIT_ENABLED` | `true` | The app's own rate limits (section 7). |
| `RATE_LIMIT_AUTH_PER_MINUTE`, `RATE_LIMIT_AUTH_BURST` | `10`, `6` | Sign-in and registration, per address: 6 at once, then 10 a minute. Raise them if a whole class signs in from one college network. |
| `RATE_LIMIT_HEAVY_PER_MINUTE`, `RATE_LIMIT_HEAVY_BURST` | `6`, `4` | Resume uploads and matching runs, per signed-in user. |

`backend/.env.example` lists every setting with comments.

When a check fails, the app refuses to start and lists every problem. The message never contains `SECRET_KEY` or the database password.

Under `staging` and `production` the app also connects to the database at startup and refuses to start unless every migration has been applied, and it turns off the interactive API docs (`/docs`, `/redoc`, `/openapi.json`).

## 5. Before the first start

Run these from `/opt/skillbridge/app/backend` as the `skillbridge` user, with the settings file loaded:

```sh
.venv/bin/python -m alembic upgrade head                 # create or upgrade the tables
.venv/bin/python -m app.modules.ai.embeddings.download   # fetch the pinned model once (~90 MB)
.venv/bin/python -m app.modules.jobs.seed                # load the 32 sample jobs (safe to repeat)
```

The download command always fetches the model, even when `EMBEDDING_ALLOW_DOWNLOAD=false`; that is its purpose. After it runs, the API never needs internet access.

## 6. Running the API

Every start runs three steps, in this order:

1. `python -m alembic upgrade head`: applies any new migrations. If this is skipped or fails, the API itself won't start (section 4).
2. `python -m app.recovery`: a restart stops any resume being read and any matching run in progress. This command marks them failed, with a message telling the candidate what to do. It must only run while no API process is running, because while the API runs those states mean work in progress. Running it before the API starts guarantees that.
3. `uvicorn`, listening on `127.0.0.1` only, behind the proxy.

An example systemd unit, `/etc/systemd/system/skillbridge-api.service`:

```ini
[Unit]
Description=SkillBridge API
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
User=skillbridge
Group=skillbridge
WorkingDirectory=/opt/skillbridge/app/backend
EnvironmentFile=/etc/skillbridge/backend.env
ExecStartPre=/opt/skillbridge/app/backend/.venv/bin/python -m alembic upgrade head
ExecStartPre=/opt/skillbridge/app/backend/.venv/bin/python -m app.recovery
ExecStart=/opt/skillbridge/app/backend/.venv/bin/uvicorn app.main:app \
    --host 127.0.0.1 --port 8000 --workers 2 \
    --proxy-headers --forwarded-allow-ips 127.0.0.1
Restart=on-failure
UMask=0077
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now skillbridge-api
journalctl -u skillbridge-api -f      # logs
```

Choose the number of workers from memory (section 2), since each one loads the model separately. Resume reading runs as a background task inside whichever worker received the upload, and matching runs inside the request itself.

The first match on each worker also loads the model, which takes about a second on the development machine (longer on a slow CPU). A matching run over the 32 sample jobs then takes a few seconds.

Logs go to the journal with a timestamp, level and module on each line. They never contain resume text.

## 7. Reverse proxy and frontend

The proxy handles HTTPS and the protections the app doesn't have yet, and serves the frontend. Serve the frontend and the API from the same domain, with the API under `/api/`.

Build the frontend with the site's own address. It is public: never put secrets in it.

```sh
cd frontend
npm ci
VITE_API_BASE_URL=https://<your domain> npm run build     # output: frontend/dist/
```

Copy `frontend/dist/` to the server, for example to `/var/www/skillbridge`.

Four things are not optional:

1. HTTPS only, with plain HTTP redirected. Sign-in tokens and passwords must never travel unencrypted.
2. A request body limit of about 6 MB. The app has the same limit and stops a larger body as it arrives, but the proxy should refuse it before it ever reaches the app.
3. Rate limits on `POST /api/v1/auth/login`, `POST /api/v1/auth/register`, `POST /api/v1/resumes` and `POST /api/v1/matches`. Each sign-in attempt uses about 64 MB of memory for password hashing, and each match takes seconds of CPU.
4. `RESUME_STORAGE_DIR` and the code folder are never served.

An example nginx server block. Adjust it, and test it with `nginx -t`:

```nginx
limit_req_zone $binary_remote_addr zone=sb_auth:10m  rate=10r/m;
limit_req_zone $binary_remote_addr zone=sb_heavy:10m rate=6r/m;
limit_req_status 429;   # "too many requests", not nginx's default 503

server {
    listen 443 ssl;
    server_name <your domain>;
    # ssl_certificate / ssl_certificate_key: from your certificate provider

    client_max_body_size 6m;
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer" always;

    root /var/www/skillbridge;
    location / { try_files $uri /index.html; }        # the React app

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;                      # the first match on a cold worker is slow
    }
    location ~ ^/api/v1/auth/(login|register)$ {
        limit_req zone=sb_auth burst=5 nodelay;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location ~ ^/api/v1/(resumes|matches)$ {
        limit_req zone=sb_heavy burst=3 nodelay;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
server { listen 80; server_name <your domain>; return 301 https://$host$request_uri; }
```

The API docs at `/docs` and `/openapi.json` are not under `/api/`, so this configuration doesn't expose them, and the app turns them off when deployed anyway.

The app also limits these four routes itself, and answers 429 with a `Retry-After` header: sign-in and registration per client address, uploads and matching per signed-in user. Its counters are kept in memory by each worker, so with 2 workers a client gets up to twice the limit. That's why the nginx limits stay here as the main ones; on a host with no proxy of your own, the app's limits are the only ones.

The app sets its own security headers on every API response: `X-Content-Type-Options`, `Referrer-Policy`, a `Content-Security-Policy` that allows nothing, `X-Frame-Options`, `Cache-Control: no-store`, and HSTS when deployed. nginx adds some of the same headers again, which browsers accept; the `add_header` lines above are there for the React app's files.

## 8. Checking it works

On the server:

```sh
curl -s http://127.0.0.1:8000/health      # {"status":"ok"}: the process is running
curl -s http://127.0.0.1:8000/health/db   # {"status":"ok","database":"connected"}; 503 if not
```

From any other machine, check what the proxy actually does. Section 7 describes the configuration, but this tries each part against the live site:

```sh
python backend/tools/check_deployment.py https://<your domain>
python backend/tools/check_deployment.py https://<your domain> --api-url https://<api address>   # API hosted separately
```

It checks:
- the certificate, and that plain HTTP redirects to HTTPS;
- the site's HSTS and `nosniff` headers, and the API's own security headers;
- that the API answers, and that a 7 MB upload is refused;
- that repeated sign-ins and matching requests get 429, and that claiming another address in `X-Forwarded-For` or `CF-Connecting-IP` doesn't get round either limit;
- that the API docs, `.env` files, the code and the resume folder aren't served.

It needs only Python, creates nothing, and exits with 1 if anything fails. The rate-limit checks make up to 25 failed sign-ins and 15 matching requests without a token, so that address may be blocked from signing in and matching for a minute afterwards; add `--skip-rate-limit` to leave them out.

Then, in a browser on `https://<your domain>`, go through the whole journey with a made-up candidate:

1. Register.
2. Upload a resume.
3. Wait for it to be read.
4. Confirm the profile.
5. Run matching. Expect 32 results, all sample jobs.

## 9. Backups

With `RESUME_STORAGE_BACKEND=database` the files are in the database, and `pg_dump` alone covers both. Otherwise, back up the database and the resume folder together, from the same point in time. Each resume row refers to a file in the folder, so restoring one without the other breaks them. For example, every night:

```sh
pg_dump --format=custom skillbridge_db > /backups/skillbridge-$(date +%F).dump
tar -czf /backups/resumes-$(date +%F).tar.gz -C /var/lib/skillbridge resumes
```

Keep backups somewhere only administrators can read: they contain personal data.

## 10. Updating

```sh
cd /opt/skillbridge/app && git pull             # the new version
cd backend && .venv/bin/pip install -r requirements.lock
sudo systemctl restart skillbridge-api          # migrations and recovery run first
```

Rebuild and copy the frontend if it changed.

To change a dependency:

1. Edit `requirements.txt` on the development machine and install it there.
2. Run the tests.
3. Regenerate the lock with `python tools/lock_requirements.py`.
4. Commit both files.

A test fails if the two files disagree.

## 11. Known limits of this deployment

This setup is for one server: resumes live on its local disk and every worker holds its own copy of the model. Resume reading also happens inside the API process rather than in a separate worker.

Sessions can't be ended on the server, and there are no refresh tokens, so a token stays valid until it expires after 30 minutes.

Deleting a resume in the app removes its file as well. There's no way to delete an account yet, though, and removing a user or a resume directly in the database leaves the files behind in a local storage folder. Files kept in the database go with their rows.

PDF reading uses PyMuPDF, which is AGPL-3.0. Running SkillBridge as a public web service means offering its source code to the people who use it.

## 12. Free hosting on Render and Neon

This is the setup the demo runs on. Everything is on free plans, and none of them asked for a payment card. It works for showing the app to people, but read the limits at the end first.

**Database: Neon.** Create a project in the region closest to Render's (Singapore for India), then a role and a database for the app. Use the direct connection string, not the pooled one, with `?sslmode=require`. Cap the compute at 0.25 CU so the free monthly hours last. Load the sample jobs once from your own machine with `APP_ENV=staging` and that `DATABASE_URL`.

**API: a Render web service** (free, same region), with root directory `backend`:

- Build command: `pip install -r requirements.lock && python -m app.modules.ai.embeddings.download`
- Start command: `python -m alembic upgrade head && python -m app.recovery && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers --forwarded-allow-ips '*'`
- Health check path: `/health`

Free web services have no pre-deploy step, which is why migrations and recovery run in the start command. Settings, on top of section 4:

| Setting | Value |
|---|---|
| `PYTHON_VERSION` | `3.14` |
| `APP_ENV` | `staging` |
| `CORS_ORIGINS` | the static site's `https://…onrender.com` address |
| `EMBEDDING_ALLOW_DOWNLOAD` | `false` (the build command downloads the model) |
| `EMBEDDING_THREADS` | `1` |
| `RESUME_STORAGE_BACKEND` | `database` |
| `PASSWORD_HASH_WAIT_SECONDS` | `20` |
| `CLIENT_IP_HEADER` | `CF-Connecting-IP` |
| `TRUSTED_PROXY_HOPS` | `1` |

Render's disk is wiped on every restart and deploy, so resume files are kept in Neon, in the `resume_files` table, rather than on disk. Deleting a resume deletes its file in the same transaction.

Render runs behind Cloudflare, and its own proxies add a varying number of Cloudflare addresses to `X-Forwarded-For`, so the client's address has to come from `CF-Connecting-IP`. Cloudflare refuses requests that bring their own. Without that setting the rate limits count per Cloudflare address, not per person.

**Frontend: a Render static site**, with root directory `frontend`:

- Build command: `npm ci && npm run build`; publish directory `dist`
- Settings: `NODE_VERSION=24` and `VITE_API_BASE_URL` set to the API's address
- A rewrite from `/*` to `/index.html`, so reloading a page like `/matches/…` works
- Headers on `/*`: `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self' <API address>; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`, plus `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` and `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- A header on `/assets/*`: `Cache-Control: public, max-age=31536000, immutable`. The file names there change with every build. Don't add a `Cache-Control` header on `/*` as well: it overrides this one.

Render adds its own HSTS header, and header changes only take effect after the next deploy. Then check both from outside:

```sh
python backend/tools/check_deployment.py https://<site>.onrender.com --api-url https://<api>.onrender.com
```

**Limits.**
- The free API sleeps after 15 minutes without requests. The next request wakes it, which takes about a minute; the site itself loads at once.
- Resume files count towards Neon's free storage (0.5 GB a project when this was written). Resumes are at most 5 MB and usually a few hundred KB, which is plenty for a demo. A site with many users would want object storage instead.
- The instance has 512 MB of memory. One matching run peaks at about 300 MB. Every sign-in needs about 64 MB for password hashing, so only two are hashed at once (`PASSWORD_HASH_CONCURRENCY`): on the development machine, 8 sign-ins at the same moment peaked at 570 MB without that cap and 185 MB with it, and took no longer.
- Rate-limit counters live in memory and start again after every restart.
