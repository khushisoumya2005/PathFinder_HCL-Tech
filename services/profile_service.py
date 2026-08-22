"""Profile management - handles learner profiles with JSON storage."""

import json
import os
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
_PROFILE_DIR = os.path.join(_DATA_DIR, "profiles")

# Ensure profile directory exists
os.makedirs(_PROFILE_DIR, exist_ok=True)

# Demo profile
DEMO_PROFILE = {
    "id": "demo",
    "name": "Soumya",
    "experience": "Intermediate",
    "skills": ["Python", "SQL", "Pandas", "Machine Learning"],
    "interests": ["Data Science", "AI"],
    "career_goal": "Data Scientist",
    "learning_preference": "Project-based",
    "weekly_hours": 10,
    "completed_courses": [],
    "feedback_history": [],
    "progress": {},
}


def get_profile(profile_id: str = "demo") -> Dict:
    """Get profile by ID, creates demo if not exists."""
    profile_path = os.path.join(_PROFILE_DIR, f"{profile_id}.json")

    if os.path.exists(profile_path):
        with open(profile_path, "r") as f:
            return json.load(f)

    # Return demo profile and save it
    save_profile(DEMO_PROFILE)
    return DEMO_PROFILE.copy()


def save_profile(profile: Dict) -> None:
    """Save profile to disk."""
    profile_id = profile.get("id", "demo")
    profile_path = os.path.join(_PROFILE_DIR, f"{profile_id}.json")

    with open(profile_path, "w") as f:
        json.dump(profile, f, indent=2)

    logger.info(f"Profile saved for {profile_id}")


def update_profile(updates: Dict, profile_id: str = "demo") -> Dict:
    """Update specific fields in a profile."""
    profile = get_profile(profile_id)
    profile.update(updates)
    save_profile(profile)
    return profile


def add_completed_course(course_name: str, profile_id: str = "demo") -> Dict:
    """Add a course to completed list."""
    profile = get_profile(profile_id)
    completed = profile.get("completed_courses", [])
    if course_name not in completed:
        completed.append(course_name)
        profile["completed_courses"] = completed
        save_profile(profile)
    return profile


def add_feedback(course_name: str, action: str, profile_id: str = "demo") -> Dict:
    """Record feedback for a course."""
    profile = get_profile(profile_id)
    feedback = profile.get("feedback_history", [])
    feedback.append({
        "course": course_name,
        "action": action,
    })
    # Keep last 50 feedback entries
    profile["feedback_history"] = feedback[-50:]
    save_profile(profile)
    return profile


def update_skills(skills: list, profile_id: str = "demo") -> Dict:
    """Update user's skills."""
    profile = get_profile(profile_id)
    profile["skills"] = skills
    save_profile(profile)
    return profile


def get_demo_profile() -> Dict:
    """Get the demo profile."""
    return DEMO_PROFILE.copy()
