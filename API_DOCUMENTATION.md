# API
Interactive docs: `http://localhost:8000/docs`. All routes are under `/api`; send `Authorization: Bearer <access_token>`.
Groups: `/auth/*`, `/users/me`, `/dashboard`, `/career/analytics`, `/resumes`, `/github/analyze`, `/jobs/*`, `/interviews/*`, `/skills`, `/assistant/chat`, `/documents/*` (free), `/pdf/*` (free), `/conversions/*` (free), `/credits`, `/credits/plans`, `/payments/*`, `/subscriptions/me`, `/admin/*`, `/health`.
Errors: `{"detail": "message"}`. 402 = not enough credits, 503 = provider not configured, 429 = rate limited.
