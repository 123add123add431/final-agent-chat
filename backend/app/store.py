from collections.abc import Iterable

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from .models import ChatSession, Message, utc_now


class ChatStore:
    def __init__(self, session_factory: sessionmaker[Session]):
        self.session_factory = session_factory

    def ensure_session(self, session_id: str) -> None:
        with self.session_factory.begin() as db:
            if db.get(ChatSession, session_id) is None:
                db.add(ChatSession(session_id=session_id))

    def session_exists(self, session_id: str) -> bool:
        with self.session_factory() as db:
            return db.get(ChatSession, session_id) is not None

    def list_sessions(self) -> list[str]:
        with self.session_factory() as db:
            statement = select(ChatSession.session_id).order_by(ChatSession.created_at)
            return list(db.scalars(statement))

    def get_messages(self, session_id: str, keyword: str | None = None) -> list[Message]:
        with self.session_factory() as db:
            statement = select(Message).where(Message.session_id == session_id).order_by(Message.id)
            if keyword:
                statement = statement.where(Message.content.contains(keyword))
            return list(db.scalars(statement))

    def add_round(self, session_id: str, user_content: str, assistant_content: str) -> None:
        with self.session_factory.begin() as db:
            chat_session = db.get(ChatSession, session_id)
            if chat_session is None:
                chat_session = ChatSession(session_id=session_id)
                db.add(chat_session)
                db.flush()
            now = utc_now()
            db.add_all(
                [
                    Message(session_id=session_id, role="user", content=user_content, created_at=now),
                    Message(session_id=session_id, role="assistant", content=assistant_content, created_at=now),
                ]
            )
            chat_session.updated_at = now

    def delete_session(self, session_id: str) -> bool:
        with self.session_factory.begin() as db:
            result = db.execute(delete(ChatSession).where(ChatSession.session_id == session_id))
            return result.rowcount > 0

    def history_as_dicts(self, session_id: str) -> list[dict[str, str]]:
        return [{"role": m.role, "content": m.content} for m in self.get_messages(session_id)]
