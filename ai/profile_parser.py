"""Profile parser - extracts structured profile from natural language.

Uses Gemini API when available, falls back to rule-based extraction.
"""

import re
import logging
from typing import Dict, List, Optional

from . import gemini_client, prompts

logger = logging.getLogger(__name__)

# Skill keyword list for rule-based extraction
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "sql", "mysql", "postgresql", "mongodb", "redis",
    "html", "css", "react", "angular", "vue", "node.js", "express",
    "flask", "django", "spring boot",
    "machine learning", "deep learning", "nlp", "natural language processing",
    "computer vision", "tensorflow", "pytorch", "keras",
    "pandas", "numpy", "scikit-learn", "matplotlib", "seaborn",
    "statistics", "probability", "linear algebra", "calculus",
    "docker", "kubernetes", "aws", "azure", "gcp",
    "git", "linux", "ci/cd", "devops",
    "data analysis", "data visualization", "data engineering",
    "etl", "spark", "hadoop", "kafka",
    "blockchain", "solidity", "web3",
    "flutter", "swift", "kotlin", "android", "ios",
    "rest api", "graphql", "microservices",
    "tableau", "power bi", "excel",
    "r", "matlab", "sas",
    "cybersecurity", "ethical hacking",
    "reinforcement learning", "generative ai", "llm",
    "mlops", "model deployment",
]

EXPERIENCE_KEYWORDS = {
    "Beginner": [
        "beginner", "new to", "just starting", "student", "learning",
        "no experience", "first time", "basics", "absolute beginner",
        "third-year", "second-year", "freshman",
    ],
    "Intermediate": [
        "intermediate", "some experience", "familiar with", "know",
        "used to", "comfortable with", "worked with", "understand",
        " AIML ", " computer science ",
    ],
    "Advanced": [
        "advanced", "experienced", "years of experience", "expert",
        "proficient", "specialized", "senior", "lead",
    ],
}

CAREER_KEYWORDS = {
    "Data Scientist": ["data scientist", "data science", "analytics"],
    "Machine Learning Engineer": ["ml engineer", "machine learning engineer"],
    "Full Stack Developer": ["full stack", "fullstack", "web developer"],
    "Cloud/DevOps Engineer": ["cloud", "devops", "infrastructure"],
    "Data Engineer": ["data engineer", "data engineering"],
    "AI/Deep Learning Engineer": ["ai engineer", "deep learning", "artificial intelligence"],
    "Cybersecurity Analyst": ["cybersecurity", "security analyst", "infosec"],
    "Mobile Developer": ["mobile developer", "app developer", "ios developer", "android developer"],
}

PREFERENCE_KEYWORDS = {
    "Project-based": ["project", "hands-on", "practical", "build", "coding"],
    "Video-based": ["video", "watch", "lecture", "tutorial"],
    "Reading": ["reading", "books", "documentation", "text"],
    "Mixed": [],
}


def parse_profile(user_input: str) -> Dict:
    """Parse user's natural language input into a structured profile.

    Tries Gemini first, falls back to rule-based extraction.

    Returns:
        Dict with keys: name, experience, skills, interests, career_goal,
        learning_preference, weekly_hours
    """
    # Try Gemini first
    if gemini_client.is_available():
        result = _parse_with_gemini(user_input)
        if result and _validate_profile(result):
            logger.info("Profile parsed successfully with Gemini")
            return result
        logger.warning("Gemini parsing failed or returned invalid data, using fallback")

    # Rule-based fallback
    return _parse_with_rules(user_input)


def _parse_with_gemini(user_input: str) -> Optional[Dict]:
    """Use Gemini API to parse profile."""
    prompt = prompts.PROFILE_EXTRACTION_PROMPT.format(user_input=user_input)
    result = gemini_client.generate_json(prompt)
    return result


def _parse_with_rules(user_input: str) -> Dict:
    """Rule-based profile extraction fallback."""
    text = user_input.lower()

    # Extract name
    name = _extract_name(user_input)

    # Extract experience
    experience = _extract_experience(text)

    # Extract skills
    skills = _extract_skills(text)

    # Extract career goal
    career_goal = _extract_career_goal(text)

    # Extract interests
    interests = _extract_interests(text, skills, career_goal)

    # Extract learning preference
    preference = _extract_preference(text)

    # Extract weekly hours
    hours = _extract_hours(text)

    return {
        "name": name,
        "experience": experience,
        "skills": skills,
        "interests": interests,
        "career_goal": career_goal,
        "learning_preference": preference,
        "weekly_hours": hours,
    }


