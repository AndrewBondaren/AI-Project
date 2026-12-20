"""Kinds recorded in the Snapshot publication journal."""

from enum import StrEnum

from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind


class CaptureOperationKind(StrEnum):
    SOURCE_CAPTURE = "source_capture"


type JournalOperationKind = OperationKind | CaptureOperationKind
