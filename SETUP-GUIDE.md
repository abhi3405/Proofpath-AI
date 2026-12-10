# Go-live checklist (things only you can do)
Developed and integrated in India by Abhinn

## 1. Contact details on the legal pages (required for Razorpay review)
Vercel > your project > Settings > Environment Variables > add (type: Config, not Secret):
- `VITE_CONTACT_EMAIL`  your support email
- `VITE_CONTACT_PHONE`  optional
- `VITE_BUSINESS_ADDRESS`  optional
- `VITE_BUSINESS_NAME`  optional (defaults to "ProofPath AI")
Then Deployments > Redeploy. Open /contact, /privacy, /terms, /refund and read each page. The Refund policy contains example terms (7-day refund window, 7 working days); change them in `frontend/src/pages/Public.tsx` if your policy differs. Have a legal professional review the pages before you take real payments.

## 2. Real email (verification and password reset)
Without SMTP, emails only appear in Render's logs. Create an account with any email-sending service that offers SMTP, then in Render > Environment add:
`SMTP_HOST`, `SMTP_PORT` (usually 587), `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` (an address your provider allows). Save and wait for Live. Then register a test user and check that the email arrives. Check your provider's current free limits.

## 3. Replace the database password
Your old database URL appeared in screenshots. Render > New > Postgres (same region), copy its Internal Database URL, paste it into `DATABASE_URL` on the web service, redeploy, then delete the old database. (Existing users and documents on the old database are not copied; do this before real users arrive.)

## 4. Keep the free server awake (optional)
Use a free uptime monitor to request `https://YOUR-API.onrender.com/api/health` every few minutes. Check Render's terms for your plan.

## 5. Razorpay live payments
Test Mode: ask Razorpay support to turn off the IP whitelist (or allow your host). Live Mode: submit your website under Website/app details, wait for approval, generate live keys, set `PAYMENT_ENVIRONMENT=live` and the live keys in Render, and add the webhook URL `https://YOUR-API.onrender.com/api/payments/razorpay/webhook` (events payment.captured, payment.failed) with `RAZORPAY_WEBHOOK_SECRET`.

## 6. Optional
Custom domain (Vercel > Domains; then update `FRONTEND_URL` in Render), error monitoring (for example Sentry's free tier), and installing the site as an app (open it in Chrome/Edge on a phone or PC and choose Install).