def _extract_name(text: str) -> str:
    """Try to extract a name from the input."""
    patterns = [
        r"my name is (\w+)",
        r"i'm (\w+)",
        r"i am (\w+)",
        r"call me (\w+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).capitalize()
    return "Learner"


def _extract_experience(text: str) -> str:
    """Extract experience level from text."""
    for level, keywords in EXPERIENCE_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                return level
    return "Intermediate"  # default


def _extract_skills(text: str) -> List[str]:
    """Extract skills mentioned in text."""
    found = []
    for skill in COMMON_SKILLS:
        if skill.lower() in text:
            # Capitalize nicely
            nice_name = skill.title()
            if skill.lower() in ("python", "java", "javascript", "typescript",
                                  "c++", "c#", "go", "rust", "sql", "r"):
                nice_name = skill.upper() if len(skill) <= 2 else skill.title()
            elif skill.lower() == "node.js":
                nice_name = "Node.js"
            elif skill.lower() == "flask":
                nice_name = "Flask"
            elif skill.lower() == "django":
                nice_name = "Django"
            elif skill.lower() == "aws":
                nice_name = "AWS"
            elif skill.lower() == "gcp":
                nice_name = "GCP"
            elif skill.lower() == "html":
                nice_name = "HTML"
            elif skill.lower() == "css":
                nice_name = "CSS"
            elif skill.lower() == "sql":
                nice_name = "SQL"
            elif skill.lower() == "git":
                nice_name = "Git"
            elif skill.lower() == "linux":
                nice_name = "Linux"
            elif skill.lower() == "docker":
                nice_name = "Docker"
            elif skill.lower() == "kubernetes":
                nice_name = "Kubernetes"
            elif skill.lower() == "azure":
                nice_name = "Azure"
            elif skill.lower() == "nlp":
                nice_name = "NLP"
            elif skill.lower() == "ci/cd":
                nice_name = "CI/CD"
            elif skill.lower() == "etl":
                nice_name = "ETL"
            elif skill.lower() == "spark":
                nice_name = "Apache Spark"
            elif skill.lower() == "kafka":
                nice_name = "Apache Kafka"
            elif skill.lower() == "llm":
                nice_name = "LLM"
            elif skill.lower() == "mlops":
                nice_name = "MLOps"
            elif skill.lower() == "ios":
                nice_name = "iOS"
            elif skill.lower() == "android":
                nice_name = "Android"
            elif skill.lower() == "rest api":
                nice_name = "REST API"
            elif skill.lower() == "vue":
                nice_name = "Vue.js"
            elif skill.lower() == "angular":
                nice_name = "Angular"
            elif skill.lower() == "react":
                nice_name = "React"
            elif skill.lower() == "numpy":
                nice_name = "NumPy"
            elif skill.lower() == "pandas":
                nice_name = "Pandas"
            elif skill.lower() == "tensorflow":
                nice_name = "TensorFlow"
            elif skill.lower() == "pytorch":
                nice_name = "PyTorch"
            elif skill.lower() == "keras":
                nice_name = "Keras"
            elif skill.lower() == "matplotlib":
                nice_name = "Matplotlib"
            elif skill.lower() == "seaborn":
                nice_name = "Seaborn"
            elif skill.lower() == "power bi":
                nice_name = "Power BI"
            elif skill.lower() == "solidity":
                nice_name = "Solidity"
            elif skill.lower() == "web3":
                nice_name = "Web3"
            elif skill.lower() == "graphql":
                nice_name = "GraphQL"
            elif skill.lower() == "microservices":
                nice_name = "Microservices"
            elif skill.lower() == "mlops":
                nice_name = "MLOps"
            elif skill.lower() == "java":
                nice_name = "Java"
            elif skill.lower() == "javascript":
                nice_name = "JavaScript"
            elif skill.lower() == "typescript":
                nice_name = "TypeScript"
            elif skill.lower() == "machine learning":
                nice_name = "Machine Learning"
            elif skill.lower() == "deep learning":
                nice_name = "Deep Learning"
            elif skill.lower() == "computer vision":
                nice_name = "Computer Vision"
            elif skill.lower() == "natural language processing":
                nice_name = "Natural Language Processing"
            elif skill.lower() == "data analysis":
                nice_name = "Data Analysis"
            elif skill.lower() == "data visualization":
                nice_name = "Data Visualization"
            elif skill.lower() == "data engineering":
                nice_name = "Data Engineering"
            elif skill.lower() == "cybersecurity":
                nice_name = "Cybersecurity"
            elif skill.lower() == "ethical hacking":
                nice_name = "Ethical Hacking"
            elif skill.lower() == "reinforcement learning":
                nice_name = "Reinforcement Learning"
            elif skill.lower() == "generative ai":
                nice_name = "Generative AI"
            elif skill.lower() == "model deployment":
                nice_name = "Model Deployment"
            elif skill.lower() == "postgresql":
                nice_name = "PostgreSQL"
            elif skill.lower() == "mongodb":
                nice_name = "MongoDB"
            elif skill.lower() == "redis":
                nice_name = "Redis"
            elif skill.lower() == "mysql":
                nice_name = "MySQL"
            elif skill.lower() == "express":
                nice_name = "Express.js"
            elif skill.lower() == "swift":
                nice_name = "Swift"
            elif skill.lower() == "kotlin":
                nice_name = "Kotlin"
            elif skill.lower() == "flutter":
                nice_name = "Flutter"
            elif skill.lower() == "hadoop":
                nice_name = "Hadoop"
            elif skill.lower() == "sas":
                nice_name = "SAS"
            elif skill.lower() == "matlab":
                nice_name = "MATLAB"
            elif skill.lower() == "excel":
                nice_name = "Excel"
            elif skill.lower() == "tableau":
                nice_name = "Tableau"
            elif skill.lower() == "probability":
                nice_name = "Probability"
            elif skill.lower() == "statistics":
                nice_name = "Statistics"
            elif skill.lower() == "linear algebra":
                nice_name = "Linear Algebra"
            elif skill.lower() == "calculus":
                nice_name = "Calculus"
            elif skill.lower() == "blockchain":
                nice_name = "Blockchain"

            if nice_name not in found:
                found.append(nice_name)

    # Also handle "basic machine learning" or "basic ml"
    if "basic machine learning" in text or "basic ml" in text:
        if "Machine Learning" not in found:
            found.append("Machine Learning")

    return found


def _extract_career_goal(text: str) -> str:
    """Extract career goal from text."""
    for goal, keywords in CAREER_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                return goal
    return "Software Developer"


def _extract_interests(text: str, skills: List[str], career_goal: str) -> List[str]:
    """Extract learning interests from text."""
    interests = []

    # Map career goal to interests
    career_interest_map = {
        "Data Scientist": ["Data Science", "AI"],
        "Machine Learning Engineer": ["Machine Learning", "AI"],
        "Full Stack Developer": ["Web Development", "Software Engineering"],
        "Cloud/DevOps Engineer": ["Cloud Computing", "DevOps"],
        "Data Engineer": ["Data Engineering", "Big Data"],
        "AI/Deep Learning Engineer": ["AI", "Deep Learning"],
        "Cybersecurity Analyst": ["Cybersecurity", "Network Security"],
        "Mobile Developer": ["Mobile Development", "App Development"],
    }

    if career_goal in career_interest_map:
        interests.extend(career_interest_map[career_goal])

    # Add interests from skills
    if any(s in ["Python", "Pandas", "NumPy"] for s in skills):
        if "Data Science" not in interests:
            interests.append("Data Science")
    if any(s in ["React", "JavaScript", "HTML"] for s in skills):
        if "Web Development" not in interests:
            interests.append("Web Development")

    return list(set(interests)) if interests else ["Technology"]


def _extract_preference(text: str) -> str:
    """Extract learning preference from text."""
    for pref, keywords in PREFERENCE_KEYWORDS.items():
        if pref == "Mixed":
            continue
        for kw in keywords:
            if kw in text:
                return pref
    return "Mixed"


def _extract_hours(text: str) -> int:
    """Extract weekly learning hours from text."""
    match = re.search(r"(\d+)\s*(?:hours?|hrs?)", text)
    if match:
        return int(match.group(1))
    return 10  # default


def _validate_profile(profile: Dict) -> bool:
    """Validate that a parsed profile has required fields."""
    required = ["experience", "skills", "career_goal"]
    for field in required:
        if field not in profile or not profile[field]:
            return False
    if not isinstance(profile["skills"], list) or len(profile["skills"]) == 0:
        return False
    if profile["experience"] not in ("Beginner", "Intermediate", "Advanced"):
        profile["experience"] = "Intermediate"
    return True
