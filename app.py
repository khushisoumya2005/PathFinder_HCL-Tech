"""LearnPath AI - Flask app"""

import os
import sys
import json
import logging
from typing import Dict
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, jsonify, session
from ai import gemini_client
from ml import recommender, skill_gap, scoring, roadmap as roadmap_engine
from services import profile_service, recommendation_service, roadmap_service, feedback_service
from agents import build_path, run_companion

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "learnpath-dev-secret-key-change-in-prod")

# startup: load ML model and data

ML_LOADED = False

def _init_ml():
    global ML_LOADED
    try:
        model_dir = os.path.dirname(os.path.abspath(__file__))
        train_path = os.path.join(model_dir, "train.csv")
        recommender.load_model(train_csv_path=train_path)
        skill_gap.load_data()
        scoring.load_data()
        ML_LOADED = True
        logger.info("ML pipeline initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize ML pipeline: {e}")
        ML_LOADED = False

_init_ml()
gemini_client.init_client()



@app.route("/")
def landing():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    profile = profile_service.get_profile()
    return render_template("dashboard.html", profile=profile)

@app.route("/profile")
def profile_page():
    profile = profile_service.get_profile()
    return render_template("profile.html", profile=profile)

@app.route("/roadmap")
def roadmap_page():
    profile = profile_service.get_profile()
    return render_template("roadmap.html", profile=profile)

@app.route("/recommendations")
def recommendations_page():
    profile = profile_service.get_profile()
    return render_template("recommendations.html", profile=profile)

@app.route("/skills")
def skills_page():
    profile = profile_service.get_profile()
    return render_template("skills.html", profile=profile)

@app.route("/assistant")
def assistant_page():
    profile = profile_service.get_profile()
    return render_template("assistant.html", profile=profile)

@app.route("/onboarding")
def onboarding_page():
    return render_template("onboarding.html")



@app.route("/api/profile", methods=["GET"])
def api_get_profile():
    profile = profile_service.get_profile()
    return jsonify({"success": True, "profile": profile})

@app.route("/api/profile", methods=["POST"])
def api_update_profile():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400

    profile = profile_service.update_profile(data)
    return jsonify({"success": True, "profile": profile})

@app.route("/api/analyze-profile", methods=["POST"])
def api_analyze_profile():
    """Parse natural language into structured profile."""
    data = request.get_json()
    text = data.get("text", "")
    if not text:
        return jsonify({"success": False, "error": "No text provided"}), 400

    from ai.profile_parser import parse_profile
    parsed = parse_profile(text)

    if not parsed:
        return jsonify({"success": False, "error": "Could not parse profile"}), 400

    # Save parsed profile
    profile = profile_service.get_profile()
    profile.update(parsed)
    profile["id"] = "demo"
    profile_service.save_profile(profile)

    return jsonify({
        "success": True,
        "profile": profile,
        "parsed": parsed,
    })

@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    """Generate recommendations based on interest text."""
    data = request.get_json()
    text = data.get("text", "")
    if not text:
        return jsonify({"success": False, "error": "No text provided"}), 400

    if not ML_LOADED:
        return jsonify({"success": False, "error": "ML model not loaded"}), 500

    profile = profile_service.get_profile()
    results = recommendation_service.get_recommendations(text, profile, top_k=10)

    return jsonify({"success": True, "results": results})

@app.route("/api/recommendations", methods=["GET"])
def api_get_recommendations():
    """Get current recommendations for the user."""
    profile = profile_service.get_profile()
    interest_text = " ".join(profile.get("skills", [])) + " " + profile.get("career_goal", "")

    if not ML_LOADED:
        return jsonify({"success": False, "error": "ML model not loaded"}), 500

    results = recommendation_service.get_recommendations(interest_text, profile, top_k=10)
    return jsonify({"success": True, "results": results})

@app.route("/api/skill-gaps", methods=["GET"])
def api_skill_gaps():
    """Get skill gap analysis for current profile."""
    profile = profile_service.get_profile()
    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )
    levels = skill_gap.get_skill_levels_for_career(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )
    return jsonify({
        "success": True,
        "gaps": gaps,
        "skill_levels": levels,
        "career": profile.get("career_goal", ""),
    })

@app.route("/api/roadmap", methods=["POST"])
def api_generate_roadmap():
    """Generate or get the personalized roadmap."""
    profile = profile_service.get_profile()

    # Get recommendations for roadmap
    interest_text = " ".join(profile.get("skills", [])) + " " + profile.get("career_goal", "")
    recommendations = None
    if ML_LOADED:
        try:
            recs = recommendation_service.get_recommendations(interest_text, profile, top_k=10)
            recommendations = recs.get("recommendations", [])
        except Exception as e:
            logger.warning(f"Could not get recommendations for roadmap: {e}")

    roadmap = roadmap_service.generate_roadmap(profile, recommendations)
    return jsonify({"success": True, "roadmap": roadmap})

