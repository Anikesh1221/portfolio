"""
Seed the seven initial projects.

Run with:
    python seed_projects.py

Uses clearly-marked placeholder URLs (YOUR_GITHUB_URL / YOUR_LIVE_DEMO_URL)
for fields that were not supplied. These are NOT valid URLs on purpose -
the API's URL validation would reject them - so this script inserts them
directly via SQLAlchemy and you MUST edit them in the admin dashboard
before they will display GitHub/Live Demo buttons correctly.

Safe to re-run: skips projects that already exist (matched by title).
"""
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Project

SEED_PROJECTS = [
    {
        "title": "Mental Health Score Prediction",
        "description": "ML prediction system using Python and FastAPI.",
        "technologies": ["Python", "Machine Learning", "FastAPI", "HTML", "CSS", "JavaScript"],
        "image_url": None,
        "github_url": None,  # TODO: replace with your real repository URL
        "live_demo_url": None,  # TODO: replace with your real deployed URL
        "featured": True,
    },
    {
        "title": "Potato Disease Detection",
        "description": "Deep learning image classifier for detecting potato plant diseases.",
        "technologies": ["Python", "Deep Learning", "CNN", "ResNet", "Flask"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": True,
    },
    {
        "title": "Credit Card Fraud Detection",
        "description": "Machine learning model to identify fraudulent credit card transactions.",
        "technologies": ["Python", "Pandas", "Scikit-learn", "Machine Learning"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": False,
    },
    {
        "title": "Movie Recommendation System",
        "description": "Content-based movie recommendation engine using NLP techniques.",
        "technologies": ["Python", "Machine Learning", "NLP", "Streamlit", "TMDB API"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": False,
    },
    {
        "title": "Sentiment Analysis",
        "description": "NLP model for classifying text sentiment.",
        "technologies": ["Python", "NLP", "Machine Learning", "Deep Learning"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": False,
    },
    {
        "title": "Customer Churn Prediction",
        "description": "Predictive model identifying customers likely to churn.",
        "technologies": ["Python", "Pandas", "Scikit-learn", "Machine Learning"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": False,
    },
    {
        "title": "Next Word Prediction",
        "description": "Deep learning language model predicting the next word in a sequence.",
        "technologies": ["Python", "NLP", "Deep Learning", "TensorFlow", "Keras"],
        "image_url": None,
        "github_url": None,
        "live_demo_url": None,
        "featured": False,
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        created = 0
        for data in SEED_PROJECTS:
            exists = db.scalar(select(Project).where(Project.title == data["title"]))
            if exists:
                continue
            db.add(Project(**data))
            created += 1
        db.commit()
        print(f"Seeded {created} new project(s). Existing projects were left untouched.")
        print("Remember to add real github_url / live_demo_url / image_url via the admin dashboard.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
