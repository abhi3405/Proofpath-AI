import re
from .skills import SKILL_TO_CAT, extract_skills, cosine

ROLES = {
 "Machine Learning Engineer": ["python","machine learning","pytorch","scikit-learn","pandas","numpy","sql","docker","git","statistics"],
 "Data Analyst": ["sql","python","pandas","excel","tableau","power bi","statistics","data analysis"],
 "Full-Stack Developer": ["javascript","react","node.js","html","css","sql","git","rest api","docker"],
 "Backend Developer (Python)": ["python","fastapi","django","postgresql","redis","docker","git","rest api","unit testing"],
 "AI/NLP Engineer": ["python","nlp","transformers","pytorch","llm","rag","docker","git"],
 "Software Engineer (General)": ["data structures","algorithms","oop","git","sql","system design","unit testing","python","java"],
}
HINT = "Study {s} fundamentals, then build one small project that uses {s} and publish it on GitHub with a README."

def match(resume_text: str, resume_skills: dict, jd_text: str) -> dict:
    jd_sk = extract_skills(jd_text)
    pref_zone = " ".join(s for s in re.split(r"[.\n]", jd_text) if re.search(r"preferred|nice to have|bonus|plus|good to have", s, re.I))
    preferred = {s for ss in extract_skills(pref_zone).values() for s in ss} if pref_zone else set()
    all_jd = {s for ss in jd_sk.values() for s in ss}
    required = all_jd - preferred
    have = {s for ss in resume_skills.values() for s in ss}
    mr, mp = required & have, preferred & have
    cov_req = len(mr) / len(required) if required else 0; cov_pref = len(mp) / len(preferred) if preferred else 0
    sim = cosine(resume_text, jd_text)
    if not all_jd: skill_part = 0.0
    else: skill_part = (2 * len(mr) + len(mp)) / (2 * len(required) + len(preferred))
    score = round(100 * (0.75 * skill_part + 0.25 * min(1, sim * 2)))
    missing = sorted(required - have) + sorted(preferred - have)
    yrs = re.findall(r"(\d+)\+?\s*(?:years|yrs)", jd_text, re.I)
    edu = re.findall(r"(b\.?tech|b\.?e\b|bachelor'?s?|master'?s?|m\.?tech|phd)", jd_text, re.I)
    return {"score": score,
        "breakdown": {"required_skill_coverage": round(cov_req * 100), "preferred_skill_coverage": round(cov_pref * 100), "text_similarity": round(sim * 100),
                      "formula": "75% weighted skill coverage (required x2, preferred x1) + 25% text similarity (cosine, capped)"},
        "matched": sorted(mr | mp), "missing": missing, "required": sorted(required), "preferred": sorted(preferred),
        "experience_mentioned": [f"{y}+ years" for y in yrs], "education_mentioned": sorted({e.lower() for e in edu}),
        "keywords_to_add": [m for m in missing if m in resume_text.lower() or True][:10],
        "roadmap": [{"key": f"learn:{m}", "skill": m, "category": SKILL_TO_CAT.get(m, "Other"), "task": HINT.format(s=m)} for m in missing[:10]],
        "interview_topics": sorted(required)[:8],
        "note": "Only skills in the built-in taxonomy are detected; unlisted skills are not counted."}
