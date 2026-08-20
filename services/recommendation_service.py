"""Recommendation service - orchestrates ML, skill gaps, and scoring."""

import logging
from typing import Dict, List

from ml import recommender, scoring, skill_gap
from ai import gemini_client, prompts

logger = logging.getLogger(__name__)


def get_recommendations(
    interest_text: str,
    profile: Dict,
    top_k: int = 10,
) -> Dict:
    """Generate recommendations using the hybrid pipeline."""
    # Step 1: ML model prediction
    logger.info("Running ML model prediction...")
    ml_results = recommender.get_recommendations(interest_text, top_k=top_k)

    # Step 2: Skill gap analysis
    logger.info("Analyzing skill gaps...")
    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )

    # Step 3: Build ML predictions dict for scoring
    ml_predictions = {}
    for course_info in ml_results.get("top_courses", []):
        # Normalize score to 0-1 range
        raw_score = course_info["score"]
        ml_predictions[course_info["course"]] = max(0, min(1, (raw_score + 1) / 2))

    # Also add the predicted course with high weight
    predicted = ml_results.get("predicted_course", "")
    if predicted:
        ml_predictions[predicted] = max(ml_predictions.get(predicted, 0.5), 0.8)

    # Step 4: Score all courses
    logger.info("Scoring all courses...")
    scored = scoring.score_all_courses(
        ml_predictions=ml_predictions,
        skill_gaps=gaps.get("all_gaps", []),
        career_roles=[profile.get("career_goal", "Software Developer")],
        user_experience=profile.get("experience", "Intermediate"),
        completed_courses=profile.get("completed_courses", []),
        top_k=top_k,
    )

    # Step 5: Generate explanations
    logger.info("Generating explanations...")
    for rec in scored:
        explanation = _generate_explanation(rec, profile, gaps)
        rec["explanation"] = explanation

        # Add prerequisites from metadata
        prereqs = rec.get("prerequisites", "")
        rec["prerequisites_list"] = (
            [p.strip() for p in prereqs.split(",") if p.strip()]
            if prereqs
            else []
        )

    return {
        "ml_results": {
            "predicted_course": ml_results.get("predicted_course", ""),
            "top_courses": ml_results.get("top_courses", []),
        },
        "skill_gaps": gaps,
        "recommendations": scored,
        "total_scored": len(scored),
    }


def _generate_explanation(
    recommendation: Dict,
    profile: Dict,
    gaps: Dict,
) -> str:
    """Generate explanation for why a course is recommended."""
    if gemini_client.is_available():
        prompt = prompts.RECOMMENDATION_EXPLANATION_PROMPT.format(
            course_name=recommendation["course_name"],
            course_description=recommendation.get("description", ""),
            course_skill=recommendation.get("skill", ""),
            course_difficulty=recommendation.get("difficulty", ""),
            match_score=recommendation["match_score"],
            current_skills=", ".join(profile.get("skills", [])),
            career_goal=profile.get("career_goal", ""),
            experience=profile.get("experience", ""),
            preference=profile.get("learning_preference", ""),
            missing_skills=", ".join(gaps.get("all_gaps", [])[:5]),
        )
        explanation = gemini_client.generate_text(prompt)
        if explanation:
            return explanation

    # Fallback: rule-based explanation
    return _rule_based_explanation(recommendation, profile, gaps)


def _rule_based_explanation(
    recommendation: Dict,
    profile: Dict,
    gaps: Dict,
) -> str:
    """Fallback explanation without LLM."""
    reasons = []
    skill = recommendation.get("skill", "")
    course = recommendation["course_name"]

    # Check if it addresses a gap
    if skill.lower().strip() in [g.lower() for g in gaps.get("high_priority_gaps", [])]:
        reasons.append(f"This course addresses a high-priority skill gap in {skill}.")
    elif skill.lower().strip() in [g.lower() for g in gaps.get("all_gaps", [])]:
        reasons.append(f"This course helps fill a skill gap in {skill}.")

    # Career relevance
    career = profile.get("career_goal", "")
    if career:
        reasons.append(f"It is directly relevant to your goal of becoming a {career}.")

    # Difficulty fit
    diff = recommendation.get("difficulty", "")
    exp = profile.get("experience", "")
    if diff.lower() == exp.lower():
        reasons.append(f"The difficulty level matches your {exp} experience.")
    elif diff.lower() == "beginner":
        reasons.append("This is a foundational course that strengthens your basics.")

    # Preference
    pref = profile.get("learning_preference", "")
    if pref == "Project-based":
        meta = scoring.get_course_metadata(course)
        if meta and meta.get("project_suggestion"):
            reasons.append("Includes hands-on project work matching your learning preference.")

    if not reasons:
        reasons.append("This course aligns with your learning interests and career direction.")

    return " ".join(reasons[:3])


def get_course_explanation(course_name: str, profile: Dict) -> str:
    """Get explanation for a specific course."""
    meta = scoring.get_course_metadata(course_name)
    if not meta:
        return "Course information is available in the learning catalog."

    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )

    recommendation = {
        "course_name": course_name,
        "match_score": 0,
        "skill": meta.get("skill", ""),
        "difficulty": meta.get("difficulty", ""),
        "description": meta.get("description", ""),
    }

    # Compute score
    score_info = scoring.compute_recommendation_score(
        course_name=course_name,
        skill_gaps=gaps.get("all_gaps", []),
        career_roles=[profile.get("career_goal", "Software Developer")],
        user_experience=profile.get("experience", "Intermediate"),
        completed_courses=profile.get("completed_courses", []),
    )
    recommendation["match_score"] = score_info["total_score"]

    return _generate_explanation(recommendation, profile, gaps)
