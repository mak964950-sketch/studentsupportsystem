from app.extensions import db
from app.models import Category

CATEGORY_NAMES = (
    "Academic Advising",
    "Financial Aid",
    "IT and Learning Technology",
    "Wellbeing Support",
    "Accessibility Services",
    "Other Support",
)


def seed_categories():
    existing = {name for (name,) in db.session.query(Category.name).all()}
    for name in CATEGORY_NAMES:
        if name not in existing:
            db.session.add(Category(name=name, slug=name.lower().replace(" ", "-").replace("&", "and")))
    db.session.commit()
