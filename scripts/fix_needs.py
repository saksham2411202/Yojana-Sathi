"""Fix needs category labels by removing SAMPLE - prefix."""
from app.db.session import SessionLocal
from sqlalchemy import text


def fix_needs() -> None:
    db = SessionLocal()
    try:
        db.execute(
            text(
                """
                UPDATE needs SET label = '{"en":"Healthcare & Medical","hi":"स्वास्थ्य एवं चिकित्सा"}'::jsonb WHERE slug = 'health';
                UPDATE needs SET label = '{"en":"Education & Scholarships","hi":"शिक्षा एवं छात्रवृत्ति"}'::jsonb WHERE slug = 'education';
                UPDATE needs SET label = '{"en":"Agriculture & Farming","hi":"कृषि एवं किसानी"}'::jsonb WHERE slug = 'farming';
                """
            )
        )
        db.commit()
        print("Successfully updated needs labels.")
    finally:
        db.close()


if __name__ == "__main__":
    fix_needs()

