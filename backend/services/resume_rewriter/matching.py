"""Deterministic requirement matching. Synonyms are for retrieval and scoring only."""

import re

ALIASES = {
    "go": ["golang"],
    "frontend": ["front-end", "front end"],
    "backend": ["back-end", "back end"],
    "ai": ["artificial intelligence", "ai-native"],
    "unit testing": ["unit tests"],
    "integration testing": ["integration tests"],
    "prompt engineering": [],
    "cloud computing": [],
    "cybersecurity": ["cyber security"],
    "spring boot": ["springboot"],
    "system design": [],
    "data modeling": ["data modelling"],
    "workflow": ["workflows"],
    "data analytics": [],
    "risk management": [],
    "financial analysis": [],
    "content marketing": [],
    "digital marketing": [],
    "ui/ux": ["ux/ui", "ui ux"],
    "ux": ["user experience"],
    "ui": ["user interface"],
    "seo": ["search engine optimization"],
    "crm": ["customer relationship management"],
    "hr": ["human resources"],
    "erp": ["enterprise resource planning"],
    "saas": ["software as a service"],
    "qa": ["quality assurance"],
    "kpi": ["kpis", "key performance indicators"],
    "roi": ["return on investment"],
    "b2b": ["business-to-business"],
    "rag": ["retrieval augmented generation", "retrieval-augmented generation"],
    "llm": ["large language models", "large language model", "llms"],
    "nlp": ["natural language processing"],
    "ml": ["machine learning"],
    "ci/cd": [
        "continuous integration and continuous delivery",
        "continuous integration and continuous deployment",
        "ci cd",
    ],
    "computer vision": [],
    "machine vision": [],
    "data engineering": [],
    "data structures": [],
    "distributed systems": [],
    "statistical analysis": [],
    "generative ai": ["genai", "generative artificial intelligence"],
    "object-oriented programming": ["oop", "object oriented programming"],
    "time series": ["time-series"],
    "natural language understanding": ["nlu"],
    "search engine marketing": ["sem"],
    "stakeholder management": [],
    "communication": ["communication skills"],
    "problem solving": ["problem-solving"],
    "version control": [],
    "customer support": [],
    "salesforce": [],
    "pytorch": ["py torch"],
    "tensorflow": ["tensor flow"],
    "microsoft office": ["ms office"],
    "dotnet": [".net"],
    "etl": ["extract transform load"],
    "docker": ["docker containers"],
    "vector search": [],
    "deep learning": [],
    "data analysis": [],
    "data science": [],
    "power bi": ["powerbi"],
    "customer service": [],
    "project management": [],
    "product management": [],
    "user research": [],
    "financial modeling": ["financial modelling"],
    "customer success": [],
    "a/b testing": ["ab testing"],
    "supply chain": [],
    "data visualization": ["data visualisation"],
    "aws": ["amazon web services"],
    "gcp": ["google cloud platform"],
    "postgresql": ["postgres"],
    "javascript": ["js"],
    "typescript": ["ts"],
    "react": ["reactjs", "react.js"],
    "node.js": ["nodejs", "node js"],
    "rest api": ["restful apis", "restful api", "rest apis"],
    "api": ["apis"],
    "kubernetes": ["k8s"],
    "scikit-learn": ["sklearn"],
    "excel": ["microsoft excel"],
    "dashboard": ["dashboards"],
    "pipeline": ["pipelines"],
    "embedding": ["embeddings"],
    "report": ["reports"],
    "database": ["databases"],
    "model": ["models"],
    "testing": ["tested", "tests"],
    "deployment": ["deployed", "deploy", "deploying"],
    "automation": ["automated", "automating", "automate"],
    "optimization": ["optimizing", "optimized", "optimisation", "optimised"],
    "analysis": ["analyzing", "analyzed", "analyse", "analyze"],
}
NAMES = {word: key for key, others in ALIASES.items() for word in (key, *others)}
PATTERN = re.compile(
    r"(?<![\w.])(?:"
    + "|".join(re.escape(w) for w in sorted(NAMES, key=len, reverse=True))
    + r")(?![\w+#-]|\.\w)"
)
IGNORE = {
    "a",
    "an",
    "the",
    "and",
    "of",
    "in",
    "on",
    "to",
    "at",
    "by",
    "we",
    "our",
    "with",
    "for",
    "from",
    "or",
    "as",
    "will",
    "are",
    "is",
    "you",
    "be",
    "have",
    "this",
    "that",
    "who",
    "into",
    "your",
    "about",
    "must",
    "can",
    "should",
    "required",
    "requirements",
    "qualifications",
    "strong",
    "experience",
    "ability",
    "skills",
    "including",
    "working",
    "using",
    "years",
    "year",
    "job",
    "role",
    "responsibilities",
    "knowledge",
    "looking",
    "ideal",
    "candidate",
    "team",
    "work",
    "good",
    "excellent",
    "preferred",
    "plus",
    "highly",
    "such",
    "need",
    "join",
    "us",
    "has",
    "building",
    "proven",
    "other",
    "related",
    "their",
    "them",
    "all",
    "they",
    "more",
    "also",
    "company",
    "employer",
    "opportunity",
    "hiring",
    "seeking",
    "we're",
    "new",
    "across",
    "within",
    "etc",
    "position",
    "description",
    "apply",
    "candidates",
    "employee",
    "employees",
    "people",
    "equal",
    "benefits",
    "pay",
    "salary",
    "remote",
    "hybrid",
    "location",
    "office",
    "based",
    "full",
    "time",
    "full-time",
    "part-time",
    "onsite",
    "day",
    "week",
    "per",
    "competitive",
    "compensation",
    "bonus",
    "equity",
    "insurance",
    "dental",
    "medical",
    "leave",
    "paid",
    "wellness",
    "vacation",
    "inclusive",
    "diversity",
    "color",
    "gender",
    "religion",
    "disability",
    "orientation",
    "identity",
    "veteran",
    "national",
    "origin",
    "race",
    "applicants",
    "e.g",
    "i.e",
    "like",
    "well",
    "proficiency",
    "proficient",
    "familiar",
    "familiarity",
    "passion",
    "practical",
    "hands-on",
    "environments",
    "environment",
    "independently",
    "minimum",
    "multiple",
    "collaborate",
    "collaborating",
    "cross-functional",
    "teams",
    "stakeholders",
    "capable",
    "responsible",
    "demonstrated",
    "understanding",
    "key",
    "hands",
    "deep",
    "expert",
    "expertise",
    "field",
    "degree",
    "bachelor",
    "master",
    "bachelors",
    "masters",
    "equivalent",
    "education",
    "relevant",
    "technical",
    "technologies",
    "tools",
    "applications",
    "application",
    "systems",
    "create",
    "creating",
    "build",
    "designing",
    "develop",
    "developing",
    "developed",
    "implement",
    "implementing",
    "maintain",
    "maintaining",
    "deliver",
    "delivering",
    "help",
    "use",
    "ensure",
    "support",
    "drive",
    "fast-paced",
    "high-quality",
    "scalable",
    "business",
    "solutions",
    "best",
    "practices",
    "latest",
    "cutting-edge",
    "real-world",
    "industry",
    "leading",
    "impact",
    "successful",
    "success",
    "duties",
    "essential",
    "being",
    "able",
    "any",
    "nice",
    "nice-to-have",
    "desired",
    "mandatory",
}
SKIP = re.compile(
    r"^(?:benefits|what we offer|compensation|about us|about the company|equal opportunity|why join|how to apply|salary|perks|location)\b",
    re.IGNORECASE,
)
SECTION = re.compile(
    r"^(?:required|must have|nice to have|skills|requirements|what you|responsibilities|qualifications|skills|preferred|must.have|the role|your role|about the role|experience|job description|what we.re looking for)\b",
    re.IGNORECASE,
)


