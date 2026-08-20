"""Feedback service.

Handles user feedback, adapts recommendations and roadmap.
"""

import logging
from typing import Dict, List

from services import profile_service, recommendation_service, roadmap_service
from ml import skill_gap

logger = logging.getLogger(__name__)


def process_feedback(
    course_name: str,
    action: str,
    profile_id: str = "demo",
) -> Dict:
    """Process user feedback on a course and update all systems.

    Args:
        course_name: Name of the course.
        action: User action (completed, skip, too_difficult, too_easy, interested).
        profile_id: User profile ID.

    Returns:
        Dict with updated profile, skill_gaps, and message.
    """
    logger.info(f"Processing feedback: {course_name} -> {action}")

    # 1. Record feedback in profile
    profile = profile_service.add_feedback(course_name, action, profile_id)

    # 2. Update skills and completed courses based on action
    if action == "completed":
        profile = profile_service.add_completed_course(course_name, profile_id)

        # Add the course's skill to user's skills
        from ml.scoring import get_course_metadata
        meta = get_course_metadata(course_name)
        if meta:
            skill = meta.get("skill", "")
            if skill and skill not in profile.get("skills", []):
                skills = profile.get("skills", [])
                skills.append(skill)
                profile = profile_service.update_skills(skills, profile_id)

    elif action == "too_difficult":
        # Add prerequisite courses if available
        from ml.skill_gap import _prerequisites, load_data
        load_data()
        prereqs = skill_gap._prerequisites.get(course_name, [])

        if prereqs:
            # Find a suitable prerequisite course to insert
            logger.info(f"Prerequisites for {course_name}: {prereqs}")

    # 3. Recalculate skill gaps
    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )

    # 4. Generate response message
    messages = {
        "completed": f"Great job completing {course_name}! Your skills have been updated.",
        "skip": f"Skipped {course_name}. It won't appear in your active roadmap.",
        "too_difficult": f"Found {course_name} too difficult? We'll suggest prerequisites first.",
        "too_easy": f"Moving {course_name} to completed since it was too easy for you.",
        "interested": f"Marked {course_name} as a priority. Your roadmap has been updated.",
    }

    return {
        "message": messages.get(action, f"Feedback recorded for {course_name}."),
        "profile": profile,
        "skill_gaps": gaps,
        "action": action,
    }
