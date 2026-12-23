# Deploying SkillBridge

This guide sets up SkillBridge on one Linux server as a **demo deployment**. Candidates can register, upload a resume, review and confirm their profile, and match it against the **20 sample job listings**. Each listing is flagged `is_sample`, and the API reports that flag.

Read it once from start to finish before starting.

## 1. Choose the environment

`APP_ENV` decides two things:

| `APP_ENV` | Startup safety checks | Sample job listings |
|---|---|---|
| `development`, `test` | only that `APP_ENV` and `LOG_LEVEL` are known values | shown; `seed` loads them |
| **`staging`** (this guide) | **all of them** (section 4) | **shown; `seed` loads them** |
| `production` | all of them | hidden everywhere, matching included; `seed` refuses to run |

There is no way to load real job listings yet. Under `production` the catalogue is empty, so every matching run returns no results. Use `staging` until a real job source exists.

## 2. What you need

- **A Linux x86_64 server.** The lock file pins the CPU-only PyTorch build for Linux; there is no GPU code.
- **Python 3.14.** The tested version is in `backend/.python-version`.
- **PostgreSQL**, version 18 in development; on the same server or managed.
- **A domain name and a TLS certificate.**
- **A reverse proxy:** nginx or Caddy.
- **Node.js** for building the frontend: 24 in development. It's needed only at build time, on any machine.
- **Memory.** Each API worker loads its own copy of the embedding model. Measure one worker's memory after its first matching run, then choose the worker count from that.
- **Disk space:**
  - about 90 MB for the model weights;
  - a few GB for the Python packages;
  - room for uploaded resumes, at up to 5 MB each.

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

Put the repository in `/opt/skillbridge/app`, then install the backend from the **lock file**, not from `requirements.txt`:

```sh
cd /opt/skillbridge/app/backend
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.lock
```

The lock file pins every package at the version the tests ran with. It also points pip at PyTorch's CPU index, so the server gets `torch==…+cpu` and not the CUDA build, which adds gigabytes of `nvidia-*` packages. One package can't be pinned from the Windows development machine: `uvloop`, which is Linux-only. pip installs a current version of it.

### Database

Create a role and a database for the app. Don't use a superuser, and don't give the role `CREATEDB`:

```sql
CREATE ROLE skillbridge LOGIN PASSWORD '<a long random password>';
CREATE DATABASE skillbridge_db OWNER skillbridge;
```

**Never run the test suite against this database.** The tests use whatever `DATABASE_URL` is set to.

## 4. Settings

Settings are environment variables. Keep them in one file that only root can read, for example `/etc/skillbridge/backend.env` with permissions `600 root:root`. systemd reads it and passes the values to the app. Don't put a `.env` file in the code folder on the server, and never commit one.

| Setting | Value for this deployment | Notes |
|---|---|---|
| `APP_ENV` | `staging` | See section 1. Unknown values stop the app. |
| `SECRET_KEY` | 64+ random characters | Generate with `python3 -c "import secrets; print(secrets.token_urlsafe(64))"`. Under 32 characters stops the app. Changing it signs everyone out. |
| `DATABASE_URL` | `postgresql+psycopg://skillbridge:<password>@localhost:5432/skillbridge_db` | URL-encode special characters in the password. Database on another machine: add `?sslmode=require`. Not set stops the app. |
| `CORS_ORIGINS` | `https://<your domain>` | The site's own `https://` origin. `*`, `http://` or localhost stops the app. |
| `EMBEDDING_ALLOW_DOWNLOAD` | `false` | `true` stops the app. Download the model in section 5. |
| `RESUME_STORAGE_DIR` | `/var/lib/skillbridge/resumes` | Outside the code folder, and never served by the web server. |
| `EMBEDDING_CACHE_DIR` | `/var/lib/skillbridge/models` | |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | There is no refresh token, so users sign in again after this long. |
| `RESUME_MAX_SIZE_MB` | `5` | Keep the proxy's body limit (section 7) slightly above this. |

`backend/.env.example` lists every setting with comments.

When a check fails, the app refuses to start and lists every problem. The message never contains `SECRET_KEY` or the database password.

