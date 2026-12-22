# LEGACY [чат, вне DAGEngine] RepairOrchestrator._validate_failed →
# LLMExecutionEngine.run. Перехват также в chat и chat_stream.
class UserInputError(Exception):
    # LEGACY [чат] RepairOrchestrator._validate_failed передаёт сообщение при ValidationStatus.USER_ERROR.
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
