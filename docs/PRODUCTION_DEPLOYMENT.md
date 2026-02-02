# PP ERP — Production Deployment

This document describes how to run PP ERP in a **production-ready** configuration.

---

## 1. Backend (FastAPI)

### 1.1 Environment variables

Create `backend/.env` from `backend/.env.example` and set:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string (e.g. Supabase). Use `postgresql+asyncpg://...`; encode `@` in password as `%40`. |
| `SECRET_KEY` | Yes | Long random string (min 32 chars) for JWT/signing. Generate with `openssl rand -hex 32`. |
| `CORS_ORIGINS` | Yes (prod) | Comma-separated frontend origins, e.g. `https://app.example.com`. Empty + DEBUG=true allows `*`. |
| `ENVIRONMENT` | Recommended | `production` for production. |
| `DEBUG` | Yes (prod) | Set to `false` in production. When true, exposes `/docs` and allows all CORS origins. |
| `LOG_LEVEL` | Optional | `INFO` (default) or `WARNING`, `ERROR`, `DEBUG`. |

**Production checklist:**

- `DEBUG=false`
- `ENVIRONMENT=production`
- `SECRET_KEY` = unique, long random value
- `CORS_ORIGINS` = your frontend URL(s), e.g. `https://your-domain.com`
- `DATABASE_URL` = production PostgreSQL (Supabase, RDS, etc.)

### 1.2 Run with Uvicorn (production)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

- `--workers 4`: multiple worker processes (adjust to CPU).
- For HTTPS, put Uvicorn behind a reverse proxy (Nginx, Caddy, or cloud load balancer) that terminates TLS.

### 1.3 Security

- **HTTPS**: Serve the API over HTTPS only. Use a reverse proxy or platform (e.g. Railway, Render) that provides TLS.
- **CORS**: Never use `*` in production. Set `CORS_ORIGINS` to your frontend origin(s).
- **Secrets**: Never commit `.env`. Rotate `SECRET_KEY` and DB credentials if exposed.
- **Headers**: The app adds `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`.

### 1.4 Health check

- **GET /health** — Returns `{"status":"ok","service":"PP ERP","environment":"...","db":"connected"|"disconnected"}`.
- Use this endpoint for load balancer / orchestrator health checks.

---

## 2. Frontend (Next.js)

### 2.1 Environment variables

Create `frontend/.env.local` (or set in your hosting platform):

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Yes (prod) | Backend API URL, e.g. `https://api.example.com`. Default `http://localhost:8000` for dev. |

**Production:** Set `NEXT_PUBLIC_API_URL` to your deployed backend URL (HTTPS). The app logs a console warning if it’s still `localhost` in production.

### 2.2 Build and run

```bash
cd frontend
npm ci
npm run build
npm run start
```

- `npm run start` serves the built app (default port 3000).
- Use a process manager (e.g. PM2) or platform (Vercel, Railway) for long-running processes.

### 2.3 Security

- **Headers**: Next.js config adds `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`.
- **poweredByHeader**: Set to `false` (no `X-Powered-By`).

---

## 3. Database

- Run migrations (Alembic) or apply `backend/supabase_schema.sql` to your PostgreSQL instance.
- Ensure the DB is reachable from the backend (network/firewall).
- Use connection pooling (e.g. Supabase pooler) if you run multiple workers.

---

## 4. Quick production checklist

**Backend**

- [ ] `DEBUG=false`
- [ ] `ENVIRONMENT=production`
- [ ] `SECRET_KEY` set and secure
- [ ] `CORS_ORIGINS` set to frontend URL(s)
- [ ] `DATABASE_URL` points to production DB
- [ ] API served over HTTPS (reverse proxy or platform)
- [ ] Health check configured on `/health`

**Frontend**

- [ ] `NEXT_PUBLIC_API_URL` set to production API URL (HTTPS)
- [ ] `npm run build` and `npm run start` (or platform build)
- [ ] Frontend served over HTTPS

**General**

- [ ] No secrets in repo or client bundle
- [ ] Logs and errors monitored (optional: Sentry, etc.)