## 5. Before the first start

Run these from `/opt/skillbridge/app/backend` as the `skillbridge` user, with the settings file loaded:

```sh
.venv/bin/python -m alembic upgrade head                 # create or upgrade the tables
.venv/bin/python -m app.modules.ai.embeddings.download   # fetch the pinned model once (~90 MB)
.venv/bin/python -m app.modules.jobs.seed                # load the 20 sample jobs (safe to repeat)
```

The download command always fetches the model, even when `EMBEDDING_ALLOW_DOWNLOAD=false`; that is its purpose. After it runs, the API never needs internet access.

## 6. Running the API

Every start runs three steps, in this order:

1. `python -m alembic upgrade head`: applies any new migrations.
2. `python -m app.recovery`: a restart stops any resume being read and any matching run in progress. This command marks them failed, with a message telling the candidate what to do. It must run **only while no API process is running**, because while the API runs those states mean work in progress. Running it before the API starts guarantees that.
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

- **Workers:** choose the count from memory (section 2). Every worker loads the model separately.
- **Background work:** resume reading runs as a background task inside the worker that received the upload. Matching runs inside the request.
- **Slow first match:** the first match on each worker loads PyTorch and the model, which took about 40 seconds on the development machine. Later runs take a few seconds. Make one matching run after each deploy, or set the proxy timeout above (section 7) to allow for it.
- **Logs** go to the journal: timestamp, level, module, message. They never include resume text.

## 7. Reverse proxy and frontend

The proxy handles HTTPS and the protections the app doesn't have yet, and serves the frontend. Serve the frontend and the API from the **same domain**, with the API under `/api/`.

Build the frontend with the site's own address. It is public: never put secrets in it.

```sh
cd frontend
npm ci
VITE_API_BASE_URL=https://<your domain> npm run build     # output: frontend/dist/
```

Copy `frontend/dist/` to the server, for example to `/var/www/skillbridge`.

The proxy **must** do these four things:

1. **HTTPS only:** redirect HTTP to HTTPS. Sign-in tokens and passwords must never travel unencrypted.
2. **Limit the request body to about 6 MB.** The app checks the 5 MB limit only after the whole upload has been received.
3. **Rate-limit** `POST /api/v1/auth/login`, `POST /api/v1/auth/register`, `POST /api/v1/resumes` and `POST /api/v1/matches`. Each sign-in attempt costs about 64 MB of memory for password hashing, and each match costs seconds of CPU.
4. **Never serve** `RESUME_STORAGE_DIR` or the code folder.

An example nginx server block. Adjust it, and test it with `nginx -t`:

```nginx
limit_req_zone $binary_remote_addr zone=sb_auth:10m  rate=10r/m;
limit_req_zone $binary_remote_addr zone=sb_heavy:10m rate=6r/m;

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

The API docs at `/docs` and `/openapi.json` are not under `/api/`, so this configuration doesn't expose them.

## 8. Checking it works

On the server:

```sh
curl -s http://127.0.0.1:8000/health      # {"status":"ok"}: the process is running
curl -s http://127.0.0.1:8000/health/db   # {"status":"ok","database":"connected"}; 503 if not
```

Then, in a browser on `https://<your domain>`, go through the whole journey with a made-up candidate:

1. Register.
2. Upload a resume.
3. Wait for it to be read.
4. Confirm the profile.
5. Run matching. Expect 20 results, all sample jobs.

## 9. Backups

Back up **the database and the resume folder together**, from the same point in time. Each resume row refers to a file in the folder, so restoring one without the other breaks them. For example, every night:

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

- **One server.** Resumes live on its local disk, and every worker keeps its own model.
- **Sessions:** no sign-out on the server side and no refresh tokens. A token stays valid until it expires (30 minutes).
- **Resume reading** runs inside the API process.
- **Orphaned files:** deleting a resume in the app removes its file too. There's no account-deletion endpoint yet, and removing a user or resume directly in the database leaves the files behind.
- **Licence:** PyMuPDF (PDF reading) is AGPL-3.0. Running SkillBridge as a public web service obliges you to offer its users the source code.
