# TODO(B2/B2-L33): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.cancellation.typed.snapshotStore.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from app.application.cancellation.sessionSnapshot import SessionSnapshot


# LEGACY [чат, вне DAGEngine] Общий экземпляр для LLMExecutionEngine, ChatService и маршрутов chat и sessions.
class SnapshotStore:

    # LEGACY [чат] Создание snapshot_store при импорте модуля.
    def __init__(self):
        self._snapshots: dict[str, SessionSnapshot] = {}

    # LEGACY [чат] LLMExecutionEngine.run при CancelledError сохраняет снимок по session_id.
    def save(self, snapshot: SessionSnapshot) -> None:
        self._snapshots[snapshot.session_id] = snapshot

    # LEGACY [чат] ChatService.handle_message читает после отмены, chat_stream при resume.
    def load(self, session_id: str) -> SessionSnapshot | None:
        return self._snapshots.get(session_id)

    # LEGACY [чат] chat_stream очищает при новом запросе и успехе, delete_session при удалении сессии.
    def delete(self, session_id: str) -> None:
        self._snapshots.pop(session_id, None)


# LEGACY [чат, вне DAGEngine] EngineWiring.llm_engine, api.routes.chat и api.routes.sessions используют один экземпляр.
snapshot_store = SnapshotStore()