WORD = re.compile(r"(?<!\w)\.?[\w]+(?:[.-]\w+)*(?:\+\+|#)?")


def tokens(text):
    words = []

    def add_plain(value):
        words.extend(
            w
            for w in WORD.findall(value)
            if w not in IGNORE
            and not w[0].isdigit()
            and (len(w) > 1 or w in {"c", "r"})
        )

    # Avoid treating ordinary uses of "go" as the programming language.
    text = re.sub(
        r"\bgo (?=to\b|live\b|beyond\b|from\b|through\b|into\b|ahead\b)",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = text.casefold()
    pos = 0
    for m in PATTERN.finditer(text):
        add_plain(text[pos : m.start()])
        words.append(NAMES[m[0]])
        pos = m.end()
    add_plain(text[pos:])
    return words


def requirements(jd):
    lines = []
    ignore = False
    for raw in jd.splitlines():
        line = raw.strip(" \t•*-")
        if not line:
            continue
        if SECTION.match(line):
            ignore = False
        if SKIP.match(line):
            ignore = len(line.split()) <= 5 and not line.endswith(".")
            continue
        if ignore:
            continue
        for part in re.split(r"[;•]+|(?<=\.)\s+", line):
            if tokens(part):
                lines.append(part.strip())
    return list(dict.fromkeys(lines))


# Explicit job sections outrank incidental wording. A fallback retains unfamiliar
# domains, including skills outside the curated vocabulary.
GROUPS = {
    "preferred": re.compile(
        r"^(?:preferred|nice[- ]to[- ]have|bonus|desirable|optional|additional qualifications|good to have)\b",
        re.IGNORECASE,
    ),
    "required": re.compile(
        r"^(?:required|requirements|essential|must[- ]have|minimum|qualifications|what you bring|what you need|skills|technical skills|who you are)\b",
        re.IGNORECASE,
    ),
    "responsibilities": re.compile(
        r"^(?:responsibilities|duties|what you.ll do|what you will do|your role|key responsibilities|day.to.day|the role)\b",
        re.IGNORECASE,
    ),
}
DOMAIN = set(ALIASES) | {
    "python",
    "java",
    "c",
    "c++",
    "c#",
    "go",
    "data",
    "rust",
    "ruby",
    "kotlin",
    "scala",
    "swift",
    "php",
    "sql",
    "nosql",
    "mysql",
    "mongodb",
    "redis",
    "fastapi",
    "django",
    "flask",
    "pytorch",
    "tensorflow",
    "huggingface",
    "langchain",
    "pandas",
    "numpy",
    "opencv",
    "docker",
    "terraform",
    "linux",
    "git",
    "github",
    "gitlab",
    "azure",
    "spark",
    "airflow",
    "kafka",
    "databricks",
    "tableau",
    "snowflake",
    "snowpark",
    "dbt",
    "warehouse",
    "analytics",
    "reporting",
    "modeling",
    "forecasting",
    "statistics",
    "figma",
    "sketch",
    "css",
    "html",
    "angular",
    "vue",
    "flutter",
    "android",
    "ios",
    "accessibility",
    "research",
    "prototyping",
    "marketing",
    "sales",
    "budgeting",
    "accounting",
    "audit",
    "auditing",
    "reconciliation",
    "procurement",
    "recruitment",
    "leadership",
    "communication",
    "negotiation",
    "mentoring",
    "logistics",
    "inventory",
    "payroll",
    "security",
    "networking",
    "agile",
    "scrum",
    "jira",
    "operations",
    "compliance",
    "finance",
    "classification",
    "regression",
    "retrieval",
    "transformers",
    "inference",
    "fine-tuning",
    "backend",
    "frontend",
    "microservices",
    "architecture",
    "debugging",
    "monitoring",
    "observability",
    "troubleshooting",
}
NOISE = {
    "what",
    "actually",
    "inside",
    "through",
    "not",
    "it",
    "looks",
    "how",
    "where",
    "when",
    "why",
    "here",
    "forward",
    "back",
    "which",
    "these",
    "those",
    "then",
    "than",
    "just",
    "into",
    "out",
    "become",
    "doing",
    "does",
    "would",
    "could",
    "there",
    "get",
    "make",
    "you'll",
    "our",
    "today",
    "everyday",
    "about",
    "along",
    "across",
    "whether",
    "while",
    "each",
    "every",
    "passionate",
    "passion",
    "excited",
    "driven",
    "hands-on",
    "levels",
    "level",
    "needs",
    "based",
    "including",
    "look",
    "take",
    "own",
    "ready",
    "background",
    "highly",
    "opportunity",
    "exciting",
    "day",
    "part",
    "various",
    "closely",
    "multiple",
    "global",
    "grow",
    "growth",
    "growing",
    "success",
    "dynamic",
    "environment",
    "seeking",
    "strong",
    "solid",
    "understanding",
    "professional",
    "directly",
    "responsible",
    "collaborate",
    "teams",
    "stakeholders",
    "bring",
    "re",
    "looking",
    "ll",
    "world",
    "best",
    "organization",
    "tackle",
    "real",
    "high",
    "deliver",
    "delivering",
    "innovative",
    "successful",
    "proficiency",
    "proficient",
    "familiarity",
    "familiar",
    "experienced",
    "exposure",
    "ability",
    "self",
    "demonstrated",
    "excellent",
    "verbal",
    "written",
    "oral",
    "practical",
    "field",
    "related",
    "fields",
    "proven",
    "working",
    "solving",
    "problems",
    "complex",
    "problem",
    "skills",
    "software",
    "engineer",
    "developer",
    "engineers",
    "engineering",
    "senior",
    "junior",
    "intern",
    "product",
    "products",
    "role",
    "technologies",
} - DOMAIN


def job_profile(jd, lines):
    group = "responsibilities"
    priorities = {"preferred": 1, "responsibilities": 2, "required": 3}
    candidates = {}
    counts = {}
    compact = set()
    allowed = set(lines)
    employers = {
        m.casefold()
        for m in re.findall(
            r"(?i:\bat|\bjoin|\babout|\bcompany:)\s+([A-Z][\w.-]*\w)", jd
        )
    } - DOMAIN
    for raw in jd.splitlines():
        raw = raw.strip(" \t\u2022*-")
        new = next(
            (name for name, pattern in GROUPS.items() if pattern.match(raw)), None
        )
        if new:
            group = new
        for line in requirements(raw):
            if line not in allowed:
                continue
            category = group
            if re.search(
                r"\b(preferred|a plus|nice to have|optional)\b", line, re.IGNORECASE
            ):
                category = "preferred"
            elif re.search(r"\b(must|required|mandatory)\b", line, re.IGNORECASE):
                category = "required"
            words = tokens(line)
            if len(words) <= 5:
                compact.update(words)
            for t in dict.fromkeys(words):
                if (
                    t in NOISE
                    or t in employers
                    or len(t) > 50
                    or t.startswith(("http", "www."))
                ):
                    continue
                counts[t] = counts.get(t, 0) + 1
                if (
                    t not in candidates
                    or priorities[category] > priorities[candidates[t]]
                ):
                    candidates[t] = category

    def rank(t):
        return (t in DOMAIN, priorities[candidates[t]], min(counts.get(t, 1), 3))

    ordered = sorted(candidates, key=rank, reverse=True)
    selected = [
        t
        for t in ordered
        if t in DOMAIN or counts.get(t, 0) > 1 or candidates[t] == "required"
    ]
    # A long post should not turn every incidental word into a missing skill.
    if not selected:
        selected = ordered[:16]
    elif len(ordered) <= 24:
        # Preserve unfamiliar tools in compact skill lists.
        selected = [t for t in ordered if t in selected or t in compact]
    selected = selected[:40]
    return {
        key: [t for t in selected if candidates[t] == key]
        for key in ("required", "responsibilities", "preferred")
    }
