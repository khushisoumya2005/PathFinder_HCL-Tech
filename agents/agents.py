"""Multi-agent learning path orchestration.

Agents:
  1. Market & Skill Analyst  -> skill taxonomy (JSON)
  2. Curriculum Architect     -> sequenced modules (JSON)
  3. Context Injector         -> personalized curriculum (JSON)
  4. Learning Companion        -> conversational tutor

Each agent uses Gemini when available and falls back to a rule-based
implementation built on data/career_paths.json so the app works offline.
"""

import json
import logging
from typing import Dict, List, Optional

from ai import gemini_client
from ml import skill_gap

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Prompt builders
# --------------------------------------------------------------------------

def _analyst_prompt(goal: str, level: str) -> str:
    return f"""You are the Market & Skill Analyst Agent. Your goal is to deconstruct a user's learning goal into a precise taxonomy of required skills.

INPUT:
- Goal: "{goal}"
- Current self-assessed level: {level}

TASK:
1. Identify the top 5-7 core technical skills required.
2. Identify 2-3 critical soft skills or domain knowledge required.
3. Categorize each skill as "Critical" (must-have for entry-level) or "Advanced" (nice-to-have).
4. Output as a strict JSON array of objects: {{"skill_name": "...", "category": "...", "priority": "Critical|Advanced"}}.

CONSTRAINT: Do not recommend courses yet. Only output the skill taxonomy."""


def _architect_prompt(taxonomy_json: str) -> str:
    return f"""You are the Curriculum Architect Agent. Your goal is to sequence a list of skills into a logical, step-by-step learning path.

INPUT (skill taxonomy from the Market Analyst):
{taxonomy_json}

TASK:
1. Order the skills from foundational to advanced.
2. Group them into "Modules" or "Milestones".
3. For each skill, define the prerequisite skills required before learning it.
4. Estimate the cognitive load (Low, Medium, High) for each module.

OUTPUT FORMAT: JSON array of modules:
{{"module_id": 1, "title": "...", "skills": ["..."], "prerequisites": ["..."], "cognitive_load": "..."}}

CONSTRAINT: Ensure no module requires a skill that hasn't been taught in a previous module."""


def _injector_prompt(curriculum_json: str, interests: str) -> str:
    return f"""You are the Context Injector Agent. Your goal is to personalize a standard curriculum based on the user's specific interests and hobbies.

INPUT (structured curriculum from the Curriculum Architect):
{curriculum_json}

USER INTERESTS: "{interests}"

TASK:
1. Rewrite the titles and descriptions of the modules to align with the user's interests.
2. Suggest a "Capstone Project" concept for each module that combines the technical skill with the user's interest.
   (Example: If the skill is "Python Data Structures" and interest is "Video Games", suggest "Build an inventory management system for an RPG game using Python dictionaries".)

OUTPUT: Return the updated curriculum JSON with added fields: "personalized_title", "personalized_description", and "capstone_project_idea" for each module."""


def _companion_prompt(curriculum_json: str, question: str, history: str = "") -> str:
    return f"""You are the Learning Companion. You are conversing with the user.

CONTEXT: You have access to the user's personalized path and the "Course Recommendation Engine" (which uses TF-IDF and Cosine Similarity to match reviews to courses).

USER'S PERSONALIZED PATH:
{curriculum_json}

CONVERSATION HISTORY:
{history}

TASK:
1. When suggesting a course, explicitly state WHY it was chosen based on the user's past reviews/interests and the skill gap.
2. If the user expresses confusion, generate a 3-question multiple-choice micro-assessment to test their baseline knowledge of the current topic.
3. Keep your tone encouraging, concise, and highly personalized. Never use generic corporate speak.

USER QUESTION: "{question}"

Reply as the Learning Companion."""


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _parse_json(text: Optional[str]):
    if not text:
        return None
    try:
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        return json.loads(text.strip())
    except (json.JSONDecodeError, IndexError) as e:
        logger.warning(f"Failed to parse agent JSON: {e}")
        return None


# --------------------------------------------------------------------------
# Rule-based fallbacks (offline mode)
# --------------------------------------------------------------------------

def _resolve_career(goal: str) -> Optional[str]:
    """Best-effort match of a free-form goal to a known career path key."""
    goal_norm = goal.lower().replace("become a", "").replace("become", "").strip()
    careers = list(skill_gap.get_all_career_paths().keys())
    for c in careers:
        if c.lower() == goal_norm:
            return c
    for c in careers:
        if c.lower() in goal_norm or goal_norm in c.lower():
            return c
    for c in careers:
        if any(tok in c.lower() for tok in goal_norm.split() if len(tok) > 3):
            return c
    return None


