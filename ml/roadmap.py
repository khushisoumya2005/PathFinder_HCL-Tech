"""Personalized roadmap generator.

Creates prerequisite-aware learning phases based on:
- Current skills
- Skill gaps
- Target career path
- Completed courses
- Course prerequisites
"""

import json
import os
from typing import Dict, List, Optional

from . import skill_gap, scoring

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_prerequisites() -> Dict[str, List[str]]:
    """Load course prerequisites."""
    prereq_path = os.path.join(_DATA_DIR, "prerequisites.json")
    with open(prereq_path, "r") as f:
        return json.load(f)


def _load_career_phases(career: str) -> List[Dict]:
    """Load career path phases."""
    paths = skill_gap.get_all_career_paths()
    path = paths.get(career, {})
    return path.get("phases", [])


def generate_roadmap(
    current_skills: List[str],
    target_career: str,
    completed_courses: List[str],
    experience_level: str,
    learning_preference: str = "Project-based",
    recommendations: Optional[List[Dict]] = None,
) -> Dict:
    """Generate a personalized learning roadmap.

    Returns:
        Dict with phases, each containing ordered courses.
    """
    prerequisites = _load_prerequisites()
    career_phases = _load_career_phases(target_career)

    completed_set = {c.lower().strip() for c in completed_courses}
    current_set = {s.lower().strip() for s in current_skills}

    # If we have career phases from the data, use them
    if career_phases:
        roadmap_phases = _build_phases_from_career(
            career_phases, current_set, completed_set, prerequisites, recommendations
        )
    else:
        roadmap_phases = _build_default_phases(
            target_career, current_set, completed_set, prerequisites, recommendations
        )

    # Calculate total estimates
    total_hours = 0
    total_courses = 0
    completed_count = 0

    for phase in roadmap_phases:
        for item in phase.get("items", []):
            total_courses += 1
            if item.get("status") == "completed":
                completed_count += 1
            else:
                total_hours += item.get("estimated_hours", 10)

    progress_pct = (
        round(completed_count / total_courses * 100, 1)
        if total_courses > 0
        else 0
    )

    return {
        "career": target_career,
        "phases": roadmap_phases,
        "total_courses": total_courses,
        "completed_courses": completed_count,
        "remaining_hours": total_hours,
        "progress_percentage": progress_pct,
    }


def _build_phases_from_career(
    career_phases: List[Dict],
    current_set: set,
    completed_set: set,
    prerequisites: Dict,
    recommendations: Optional[List[Dict]] = None,
) -> List[Dict]:
    """Build roadmap phases from career path definition."""
    from ml.recommender import get_all_courses

    all_courses = set(get_all_courses()) if get_all_courses() else set()
    rec_course_names = set()
    if recommendations:
        rec_course_names = {r["course_name"].lower().strip() for r in recommendations}

    phases = []
    for i, phase in enumerate(career_phases):
        phase_skills = phase.get("skills", [])
        phase_name = phase.get("name", f"Phase {i + 1}")

        items = []
        for skill in phase_skills:
            # Find the best course for this skill
            course_name = _find_course_for_skill(skill, all_courses)
            if course_name is None:
                # Create a skill-based item
                status = "completed" if skill.lower().strip() in current_set else "not_started"
                items.append({
                    "type": "skill",
                    "name": skill,
                    "course_name": None,
                    "status": status,
                    "estimated_hours": 0,
                    "difficulty": "",
                })
            else:
                is_completed = course_name.lower().strip() in completed_set
                has_skill = skill.lower().strip() in current_set
                status = "completed" if (is_completed or has_skill) else "not_started"

                meta = scoring.get_course_metadata(course_name)
                hours = int(meta.get("estimated_hours", 15)) if meta else 15
                difficulty = meta.get("difficulty", "Intermediate") if meta else "Intermediate"

                items.append({
                    "type": "course",
                    "name": course_name,
                    "course_name": course_name,
                    "status": status,
                    "estimated_hours": hours if status != "completed" else 0,
                    "difficulty": difficulty,
                    "skill": skill,
                })

        phases.append({
            "phase_number": i + 1,
            "name": phase_name,
            "items": items,
        })

    return phases


