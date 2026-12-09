"""Explainable resume scoring. Every point comes from a named criterion; nothing guarantees ATS selection or a job."""
import re
from .skills import extract_skills

SECTIONS = {
 "summary": r"\b(summary|objective|profile|about me)\b",
 "education": r"\b(education|academic|qualification)\b",
 "skills": r"\b(skills|technical skills|technologies|competencies)\b",
 "projects": r"\b(projects?|academic projects?)\b",
 "experience": r"\b(experience|internships?|employment|work history)\b",
 "certifications": r"\b(certifications?|courses|licenses?)\b",
}
ACTION_VERBS = "built developed designed implemented led created improved reduced increased deployed optimized automated analyzed trained engineered launched managed".split()

def analyze_resume(text: str) -> dict:
    low = text.lower(); lines = [l.strip() for l in text.splitlines() if l.strip()]
    present = {k: bool(re.search(r"(?m)^\s*" + p.strip(r"\b") .replace("(", "(?:") + r"\s*:?\s*$", low) or re.search(p, low)) for k, p in SECTIONS.items()}
    email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)); phone = bool(re.search(r"(\+?\d[\d\s-]{8,}\d)", text))
    links = bool(re.search(r"(github\.com|linkedin\.com)", low))
    skills = extract_skills(text); n_skills = sum(len(v) for v in skills.values())
    bullets = [l for l in lines if re.match(r"^[-•*▪●]\s*\S", l)]
    verb_bullets = [b for b in bullets if re.match(r"^[-•*▪●]\s*(" + "|".join(ACTION_VERBS) + r")", b.lower())]
    quant = [b for b in bullets if re.search(r"\d+\s*(%|x|\+|k|ms|users|rows|projects|models)?", b)]
    words = len(text.split())
    crit = []
    def add(name, got, mx, why): crit.append({"criterion": name, "points": round(got, 1), "max": mx, "reason": why})
    add("Contact details", (5 if email else 0) + (5 if phone else 0) + (5 if links else 0), 15, f"email {'found' if email else 'missing'}, phone {'found' if phone else 'missing'}, GitHub/LinkedIn link {'found' if links else 'missing'}")
    add("Summary section", 5 if present["summary"] else 0, 5, "summary/objective heading " + ("found" if present["summary"] else "not found"))
    add("Education", 15 if present["education"] else 0, 15, "education section " + ("found" if present["education"] else "not found"))
    add("Skills", min(20, (8 if present["skills"] else 0) + min(12, n_skills * 1.2)), 20, f"{n_skills} recognised skills across {len(skills)} categories (taxonomy match)")
    add("Projects", (8 if present["projects"] else 0) + (12 if len(quant) >= 2 and present["projects"] else 6 if present["projects"] else 0), 20, "projects section + quantified bullets (" + str(len(quant)) + " bullets with numbers)")
    add("Experience", (8 if present["experience"] else 0) + min(7, len(verb_bullets) * 1.4), 15, f"experience section {'found' if present['experience'] else 'not found'}; {len(verb_bullets)} bullets start with action verbs")
    fmt = (5 if 250 <= words <= 900 else 2 if words > 0 else 0) + (5 if len(bullets) >= 5 else 2 if bullets else 0)
    add("Length and formatting", fmt, 10, f"{words} words, {len(bullets)} bullet lines (ideal ~250-900 words)")
    score = int(round(sum(c["points"] for c in crit)))
    strong, weak, improve = [], [], []
    for c in crit:
        (strong if c["points"] >= .8 * c["max"] else weak if c["points"] < .5 * c["max"] else []).append(f"{c['criterion']}: {c['reason']}")
    missing = [k for k, v in present.items() if not v]
    if missing: improve.append("Add missing sections: " + ", ".join(missing))
    if not email or not phone: improve.append("Add a professional email and phone number at the top")
    if not links: improve.append("Add GitHub and LinkedIn links so recruiters can verify your work")
    if len(quant) < 3: improve.append("Quantify results in bullets (for example: reduced inference time by 30%)")
    if len(verb_bullets) < 3: improve.append("Start bullets with strong action verbs (built, deployed, optimized)")
    if n_skills < 8: improve.append("List more specific tools and technologies you have actually used")
    return {"score": score, "criteria": crit, "skills": skills, "sections_present": present, "missing_sections": missing,
            "strong_points": strong, "weak_points": weak, "improvements": improve, "word_count": words,
            "disclaimer": "This score reflects the listed criteria only. It does not predict ATS ranking, shortlisting or hiring."}
