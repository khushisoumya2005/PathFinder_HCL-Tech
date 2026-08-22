"""Roadmap service - generates and manages learning roadmaps."""

import logging
from typing import Dict, List, Optional

from ml import roadmap as roadmap_engine, skill_gap

logger = logging.getLogger(__name__)


def generate_roadmap(
    profile: Dict,
    recommendations: Optional[List[Dict]] = None,
) -> Dict:
    """Generate a roadmap based on profile."""
    logger.info(f"Generating roadmap for career: {profile.get('career_goal')}")

    roadmap = roadmap_engine.generate_roadmap(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
        completed_courses=profile.get("completed_courses", []),
        experience_level=profile.get("experience", "Intermediate"),
        learning_preference=profile.get("learning_preference", "Mixed"),
        recommendations=recommendations,
    )

    # Add metadata to each phase
    for phase in roadmap.get("phases", []):
        _enrich_phase(phase, profile)

    return roadmap


def update_roadmap_feedback(
    roadmap: Dict,
    course_name: str,
    action: str,
) -> Dict:
    """Update roadmap based on user feedback."""
    logger.info(f"Roadmap feedback: {course_name} -> {action}")

    adapted = roadmap_engine.adapt_roadmap(roadmap, course_name, action)

    # Re-enrich phases
    for phase in adapted.get("phases", []):
        _enrich_phase(phase, {})

    return adapted


def _enrich_phase(phase: Dict, profile: Dict) -> None:
    """Add display metadata to a phase."""
    items = phase.get("items", [])
    completed = sum(1 for i in items if i.get("status") == "completed")
    total = len(items)

    phase["completed_count"] = completed
    phase["total_count"] = total
    phase["progress_pct"] = round(completed / total * 100, 1) if total > 0 else 0

    total_hours = sum(i.get("estimated_hours", 0) for i in items if i.get("status") != "completed")
    phase["estimated_hours"] = total_hours
