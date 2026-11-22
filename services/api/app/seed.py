from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine
from app.models import User

DEMO_ACCOUNTS = {
    "student-a": (UUID("00302277-1940-46de-af45-08c4c0ddfe2a"), "student"),
    "student-b": (UUID("63c14b26-7e35-40e5-b63b-b8395d3abc64"), "student"),
    "teacher": (UUID("b52e89a1-14aa-42c7-8dd2-cc06f4c5617a"), "teacher"),
}


def seed_demo(session: Session) -> None:
    records = [
        {"id": user_id, "handle": handle, "role": role, "locale": "zh"}
        for handle, (user_id, role) in DEMO_ACCOUNTS.items()
    ]
    session.execute(insert(User).values(records).on_conflict_do_nothing(index_elements=[User.id]))


if __name__ == "__main__":
    with Session(make_engine(Settings())) as session, session.begin():
        seed_demo(session)
