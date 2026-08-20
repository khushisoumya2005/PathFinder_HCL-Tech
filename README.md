# LearnPath AI

Personalized learning path recommender. Built for HCLTech AMPlified AI Challenge Round 2.

## What this does

Takes your skills, career goals, and experience level, then recommends courses using a mix of ML predictions and skill gap analysis. The roadmap adapts as you complete courses.

Core components:
- TF-IDF + LinearSVC model for course prediction and similarity matching
- Skill gap analysis that compares your skills to career requirements
- Weighted scoring: skill gap 35%, career relevance 25%, ML similarity 20%, difficulty fit 10%, prerequisite fit 10%
- Roadmap generation that respects course prerequisites
- Optional Gemini integration for natural language features (falls back to rule-based)

## Setup

```bash
cd learnpath-ai

# install deps
pip install -r requirements.txt

# optional: for Gemini AI features
copy .env.example .env
# add your GEMINI_API_KEY to .env

# run it
python app.py
```

Open http://127.0.0.1:5000

## Structure

```
learnpath-ai/
  app.py                    # Flask entry point
  train.csv                 # Training data (109,776 reviews)
  test.csv                  # Test data
  vectorizer.joblib         # Trained TF-IDF vectorizer
  classifier.joblib         # Trained LinearSVC classifier
  train_model.py            # Retrain the model
  requirements.txt

  ml/
    recommender.py          # ML model wrapper
    skill_gap.py            # Skill gap analysis
    scoring.py              # Hybrid scoring
    roadmap.py              # Roadmap generation

  ai/
    gemini_client.py        # Gemini API with fallback
    prompts.py              # Prompt templates
    profile_parser.py       # NLP profile extraction

  services/
    profile_service.py      # Profile CRUD
    recommendation_service.py  # Orchestrates ML + scoring
    roadmap_service.py      # Roadmap management
    feedback_service.py     # User feedback processing

  data/
    course_metadata.csv     # Course info for 80 courses
    skills.json             # Skill definitions
    career_paths.json       # Career path requirements
    prerequisites.json      # Course prerequisites
    profiles/               # User profiles (JSON)

  templates/                # HTML (Jinja2)
  static/css/style.css
  static/js/app.js, dashboard.js, roadmap.js
```

## How the ML model works

The original model from `model_pathFinder (1).py` is kept as-is in `ml/recommender.py`:

1. Loads `vectorizer.joblib` and `classifier.joblib` at startup
2. Uses LinearSVC to predict the most relevant course for any input text
3. Finds similar training reviews via cosine similarity on TF-IDF vectors
4. Feeds scores into the hybrid scoring engine

Final recommendations combine ML predictions with skill gap analysis, career relevance, and difficulty matching (scores 0-100%).

## API Routes

| Endpoint | Method | What it does |
|----------|--------|-------------|
| `/` | GET | Landing page |
| `/dashboard` | GET | Dashboard |
| `/profile` | GET | Profile page |
| `/recommendations` | GET | Recommendations |
| `/skills` | GET | Skill gap analysis |
| `/roadmap` | GET | Learning path |
| `/assistant` | GET | AI chat |
| `/onboarding` | GET | Multi-step onboarding |
| `/api/profile` | GET/POST | Get/update profile |
| `/api/analyze-profile` | POST | Parse natural language to profile |
| `/api/recommend` | POST | Get ML recommendations |
| `/api/recommendations` | GET | Current recommendations |
| `/api/skill-gaps` | GET | Skill gap data |
| `/api/roadmap` | POST | Generate roadmap |
| `/api/feedback` | POST | Submit course feedback |
| `/api/chat` | POST | AI assistant chat |
| `/api/progress` | GET | Learning progress |

## Gemini API (optional)

Works fine without it. To enable natural language features:

1. Get key from https://aistudio.google.com/apikey
2. Add to `.env`: `GEMINI_API_KEY=your_key_here`
3. Restart

Without Gemini, rule-based fallbacks handle profile parsing and chat.

## Try it out

1. Open http://127.0.0.1:5000
2. Click "Get Started" or "Explore Demo"
3. In onboarding, type something like: "I am an AIML student. I know Python, SQL and basic ML. I want to become a Data Scientist and prefer hands-on projects."
4. The AI extracts your profile automatically
5. View skill gap analysis and recommendations
6. Open Learning Path to see your roadmap
7. Mark courses as completed and watch it adapt
8. Ask the AI assistant "What should I learn next?"

## Tech

- Python, Flask
- scikit-learn (TF-IDF + LinearSVC), joblib
- HTML5, CSS3, vanilla JS
- Gemini API (optional)
- pandas, numpy