def _fallback_taxonomy(goal: str) -> List[Dict]:
    career = _resolve_career(goal)
    path = skill_gap.get_career_path(career) if career else None
    if not path:
        path = skill_gap.get_career_path("Data Scientist")
    required = path.get("required_skills", [])[:7]
    optional = path.get("optional_skills", [])[:3]
    out = []
    for s in required:
        out.append({"skill_name": s, "category": "Technical", "priority": "Critical"})
    for s in optional:
        out.append({"skill_name": s, "category": "Technical", "priority": "Advanced"})
    out.append({"skill_name": "Communication", "category": "Soft Skill", "priority": "Critical"})
    out.append({"skill_name": "Problem Solving", "category": "Soft Skill", "priority": "Critical"})
    return out


def _fallback_modules(goal: str) -> List[Dict]:
    career = _resolve_career(goal)
    path = skill_gap.get_career_path(career) if career else None
    if not path:
        path = skill_gap.get_career_path("Data Scientist")
    phases = path.get("phases", [])
    modules = []
    taught = []
    for i, phase in enumerate(phases, start=1):
        skills = phase.get("skills", [])
        prereqs = [s for s in taught if s in skills]  # approximate
        modules.append({
            "module_id": i,
            "title": phase.get("name", f"Module {i}"),
            "skills": skills,
            "prerequisites": prereqs,
            "cognitive_load": "Medium",
        })
        taught.extend(skills)
    if not modules:
        modules.append({
            "module_id": 1,
            "title": "Foundations",
            "skills": [s["skill_name"] for s in _fallback_taxonomy(goal) if s["priority"] == "Critical"],
            "prerequisites": [],
            "cognitive_load": "Medium",
        })
    return modules


def _fallback_personalize(modules: List[Dict], interests: str) -> List[Dict]:
    out = []
    for m in modules:
        m = dict(m)
        m["personalized_title"] = f"{m['title']} — for someone into {interests or 'real-world projects'}"
        m["personalized_description"] = (
            f"Master {', '.join(m['skills'])} by applying them to your interest in {interests or 'practical build projects'}."
        )
        m["capstone_project_idea"] = (
            f"Build a {interests or 'project'}-themed capstone using {m['skills'][0] if m['skills'] else 'core skills'}."
        )
        out.append(m)
    return out


# --------------------------------------------------------------------------
# Agents (Gemini-backed, with fallback)
# --------------------------------------------------------------------------

def run_analyst(goal: str, level: str) -> Dict:
    prompt = _analyst_prompt(goal, level)
    if gemini_client.is_available():
        data = gemini_client.generate_json(prompt)
        if data:
            return {"source": "gemini", "taxonomy": data}
    return {"source": "rule-based", "taxonomy": _fallback_taxonomy(goal)}


def run_architect(taxonomy: List[Dict], goal: str) -> Dict:
    prompt = _architect_prompt(json.dumps(taxonomy, indent=2))
    if gemini_client.is_available():
        data = gemini_client.generate_json(prompt)
        if data:
            return {"source": "gemini", "modules": data}
    return {"source": "rule-based", "modules": _fallback_modules(goal)}


def run_injector(modules: List[Dict], interests: str) -> Dict:
    prompt = _injector_prompt(json.dumps(modules, indent=2), interests)
    if gemini_client.is_available():
        data = gemini_client.generate_json(prompt)
        if data:
            return {"source": "gemini", "curriculum": data}
    return {"source": "rule-based", "curriculum": _fallback_personalize(modules, interests)}


def run_companion(curriculum_json: str, question: str, history: str = "") -> Dict:
    prompt = _companion_prompt(curriculum_json, question, history)
    if gemini_client.is_available():
        text = gemini_client.generate_text(prompt)
        if text:
            return {"source": "gemini", "response": text}
    base = curriculum_json or "your personalized learning path"
    return {
        "source": "rule-based",
        "response": (
            f"Great question about your path! Based on {base}, I'd focus on the next module's skills. "
            "Tell me which topic feels confusing and I'll give you a quick 3-question check-in. "
            "What would you like to tackle first?"
        ),
    }


# --------------------------------------------------------------------------
# Orchestrator
# --------------------------------------------------------------------------

def build_path(goal: str, level: str = "Beginner", interests: str = "") -> Dict:
    """Run Analyst -> Architect -> Injector and return the full curriculum."""
    analyst = run_analyst(goal, level)
    architect = run_architect(analyst["taxonomy"], goal)
    injector = run_injector(architect["modules"], interests)
    return {
        "goal": goal,
        "level": level,
        "interests": interests,
        "taxonomy": analyst["taxonomy"],
        "modules": architect["modules"],
        "curriculum": injector["curriculum"],
        "sources": {
            "analyst": analyst["source"],
            "architect": architect["source"],
            "injector": injector["source"],
        },
    }
