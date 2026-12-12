"""Central configuration. Everything comes from environment variables (.env supported)."""
import os, secrets, logging
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("proofpath")

def env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()

def flag(key: str, default: bool = False) -> bool:
    return env(key, "true" if default else "false").lower() in ("1", "true", "yes", "on")

class Settings:
    APP_NAME = "ProofPath AI"
    TAGLINE = "Your Skills. Your Evidence. Your Future."
    CREDIT_LINE = "Developed and integrated in India by Abhinn"
    ENV = env("APP_ENV", "development")
    DATABASE_URL = env("DATABASE_URL", "sqlite:///./proofpath.db")
    REDIS_URL = env("REDIS_URL")
    FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5173")
    BACKEND_URL = env("BACKEND_URL", "http://localhost:8000")
    ADMIN_EMAIL = env("ADMIN_EMAIL").lower()  # the account registered with this email becomes admin
    STORAGE_DIR = env("STORAGE_DIR", "./storage")
    MAX_UPLOAD_MB = int(env("MAX_UPLOAD_MB", "25"))
    MAX_PDF_PAGES = int(env("MAX_PDF_PAGES", "500"))
    ACCESS_MINUTES = int(env("ACCESS_TOKEN_MINUTES", "30"))
    REFRESH_DAYS = int(env("REFRESH_TOKEN_DAYS", "14"))
    # AI
    AI_PROVIDER = env("AI_PROVIDER").lower()  # openai | anthropic | gemini | "" (disabled)
    AI_MODEL = env("AI_MODEL")
    OPENAI_API_KEY = env("OPENAI_API_KEY")
    OPENAI_BASE_URL = env("OPENAI_BASE_URL", "https://api.openai.com/v1")
    ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
    GEMINI_API_KEY = env("GEMINI_API_KEY")
    AI_TIMEOUT = float(env("AI_TIMEOUT_SECONDS", "45"))
    GITHUB_TOKEN = env("GITHUB_TOKEN")  # optional, raises API rate limit
    # Payments
    PAYMENT_ENVIRONMENT = env("PAYMENT_ENVIRONMENT", "test")
    ENABLE_RAZORPAY = flag("ENABLE_RAZORPAY")
    RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID")
    RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET")
    RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET")
    ENABLE_STRIPE = flag("ENABLE_STRIPE")
    STRIPE_SECRET_KEY = env("STRIPE_SECRET_KEY")
    STRIPE_PUBLISHABLE_KEY = env("STRIPE_PUBLISHABLE_KEY")
    STRIPE_WEBHOOK_SECRET = env("STRIPE_WEBHOOK_SECRET")
    # SMTP (optional; otherwise links are printed to the server log in development)
    BREVO_API_KEY = env("BREVO_API_KEY")   # email over HTTPS (works on Render free). SMTP_FROM must be a sender verified in Brevo
    SMTP_HOST = env("SMTP_HOST"); SMTP_PORT = int(env("SMTP_PORT", "587"))
    SMTP_USER = env("SMTP_USER"); SMTP_PASSWORD = env("SMTP_PASSWORD"); SMTP_FROM = env("SMTP_FROM", "no-reply@proofpath.local")
    # Credit costs (AI features only. Studio is NEVER charged.)
    FREE_SIGNUP_CREDITS = int(env("FREE_SIGNUP_CREDITS", "30"))
    COST = {
        "resume_analysis": int(env("COST_RESUME_ANALYSIS", "3")),
        "resume_ai_review": int(env("COST_RESUME_AI_REVIEW", "5")),
        "job_match": int(env("COST_JOB_MATCH", "2")),
        "github_analysis": int(env("COST_GITHUB_ANALYSIS", "4")),
        "interview_ai_answer": int(env("COST_INTERVIEW_AI_ANSWER", "1")),
        "interview_ai_generate": int(env("COST_INTERVIEW_AI_GENERATE", "3")),
        "assistant_message": int(env("COST_ASSISTANT_MESSAGE", "1")),
        "ai_document": int(env("COST_AI_DOCUMENT", "8")),
    }
    # Readiness score weights (transparent, configurable)
    READINESS_WEIGHTS = {"resume": 35, "skills": 20, "interviews": 25, "projects": 20}

    SECRET_KEY = env("SECRET_KEY")
    JWT_SECRET_KEY = env("JWT_SECRET_KEY")

    def validate(self):
        if self.ENV == "production":
            missing = [k for k in ("SECRET_KEY", "JWT_SECRET_KEY", "DATABASE_URL") if not env(k)]
            if missing:
                raise RuntimeError(f"Missing required environment variables for production: {', '.join(missing)}")
        if not self.JWT_SECRET_KEY:
            self.JWT_SECRET_KEY = secrets.token_urlsafe(48)
            log.warning("JWT_SECRET_KEY not set: using a random key (sessions reset on restart). Set it in .env")
        if not self.SECRET_KEY:
            self.SECRET_KEY = secrets.token_urlsafe(48)

    @property
    def ai_configured(self) -> bool:
        p = self.AI_PROVIDER
        return bool((p == "openai" and self.OPENAI_API_KEY) or (p == "anthropic" and self.ANTHROPIC_API_KEY) or (p == "gemini" and self.GEMINI_API_KEY))

    @property
    def razorpay_ready(self): return self.ENABLE_RAZORPAY and bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)
    @property
    def stripe_ready(self): return self.ENABLE_STRIPE and bool(self.STRIPE_SECRET_KEY)

settings = Settings()
settings.validate()
