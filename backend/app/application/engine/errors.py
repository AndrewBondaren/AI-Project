# LEGACY [вне DAGEngine] Единственный вызов удалён вместе со старым RepairOrchestrator.
# В приложении больше нет импортов этой ошибки.
class UserInputError(Exception):
    # LEGACY [вне DAGEngine] Сохраняет сообщение прежнего отказа ValidationStatus.USER_ERROR.
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
