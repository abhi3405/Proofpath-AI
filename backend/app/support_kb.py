"""Knowledge base for the Help chatbot. Edit freely: the bot answers ONLY from this text."""
from .core.config import settings

def faq() -> list[tuple[str, str]]:
    c = settings.COST
    return [
 ("Is ProofPath Studio free? Do documents use credits?", "Yes. ProofPath Studio (documents, presentations, spreadsheets, PDF tools, Merge & Compress, converter, templates) is always free: no credits, no watermark. Only AI features use credits."),
 ("How do AI credits work? How many credits does each feature cost?", f"Each new account gets {settings.FREE_SIGNUP_CREDITS} free credits. Costs: resume analysis {c['resume_analysis']}, resume AI review {c['resume_ai_review']}, job match {c['job_match']}, GitHub analysis {c['github_analysis']}, AI interview answer {c['interview_ai_answer']}, AI interview questions {c['interview_ai_generate']}, assistant message {c['assistant_message']}. Credits are only deducted after the work succeeds, and they do not expire. See My AI Credits for your ledger."),
 ("Payment unavailable, Razorpay error, cannot pay, payment failed", "If you see 'Payments are temporarily unavailable', the payment gateway is still being activated by the site owner. Nothing was charged. Please try again later. If money left your account but credits are missing, wait a minute, check Payment History, and contact the site owner with the payment ID."),
 ("I paid but credits are not added", "Credits are added only after the server verifies the payment, usually within seconds. Refresh My AI Credits and Payment History. If the payment shows paid but credits are missing, or it stays pending, contact the site owner with your payment ID."),
 ("Pricing plans and credit packs, what can I buy", "Credit packs are one-time purchases: 300 credits for 19 rupees, 520 for 36, 700 for 45 and 1200 for 149. Prices are set by the site owner and can change. See Pricing & Plans."),
 ("The website is slow or took a long time to load the first time", "The server may sleep after inactivity, so the first request can take up to a minute. After it wakes up, it is fast again."),
 ("How do I upload a resume? What file types work? Scanned resume", "Resume Intelligence accepts PDF, DOCX or TXT up to 25 MB. Scanned image-only PDFs cannot be read because OCR is not included; export a text-based PDF or use DOCX."),
 ("What does the resume score mean? Will it guarantee a job or ATS selection?", "The score adds up named criteria (contact details, education, skills, projects, experience, formatting) and shows the reason for each. It does not predict ATS ranking, shortlisting or hiring."),
 ("GitHub analyzer, private repository, OAuth", "The GitHub Analyzer works with public repositories using the GitHub API. Private repositories and GitHub OAuth login are not supported yet. If you see a rate limit message, try again later."),
 ("Job matcher, live job listings, where are jobs", "Paste a job description or choose a role template and the matcher compares it with your resume. Live job listings are not provided."),
 ("Mock interview, how is my answer scored, voice", "Interviews are text-based. Without AI, answers are scored by a transparent keyword rubric. With the AI option, an AI model evaluates them using credits. Voice and facial analysis are not offered."),
 ("AI assistant not configured, AI provider error", "AI features need the site owner to configure an AI provider. If you see 'not configured', the owner must add it. Rule-based features and Studio still work."),
 ("File converter not working, conversion not supported, PDF to Word", "The Converter lists only supported conversions. Office-to-Office conversions need LibreOffice on the server. PDF to Word/Excel/PowerPoint is not supported. Conversions can change layout, so always check the result."),
 ("Merge and compress PDF or DOCX, file too large", "Use Studio > Merge & Compress. Merge 2 to 20 files and compress PDF or DOCX at low, medium or high levels. Files up to 25 MB. Compression lowers image quality; text-only files may barely shrink."),
 ("Forgot password, reset password, verification email not received", "Use Forgot password on the login page. If no email arrives, the site's email service may not be configured yet. Contact the site owner."),
 ("Delete my account, export my data, privacy", "Go to Settings. You can download your data as JSON or permanently delete your account and all data."),
 ("How do I contact support? Who built this?", "Use the Contact page or the site owner's email. ProofPath AI was developed and integrated in India by Abhinn."),
    ]

def kb_text() -> str:
    return "\n".join(f"Q: {q}\nA: {a}" for q, a in faq())
