# LEGACY [вне чата] RepairOrchestrator._validate_failed поднимает эту ошибку.
# Маршруты чата больше не вызывают старый repair.
class UserInputError(Exception):
    # LEGACY [чат] RepairOrchestrator._validate_failed передаёт сообщение при ValidationStatus.USER_ERROR.
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
