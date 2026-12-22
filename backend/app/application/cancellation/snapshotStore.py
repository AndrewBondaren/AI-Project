# TODO(B2/B2-L33): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.cancellation.typed.snapshotStore.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from app.application.cancellation.sessionSnapshot import SessionSnapshot


# LEGACY [вне чата] Прежнее хранилище по session_id. Используется при удалении сессии.
class SnapshotStore:

    # LEGACY [чат] Создание snapshot_store при импорте модуля.
    def __init__(self):
        self._snapshots: dict[str, SessionSnapshot] = {}

    # LEGACY [вне чата] Сохранение из старого цикла при отмене удалено с L30.
    def save(self, snapshot: SessionSnapshot) -> None:
        self._snapshots[snapshot.session_id] = snapshot

    # LEGACY [вне чата] Чтение снимка из чата при отмене и resume снято.
    def load(self, session_id: str) -> SessionSnapshot | None:
        return self._snapshots.get(session_id)

    # LEGACY [вне чата] delete_session удаляет снимок при удалении сессии.
    def delete(self, session_id: str) -> None:
        self._snapshots.pop(session_id, None)


# LEGACY [вне чата] api.routes.sessions очищает запись при удалении сессии.
snapshot_store = SnapshotStore()
