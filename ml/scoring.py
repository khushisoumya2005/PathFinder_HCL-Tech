"""Recommendation scoring engine.

Computes a weighted recommendation score for each course based on:
- Skill gap priority (0.35)
- Career relevance (0.25)
- ML similarity (0.20)
- Difficulty fit (0.10)
- Prerequisite fit (0.10)
"""

import csv
import os
from typing import Dict, List, Optional

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

_course_metadata: Dict[str, Dict] = {}
_prerequisites: Dict[str, List[str]] = {}

DIFFICULTY_MAP = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}
EXPERIENCE_MAP = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def load_data() -> None:
    """Load course metadata and prerequisites."""
    global _course_metadata, _prerequisites

    meta_path = os.path.join(_DATA_DIR, "course_metadata.csv")
    with open(meta_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            _course_metadata[row["course_name"]] = row

    prereq_path = os.path.join(_DATA_DIR, "prerequisites.json")
    import json
    with open(prereq_path, "r") as f:
        _prerequisites = json.load(f)


def get_course_metadata(course_name: str) -> Optional[Dict]:
    """Get metadata for a specific course."""
    if not _course_metadata:
        load_data()
    return _course_metadata.get(course_name)


def get_all_course_metadata() -> Dict[str, Dict]:
    """Get metadata for all courses."""
    if not _course_metadata:
        load_data()
    return _course_metadata


def _skill_gap_score(course_name: str, skill_gaps: List[str]) -> float:
    """Score based on whether the course addresses a skill gap."""
    if not _course_metadata:
        load_data()

    meta = _course_metadata.get(course_name, {})
    course_skill = meta.get("skill", "").lower().strip()

    for gap in skill_gaps:
        if gap.lower().strip() == course_skill:
            return 1.0

    # Partial match
    for gap in skill_gaps:
        if gap.lower() in course_skill or course_skill in gap.lower():
            return 0.7

    return 0.0


def _career_relevance_score(course_name: str, career_roles: List[str]) -> float:
    """Score based on career relevance."""
    if not _course_metadata:
        load_data()

    meta = _course_metadata.get(course_name, {})
    course_roles = [r.strip().lower() for r in meta.get("career_roles", "").split(",")]

    if not career_roles:
        return 0.3  # neutral

    matches = sum(
        1 for role in career_roles
        if any(role.lower() in cr for cr in course_roles)
    )

    return min(matches / max(len(career_roles), 1), 1.0)


def _difficulty_fit_score(course_name: str, user_experience: str) -> float:
    """Score based on difficulty compatibility with user level."""
    if not _course_metadata:
        load_data()

    meta = _course_metadata.get(course_name, {})
    course_diff = DIFFICULTY_MAP.get(meta.get("difficulty", "Intermediate"), 2)
    user_level = EXPERIENCE_MAP.get(user_experience, 2)

    diff = abs(course_diff - user_level)
    if diff == 0:
        return 1.0
    elif diff == 1:
        return 0.6
    else:
        return 0.2


def _prerequisite_fit_score(
    course_name: str, completed_courses: List[str]
) -> float:
    """Score based on prerequisite satisfaction."""
    if not _prerequisites:
        load_data()

    prereqs = _prerequisites.get(course_name, [])
    if not prereqs:
        return 1.0  # no prerequisites needed

    completed_set = {c.lower().strip() for c in completed_courses}
    satisfied = sum(
        1 for p in prereqs
        if p.lower().strip() in completed_set
    )

    return satisfied / len(prereqs) if prereqs else 1.0


def compute_recommendation_score(
    course_name: str,
    skill_gaps: List[str],
    career_roles: List[str],
    user_experience: str,
    completed_courses: List[str],
    ml_similarity: float = 0.5,
) -> Dict:
    """Compute weighted recommendation score for a course.

    Args:
        course_name: Name of the course.
        skill_gaps: List of user's skill gaps.
        career_roles: User's target career roles.
        user_experience: User's experience level.
        completed_courses: List of courses user has completed.
        ml_similarity: ML model similarity score (0-1).

    Returns:
        Dict with total_score (0-100) and component scores.
    """
    s1 = _skill_gap_score(course_name, skill_gaps)
    s2 = _career_relevance_score(course_name, career_roles)
    s3 = max(0.0, min(1.0, ml_similarity))
    s4 = _difficulty_fit_score(course_name, user_experience)
    s5 = _prerequisite_fit_score(course_name, completed_courses)

    total = (
        0.35 * s1
        + 0.25 * s2
        + 0.20 * s3
        + 0.10 * s4
        + 0.10 * s5
    )

    # Scale to 0-100
    match_score = round(total * 100, 1)

    return {
        "total_score": match_score,
        "components": {
            "skill_gap": round(s1 * 100, 1),
            "career_relevance": round(s2 * 100, 1),
            "ml_similarity": round(s3 * 100, 1),
            "difficulty_fit": round(s4 * 100, 1),
            "prerequisite_fit": round(s5 * 100, 1),
        },
    }


def score_all_courses(
    ml_predictions: Dict[str, float],
    skill_gaps: List[str],
    career_roles: List[str],
    user_experience: str,
    completed_courses: List[str],
    top_k: int = 10,
) -> List[Dict]:
    """Score all courses and return top-k recommendations.

    Args:
        ml_predictions: Dict mapping course name to ML similarity score.
        skill_gaps: User's skill gaps.
        career_roles: User's target career roles.
        user_experience: User's experience level.
        completed_courses: User's completed courses.
        top_k: Number of top recommendations to return.

    Returns:
        List of recommendation dicts sorted by score.
    """
    if not _course_metadata:
        load_data()

    completed_set = {c.lower().strip() for c in completed_courses}
    results = []

    for course_name in _course_metadata:
        if course_name.lower().strip() in completed_set:
            continue

        ml_sim = ml_predictions.get(course_name, 0.0)
        score_info = compute_recommendation_score(
            course_name=course_name,
            skill_gaps=skill_gaps,
            career_roles=career_roles,
            user_experience=user_experience,
            completed_courses=completed_courses,
            ml_similarity=ml_sim,
        )

        meta = _course_metadata[course_name]
        results.append({
            "course_name": course_name,
            "match_score": score_info["total_score"],
            "score_components": score_info["components"],
            "category": meta.get("category", ""),
            "skill": meta.get("skill", ""),
            "difficulty": meta.get("difficulty", ""),
            "estimated_hours": meta.get("estimated_hours", ""),
            "description": meta.get("description", ""),
            "learning_outcome": meta.get("learning_outcome", ""),
            "project_suggestion": meta.get("project_suggestion", ""),
            "prerequisites": meta.get("prerequisites", ""),
        })

    results.sort(key=lambda x: -x["match_score"])
    return results[:top_k]
