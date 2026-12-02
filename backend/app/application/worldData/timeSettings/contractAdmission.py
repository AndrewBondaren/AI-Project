"""Time composition admission, before any registry mutation."""
from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.check import CommandContractCheck, CommandContractCheckResult, CommandUnionDeclaration
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand


class TimeContractAdmissionError(Exception):
    def __init__(self, result: CommandContractCheckResult) -> None:
        self.result = result
        super().__init__("Time command contract admission failed")


def admit_time_contracts() -> None:
    result = CommandContractVerifier().staticUnionVerify(CommandContractCheck(
        declarations=(CommandUnionDeclaration(TimeSettingsCommand),),
    ))
    if not result.ok:
        raise TimeContractAdmissionError(result)
