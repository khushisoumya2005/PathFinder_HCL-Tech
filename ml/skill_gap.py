"""Skill gap analysis engine.

Compares user skills against career-path requirements and identifies gaps
with priority levels (HIGH, MEDIUM, LOW).
"""

import json
import os
from typing import Dict, List, Set, Tuple

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

_skills_data: Dict = {}
_career_paths: Dict = {}
_prerequisites: Dict = {}

# Priority thresholds
HIGH_PRIORITY_SKILLS = {
    "Data Scientist": ["Statistics", "Machine Learning", "Python", "Data Visualization"],
    "Machine Learning Engineer": ["Machine Learning", "Deep Learning", "Python", "Model Deployment"],
    "Full Stack Developer": ["JavaScript", "React", "Node.js", "SQL", "HTML/CSS"],
    "Cloud/DevOps Engineer": ["Docker", "Kubernetes", "AWS", "CI/CD", "Linux"],
    "Data Engineer": ["SQL", "Python", "Apache Spark", "ETL", "Data Warehouse"],
    "AI/Deep Learning Engineer": ["Deep Learning", "Python", "TensorFlow", "PyTorch", "Linear Algebra"],
    "Cybersecurity Analyst": ["Network Security", "Ethical Hacking", "Linux", "Python"],
    "Mobile Developer": ["React", "Dart", "Swift", "Kotlin", "Flutter"],
}


def load_data() -> None:
    """Load skills, career paths, and prerequisites data."""
    global _skills_data, _career_paths, _prerequisites

    with open(os.path.join(_DATA_DIR, "skills.json"), "r") as f:
        _skills_data = json.load(f)

    with open(os.path.join(_DATA_DIR, "career_paths.json"), "r") as f:
        _career_paths = json.load(f)

    with open(os.path.join(_DATA_DIR, "prerequisites.json"), "r") as f:
        _prerequisites = json.load(f)


def get_career_required_skills(career: str) -> List[str]:
    """Get required skills for a career path."""
    if not _career_paths:
        load_data()
    path = _career_paths.get(career, {})
    return path.get("required_skills", [])


def get_career_optional_skills(career: str) -> List[str]:
    """Get optional skills for a career path."""
    if not _career_paths:
        load_data()
    path = _career_paths.get(career, {})
    return path.get("optional_skills", [])


def analyze_gaps(
    current_skills: List[str],
    target_career: str,
) -> Dict:
    """Analyze skill gaps between current skills and target career requirements.

    Args:
        current_skills: List of skill names the user currently has.
        target_career: Target career path name.

    Returns:
        Dict with gaps classified by priority, and matched skills.
    """
    if not _career_paths:
        load_data()

    required = set(get_career_required_skills(target_career))
    optional = set(get_career_optional_skills(target_career))
    current_set = set(current_skills)

    # Normalize: lowercase comparison
    current_normalized = {s.lower().strip() for s in current_set}
    required_normalized = {s.lower().strip(): s for s in required}
    optional_normalized = {s.lower().strip(): s for s in optional}

    matched = []
    high_gaps = []
    medium_gaps = []
    low_gaps = []

    # Check required skills
    high_priority_names = {
        s.lower() for s in HIGH_PRIORITY_SKILLS.get(target_career, [])
    }

    for norm_name, original_name in required_normalized.items():
        if norm_name in current_normalized:
            matched.append(original_name)
        else:
            if norm_name in high_priority_names:
                high_gaps.append(original_name)
            else:
                medium_gaps.append(original_name)

    # Check optional skills
    for norm_name, original_name in optional_normalized.items():
        if norm_name in current_normalized:
            matched.append(original_name)
        else:
            low_gaps.append(original_name)

    # Calculate coverage
    total_required = len(required)
    matched_count = len([s for s in matched if s in required])
    coverage = (matched_count / total_required * 100) if total_required > 0 else 0

    return {
        "matched_skills": sorted(set(matched)),
        "high_priority_gaps": sorted(high_gaps),
        "medium_priority_gaps": sorted(medium_gaps),
        "low_priority_gaps": sorted(low_gaps),
        "all_gaps": sorted(high_gaps + medium_gaps + low_gaps),
        "coverage_percentage": round(coverage, 1),
        "total_required": total_required,
        "matched_count": matched_count,
        "gap_count": len(high_gaps) + len(medium_gaps) + len(low_gaps),
    }


def get_skill_level(skill_name: str, current_skills: List[str]) -> int:
    """Estimate skill level (0-100) based on presence in user's skills."""
    if skill_name.lower().strip() in {s.lower().strip() for s in current_skills}:
        return 80  # assumed proficient
    return 0


def get_skill_levels_for_career(
    current_skills: List[str], target_career: str
) -> List[Dict]:
    """Get skill levels for all career-required skills."""
    required = get_career_required_skills(target_career)
    optional = get_career_optional_skills(target_career)

    levels = []
    for skill in required:
        level = get_skill_level(skill, current_skills)
        levels.append({
            "skill": skill,
            "level": level,
            "required": True,
            "has_skill": level > 0,
        })

    for skill in optional:
        level = get_skill_level(skill, current_skills)
        levels.append({
            "skill": skill,
            "level": level,
            "required": False,
            "has_skill": level > 0,
        })

    return levels


def get_all_career_paths() -> Dict:
    """Return all career path definitions."""
    if not _career_paths:
        load_data()
    return _career_paths


def get_career_path(career: str) -> Dict:
    """Return a specific career path definition."""
    if not _career_paths:
        load_data()
    return _career_paths.get(career, {})
