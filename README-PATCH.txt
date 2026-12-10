ProofPath AI: "Professional upgrade" patch
Developed and integrated in India by Abhinn

Copy the folders in this zip over your project (replace when asked). Works best if you already applied the earlier patches; if not, use the full proofpath-ai.zip instead.

NEW: backend/app/api/report.py, backend/app/documents/report.py, frontend/src/config.ts,
     frontend/public/{manifest.webmanifest, sw.js, icon-192.png, icon-512.png}, SETUP-GUIDE.md
UPDATED: backend/app/{main.py, core/mailer.py, api/account.py, api/dashboard_admin.py},
     frontend/index.html, frontend/src/{App.tsx, main.tsx, components/Layout.tsx, pages/Core.tsx, pages/Public.tsx, styles/app.css}

Then: git add . && git commit -m "Professional upgrade" && git push
After deploying, follow SETUP-GUIDE.md (contact email, SMTP, etc.).
