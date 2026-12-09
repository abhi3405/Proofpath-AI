"""Rule-based + TF-IDF-style text analysis. No trained model is claimed: taxonomy matching and cosine similarity (documented in README)."""
import re, math, collections

TAXONOMY = {
 "Programming": ["python","java","c++","c","javascript","typescript","go","rust","kotlin","bash","r","matlab"],
 "AI and ML": ["machine learning","deep learning","nlp","computer vision","scikit-learn","pytorch","tensorflow","keras","transformers","llm","rag","xgboost","opencv","reinforcement learning"],
 "Data science": ["pandas","numpy","matplotlib","seaborn","statistics","data analysis","tableau","power bi","jupyter","spark"],
 "Databases": ["sql","mysql","postgresql","mongodb","redis","sqlite","dbms","oracle","pgvector","elasticsearch"],
 "Web development": ["react","node.js","django","flask","fastapi","html","css","tailwind","rest api","express","next.js","vue","angular","graphql"],
 "Cloud computing": ["aws","azure","gcp","docker","kubernetes","terraform","ci/cd","linux","serverless"],
 "Cybersecurity": ["cybersecurity","owasp","cryptography","penetration testing","network security","authentication","oauth","jwt"],
 "Software engineering": ["git","github","data structures","algorithms","oop","design patterns","unit testing","pytest","agile","system design","microservices"],
 "Communication and professional skills": ["communication","leadership","teamwork","problem solving","presentation","time management","mentoring"],
}
SKILL_TO_CAT = {s: c for c, ss in TAXONOMY.items() for s in ss}
_SHORT = {"c", "r", "go"}

def _find(text: str, skill: str) -> bool:
    pat = r"(?<![A-Za-z0-9+#])" + re.escape(skill) + r"(?![A-Za-z0-9+#])"
    if skill in _SHORT: return bool(re.search(pat, text)) and bool(re.search(r"\b(languages?|skills?|programming|proficient|experience)\b", text, re.I)) and re.search(pat.replace("(?<![A-Za-z0-9+#])", r"(?<![A-Za-z0-9+#])"), text) is not None
    return bool(re.search(pat, text, re.I))

def extract_skills(text: str) -> dict[str, list[str]]:
    found = collections.defaultdict(list)
    for skill, cat in SKILL_TO_CAT.items():
        if _find(text, skill): found[cat].append(skill)
    return dict(found)

def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z][a-z0-9+#.]{1,}", text.lower()) if t not in STOP]

STOP = set("the and for with that this from your you are our will have has can able not but all any use using used into over per via etc their they them its was were been being who what when where which while than then also more most other some such only own same too very".split())

def cosine(a: str, b: str) -> float:
    ca, cb = collections.Counter(tokens(a)), collections.Counter(tokens(b))
    if not ca or not cb: return 0.0
    dot = sum(ca[t] * cb[t] for t in ca.keys() & cb.keys())
    na = math.sqrt(sum(v * v for v in ca.values())); nb = math.sqrt(sum(v * v for v in cb.values()))
    return dot / (na * nb) if na and nb else 0.0

def chunk(text: str, size=600) -> list[str]:
    parts, cur = [], ""
    for para in re.split(r"\n{1,}", text):
        if len(cur) + len(para) > size and cur: parts.append(cur); cur = ""
        cur += para + "\n"
    if cur.strip(): parts.append(cur)
    return parts

def top_chunks(query: str, docs: list[tuple[str, str]], k=4) -> list[tuple[str, str]]:
    scored = [(cosine(query, c), src, c) for src, t in docs for c in chunk(t)]
    scored.sort(reverse=True); return [(s, c) for sc, s, c in scored[:k] if sc > 0]
