"""Prompt templates for Gemini AI interactions."""


PROFILE_EXTRACTION_PROMPT = """You are a learning profile parser. Extract structured information from the user's natural language description.

User input: "{user_input}"

Extract the following fields and return ONLY a valid JSON object (no other text):
{{
  "name": "string (extract name if mentioned, otherwise 'Learner')",
  "experience": "Beginner|Intermediate|Advanced",
  "skills": ["list", "of", "skills", "mentioned"],
  "interests": ["list", "of", "learning", "interests"],
  "career_goal": "string (target career or role)",
  "learning_preference": "Video-based|Project-based|Reading|Mixed",
  "weekly_hours": number (if mentioned, otherwise 10)
}}

Rules:
- Infer experience from context clues (student = Beginner/Intermediate, professional = Intermediate/Advanced)
- Extract ALL skills mentioned, even indirectly
- Infer interests from the context
- If learning preference is not explicit, default to "Mixed"
- Return ONLY the JSON object, nothing else"""


RECOMMENDATION_EXPLANATION_PROMPT = """You are an AI learning advisor. Explain why a course is recommended for a specific learner.

Course: {course_name}
Course description: {course_description}
Course skill: {course_skill}
Course difficulty: {course_difficulty}
Match score: {match_score}%

Learner profile:
- Current skills: {current_skills}
- Career goal: {career_goal}
- Experience level: {experience}
- Learning preference: {preference}

Skill gap analysis:
- Missing skills: {missing_skills}

Generate a concise, friendly explanation (3-4 sentences) for why this course is recommended. Focus on:
1. How it addresses a skill gap
2. How it connects to their career goal
3. Why the difficulty level is appropriate
4. How it fits their learning preference

Return ONLY the explanation text, no JSON or formatting."""


CHAT_RESPONSE_PROMPT = """You are LearnPath AI assistant, a friendly learning advisor.

Learner profile:
- Name: {name}
- Skills: {skills}
- Career goal: {career_goal}
- Experience: {experience}
- Completed courses: {completed_courses}
- Current progress: {progress}%

Recent skill gaps: {skill_gaps}
Top recommendation: {top_recommendation}

User question: "{question}"

Rules:
- Answer based ONLY on the learner's actual profile and progress
- Be specific and reference their actual skills and goals
- Keep responses concise (2-4 sentences)
- If asked about what to learn next, reference their actual skill gaps
- If asked why something is recommended, explain the connection to their goals
- Be encouraging and supportive
- Do NOT make up information not in the profile

Return your response as plain text."""


ONBOARDING_LOADING_PROMPT = """Generate 4 short, encouraging loading messages for a learning platform onboarding flow.

The user described themselves as: "{user_input}"

Generate messages like these (customize for this user):
1. "Analyzing your profile..."
2. "Identifying skill gaps..."
3. "Finding relevant learning resources..."
4. "Building your personalized roadmap..."

Return ONLY a JSON array of 4 strings, nothing else."""


ROADMAP_EXPLANATION_PROMPT = """You are an AI learning advisor. Explain a learning roadmap phase.

Career goal: {career}
Phase: {phase_name}
Courses in this phase: {courses}
User's current skills: {current_skills}

Write a brief explanation (2-3 sentences) of:
1. What this phase covers
2. Why it's important for their career goal
3. What they'll be able to do after completing it

Return ONLY the explanation text."""


SKILL_GAP_EXPLANATION_PROMPT = """You are an AI career advisor. Explain skill gaps to a learner.

Learner: {name}
Career goal: {career_goal}
Current skills: {current_skills}
Skill gaps: {skill_gaps}
Priority levels: {priority_info}

Write a brief, encouraging explanation (3-4 sentences) about:
1. Why these skills are important for their goal
2. The priority order
3. How filling these gaps will advance their career

Return ONLY the explanation text."""