@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    """Process feedback on a course."""
    data = request.get_json()
    course_name = data.get("course_name", "")
    action = data.get("action", "")

    if not course_name or not action:
        return jsonify({"success": False, "error": "Missing course_name or action"}), 400

    valid_actions = ["completed", "skip", "too_difficult", "too_easy", "interested"]
    if action not in valid_actions:
        return jsonify({"success": False, "error": f"Invalid action. Use: {valid_actions}"}), 400

    result = feedback_service.process_feedback(course_name, action)
    return jsonify({"success": True, **result})

@app.route("/api/chat", methods=["POST"])
def api_chat():
    """AI chat assistant endpoint."""
    data = request.get_json()
    question = data.get("question", "")
    if not question:
        return jsonify({"success": False, "error": "No question provided"}), 400

    profile = profile_service.get_profile()

    # Get current context
    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )

    top_rec = ""
    if ML_LOADED:
        try:
            interest_text = " ".join(profile.get("skills", [])) + " " + profile.get("career_goal", "")
            recs = recommendation_service.get_recommendations(interest_text, profile, top_k=1)
            if recs.get("recommendations"):
                top_rec = recs["recommendations"][0]["course_name"]
        except Exception:
            pass

    # Try Gemini first
    if gemini_client.is_available():
        from ai.prompts import CHAT_RESPONSE_PROMPT
        prompt = CHAT_RESPONSE_PROMPT.format(
            name=profile.get("name", "Learner"),
            skills=", ".join(profile.get("skills", [])),
            career_goal=profile.get("career_goal", ""),
            experience=profile.get("experience", ""),
            completed_courses=", ".join(profile.get("completed_courses", [])[:5]) or "None yet",
            progress=len(profile.get("completed_courses", [])),
            skill_gaps=", ".join(gaps.get("all_gaps", [])[:5]),
            top_recommendation=top_rec,
            question=question,
        )
        response = gemini_client.generate_text(prompt)
        if response:
            return jsonify({"success": True, "response": response, "source": "gemini"})

    # Fallback to rule-based chat
    response = _rule_based_chat(question, profile, gaps, top_rec)
    return jsonify({"success": True, "response": response, "source": "rule-based"})


def _rule_based_chat(question: str, profile: Dict, gaps: Dict, top_rec: str) -> str:
    """Rule-based chat fallback when Gemini is unavailable."""
    q = question.lower()

    if any(kw in q for kw in ["what should i learn", "next", "recommend", "suggest"]):
        if top_rec:
            return (
                f"Based on your profile as an aspiring {profile.get('career_goal', 'professional')}, "
                f"I recommend starting with **{top_rec}**. "
                f"You have {gaps.get('gap_count', 0)} skill gaps to address, "
                f"and this course will help close the most important one. "
                f"Your current coverage is {gaps.get('coverage_percentage', 0)}%."
            )
        return "I'd recommend building your foundational skills first. Check the Recommendations page for personalized suggestions."

    if any(kw in q for kw in ["why", "explain", "reason"]):
        if top_rec:
            meta = scoring.get_course_metadata(top_rec)
            desc = meta.get("description", "") if meta else ""
            return (
                f"The course **{top_rec}** is recommended because: "
                f"1) It addresses a skill gap critical for your {profile.get('career_goal', '')} goal. "
                f"2) It matches your {profile.get('experience', '')} experience level. "
                f"{'3) ' + desc if desc else ''}"
            )
        return "Course recommendations are based on your skill gaps, career goals, and current progress."

    if any(kw in q for kw in ["skip", "can i skip"]):
        return (
            "You can skip courses if you already know the material, but be careful — "
            "many advanced courses build on fundamentals. Check the prerequisites first."
        )

    if any(kw in q for kw in ["how long", "time", "duration"]):
        remaining = profile.get("weekly_hours", 10)
        return (
            f"With {remaining} hours per week, you can make steady progress. "
            f"Focus on one course at a time for best retention. "
            f"The roadmap is designed to be completed at your own pace."
        )

    if any(kw in q for kw in ["project", "build", "practice"]):
        return (
            "Great question! Hands-on projects are the best way to solidify learning. "
            "Each recommended course includes project suggestions. "
            "Start with small projects and gradually increase complexity."
        )

    if any(kw in q for kw in ["skill", "gap", "missing"]):
        high = gaps.get("high_priority_gaps", [])
        medium = gaps.get("medium_priority_gaps", [])
        parts = []
        if high:
            parts.append(f"High priority: {', '.join(high[:3])}")
        if medium:
            parts.append(f"Medium priority: {', '.join(medium[:3])}")
        if parts:
            return (
                f"Your current skill gaps are:\n"
                + "\n".join(parts)
                + f"\nYour coverage is {gaps.get('coverage_percentage', 0)}%. "
                "Focus on high-priority gaps first."
            )
        return "Your skill profile looks strong! Focus on filling remaining gaps and building projects."

    return (
        f"Hi {profile.get('name', 'there')}! I'm here to help with your learning journey. "
        f"You're working toward becoming a {profile.get('career_goal', 'professional')}. "
        f"Ask me about what to learn next, why a course is recommended, skill gaps, or projects to build."
    )


