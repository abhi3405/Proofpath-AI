# Deployment

## Frontend (Vercel)
Root `frontend`, build `npm run build`, output `dist`. Set `VITE_API_URL=https://YOUR-API/api`. `vercel.json` handles SPA routing.

## Backend (Render or any Docker host)
Use the root `Dockerfile` (includes LibreOffice). `render.yaml` is provided. Needs a persistent disk for `STORAGE_DIR`, PostgreSQL (`DATABASE_URL`), and env vars from `.env.example`. Set `APP_ENV=production`, `SECRET_KEY`, `JWT_SECRET_KEY`, `FRONTEND_URL` (exact Vercel URL, for CORS). Run `alembic revision --autogenerate -m init && alembic upgrade head` once.
Conversions currently run as in-process background tasks; for heavy load move them to a separate worker service using the same image.

## AI
Set `AI_PROVIDER` (openai|anthropic|gemini), the matching key, optional `AI_MODEL`. Keys belong to you; a Claude chat does not give your site API access.

## Razorpay
Dashboard → API keys (test mode first). Set `ENABLE_RAZORPAY=true`, `RAZORPAY_KEY_ID/SECRET`. Webhook URL: `https://YOUR-API/api/payments/razorpay/webhook`, events `payment.captured`, `payment.failed`; copy the secret to `RAZORPAY_WEBHOOK_SECRET`.

## Stripe
Availability depends on your account/country. Set `ENABLE_STRIPE=true`, `STRIPE_SECRET_KEY`. Webhook endpoint `https://YOUR-API/api/payments/stripe/webhook` with `checkout.session.completed`, `checkout.session.expired`; copy signing secret to `STRIPE_WEBHOOK_SECRET`. Test locally with `stripe listen --forward-to localhost:8000/api/payments/stripe/webhook`.

## Troubleshooting
- Blank UI / network errors: backend not running on 8000 or wrong `VITE_API_URL`.
- CORS error: `FRONTEND_URL` must match the browser origin.
- "LibreOffice not installed": use Docker or install LibreOffice and ensure `soffice` is on PATH.
- Windows `python` not found: reinstall Python with "Add to PATH".