def _build_default_phases(
    target_career: str,
    current_set: set,
    completed_set: set,
    prerequisites: Dict,
    recommendations: Optional[List[Dict]] = None,
) -> List[Dict]:
    """Build default phases when no career path data is available."""
    required = skill_gap.get_career_required_skills(target_career)
    optional = skill_gap.get_career_optional_skills(target_career)

    # Group skills into phases
    phases_def = [
        {"name": "Foundation", "skills": []},
        {"name": "Core Skills", "skills": []},
        {"name": "Advanced Topics", "skills": []},
        {"name": "Applied Learning", "skills": []},
    ]

    for i, skill in enumerate(required):
        phase_idx = min(i * len(phases_def) // max(len(required), 1), len(phases_def) - 1)
        phases_def[phase_idx]["skills"].append(skill)

    if optional:
        phases_def[-1]["skills"].extend(optional[:3])

    from ml.recommender import get_all_courses
    all_courses = set(get_all_courses()) if get_all_courses() else set()

    phases = []
    for i, phase_def in enumerate(phases_def):
        if not phase_def["skills"]:
            continue

        items = []
        for skill in phase_def["skills"]:
            course_name = _find_course_for_skill(skill, all_courses)
            if course_name is None:
                status = "completed" if skill.lower().strip() in current_set else "not_started"
                items.append({
                    "type": "skill",
                    "name": skill,
                    "course_name": None,
                    "status": status,
                    "estimated_hours": 0,
                    "difficulty": "",
                })
            else:
                is_completed = course_name.lower().strip() in completed_set
                has_skill = skill.lower().strip() in current_set
                status = "completed" if (is_completed or has_skill) else "not_started"

                meta = scoring.get_course_metadata(course_name)
                hours = int(meta.get("estimated_hours", 15)) if meta else 15
                difficulty = meta.get("difficulty", "Intermediate") if meta else "Intermediate"

                items.append({
                    "type": "course",
                    "name": course_name,
                    "course_name": course_name,
                    "status": status,
                    "estimated_hours": hours if status != "completed" else 0,
                    "difficulty": difficulty,
                    "skill": skill,
                })

        phases.append({
            "phase_number": i + 1,
            "name": phase_def["name"],
            "items": items,
        })

    return phases


def _find_course_for_skill(skill_name: str, available_courses: set) -> Optional[str]:
    """Find the best matching course for a given skill name."""
    skill_lower = skill_name.lower().strip()

    # Direct match in course name
    for course in available_courses:
        if skill_lower in course.lower():
            return course

    # Check metadata
    all_meta = scoring.get_all_course_metadata()
    for course_name, meta in all_meta.items():
        if meta.get("skill", "").lower().strip() == skill_lower:
            return course_name

    return None


def adapt_roadmap(
    roadmap: Dict,
    course_name: str,
    action: str,
) -> Dict:
    """Adapt the roadmap based on user feedback.

    Actions: completed, skip, too_difficult, too_easy, interested
    """
    for phase in roadmap.get("phases", []):
        for item in phase.get("items", []):
            if item.get("course_name") and item["course_name"].lower() == course_name.lower():
                if action == "completed":
                    item["status"] = "completed"
                    item["estimated_hours"] = 0
                elif action == "skip":
                    item["status"] = "skipped"
                    item["estimated_hours"] = 0
                elif action == "too_difficult":
                    item["status"] = "needs_prerequisite"
                    # Insert a simpler prerequisite course before this
                    item["hint"] = "Consider reviewing fundamentals first"
                elif action == "too_easy":
                    item["status"] = "completed"
                    item["estimated_hours"] = 0
                elif action == "interested":
                    item["status"] = "in_progress"
                    item["highlight"] = True

    # Recalculate totals
    total_hours = 0
    total_courses = 0
    completed_count = 0
    for phase in roadmap.get("phases", []):
        for item in phase.get("items", []):
            total_courses += 1
            if item.get("status") == "completed":
                completed_count += 1
            else:
                total_hours += item.get("estimated_hours", 10)

    roadmap["remaining_hours"] = total_hours
    roadmap["total_courses"] = total_courses
    roadmap["completed_courses"] = completed_count
    roadmap["progress_percentage"] = (
        round(completed_count / total_courses * 100, 1) if total_courses > 0 else 0
    )

    return roadmap