@app.route("/api/progress", methods=["GET"])
def api_get_progress():
    """Get user's learning progress."""
    profile = profile_service.get_profile()
    completed = profile.get("completed_courses", [])
    feedback = profile.get("feedback_history", [])

    # Calculate basic stats
    total_feedback = len(feedback)
    completed_count = len(completed)
    difficult_count = sum(1 for f in feedback if f.get("action") == "too_difficult")

    return jsonify({
        "success": True,
        "progress": {
            "completed_courses": completed,
            "completed_count": completed_count,
            "total_feedback": total_feedback,
            "difficult_courses": difficult_count,
            "feedback_history": feedback[-10:],
        }
    })

@app.route("/api/progress", methods=["POST"])
def api_update_progress():
    """Update progress for a specific course."""
    data = request.get_json()
    course_name = data.get("course_name", "")
    action = data.get("action", "")

    if not course_name or not action:
        return jsonify({"success": False, "error": "Missing data"}), 400

    result = feedback_service.process_feedback(course_name, action)
    return jsonify({"success": True, **result})


@app.route("/api/build-path", methods=["POST"])
def api_build_path():
    """Run the multi-agent pipeline (Analyst -> Architect -> Injector)."""
    data = request.get_json(silent=True) or {}
    goal = data.get("goal") or profile_service.get_profile().get("career_goal", "")
    level = data.get("level", "Beginner")
    interests = data.get("interests", "")

    if not goal:
        return jsonify({"success": False, "error": "No goal provided"}), 400

    try:
        result = build_path(goal=goal, level=level, interests=interests)
        return jsonify({"success": True, **result})
    except Exception as e:
        logger.error(f"build-path failed: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/agent-chat", methods=["POST"])
def api_agent_chat():
    """Conversational Learning Companion over a generated curriculum."""
    data = request.get_json(silent=True) or {}
    question = data.get("question", "")
    curriculum = data.get("curriculum")
    history = data.get("history", "")

    if not question:
        return jsonify({"success": False, "error": "No question provided"}), 400

    if curriculum is None:
        profile = profile_service.get_profile()
        try:
            curriculum = build_path(
                goal=profile.get("career_goal", ""),
                level=profile.get("experience", "Beginner"),
                interests=", ".join(profile.get("interests", [])),
            ).get("curriculum")
        except Exception:
            curriculum = ""

    result = run_companion(
        curriculum_json=json.dumps(curriculum) if not isinstance(curriculum, str) else curriculum,
        question=question,
        history=history,
    )
    return jsonify({"success": True, **result})


@app.route("/api/career-paths", methods=["GET"])
def api_career_paths():
    """Get available career paths."""
    paths = skill_gap.get_all_career_paths()
    return jsonify({"success": True, "career_paths": paths})


@app.route("/api/course/<course_name>", methods=["GET"])
def api_course_detail(course_name: str):
    """Get detailed info for a specific course."""
    meta = scoring.get_course_metadata(course_name)
    if not meta:
        return jsonify({"success": False, "error": "Course not found"}), 404

    profile = profile_service.get_profile()
    explanation = recommendation_service.get_course_explanation(course_name, profile)

    # Compute score
    gaps = skill_gap.analyze_gaps(
        current_skills=profile.get("skills", []),
        target_career=profile.get("career_goal", "Software Developer"),
    )
    score_info = scoring.compute_recommendation_score(
        course_name=course_name,
        skill_gaps=gaps.get("all_gaps", []),
        career_roles=[profile.get("career_goal", "Software Developer")],
        user_experience=profile.get("experience", "Intermediate"),
        completed_courses=profile.get("completed_courses", []),
    )

    return jsonify({
        "success": True,
        "course": {
            "name": course_name,
            "metadata": meta,
            "match_score": score_info["total_score"],
            "score_components": score_info["components"],
            "explanation": explanation,
        }
    })




if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
