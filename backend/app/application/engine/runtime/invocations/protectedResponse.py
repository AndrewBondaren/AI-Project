"""Local round trip of the resolver's result. Durable response binding belongs to the stop protocol."""

from dataclasses import dataclass

from pydantic import BaseModel, TypeAdapter

from app.application.engine.contracts.executionBindings import ResolveResult
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.invocations.valueProjection import ProjectedValue, Variants, fingerprint, project, project_text
from app.dataModel.engine.dag.identity import ExecutionId
from app.dataModel.engine.dag.invocations.projection import ProjectionFormat
from app.dataModel.engine.dag.invocations.record import CompletedOutcome, FailedOutcome
from app.dataModel.fields.validatedFieldPath import ModelIdentity


def response_codec[O: BaseModel](expected: type[O]) -> TypeAdapter[ResolveResult[O]]:
    return TypeAdapter[ResolveResult[O]](ResolveResult[expected])


def _address(execution_id: ExecutionId, outcome: type[CompletedOutcome] | type[FailedOutcome]) -> tuple[ExecutionId, str, str]:
    model = ModelIdentity.of(outcome)
    return execution_id, model.module, model.qualname


@dataclass(frozen=True)
class _ResponseProjection:
    model: ModelIdentity
    ok: bool
    data: ProjectedValue | None
    error: str | None

    @property
    def variants(self) -> Variants:
        return self.data.variants if self.data is not None else ()

    def digest(self, execution_id: ExecutionId, format: ProjectionFormat) -> str:
        data = self.data.data if self.data is not None else None
        return fingerprint(format, _address(execution_id, CompletedOutcome),
                           (self.model.module, self.model.qualname, self.ok, data, self.error))


def _projection[O: BaseModel](result: ResolveResult[O], expected: type[O]) -> _ResponseProjection:
    if (type(result) is not ResolveResult or type(result.ok) is not bool
            or (result.error is not None and type(result.error) is not str)):
        raise ValueError("unexpected protected response shape")
    model = ModelIdentity.of(expected)
    data = None if result.data is None else project(result.data, expected)
    return _ResponseProjection(model, result.ok, data, result.error)


@dataclass(frozen=True)
class ProtectedResponse[O: BaseModel]:
    execution_id: ExecutionId
    response_type: type[O]
    wire: str
    digest: str
    format: ProjectionFormat
    variants: Variants

    @classmethod
    def encode(cls, execution_id: ExecutionId, result: ResolveResult[O], expected: type[O],
               format: ProjectionFormat) -> "ProtectedResponse[O]":
        format = ProjectionFormat.model_validate(format)
        source = _projection(result, expected)
        digest = source.digest(execution_id, format)
        codec = response_codec(expected)
        wire = codec.dump_json(result).decode()
        if _projection(codec.validate_json(wire), expected) != source or _projection(result, expected) != source:
            raise ValueError("response codec changed protected result")
        return cls(execution_id, expected, wire, digest, format, source.variants)

    def decode(self, execution_id: ExecutionId, wire: str, expected: type[O]) -> ResolveResult[O]:
        if execution_id != self.execution_id or expected is not self.response_type or wire != self.wire:
            raise RestoreFailure("protected response binding changed")
        try:
            result = response_codec(expected).validate_json(wire)
            restored = _projection(result, expected)
            if restored.variants != self.variants or restored.digest(execution_id, self.format) != self.digest:
                raise ValueError("changed response projection")
            return result
        except Exception as exc:
            raise RestoreFailure("invalid protected response") from exc


@dataclass(frozen=True)
class ProtectedFailure:
    execution_id: ExecutionId
    digest: str
    format: ProjectionFormat

    @classmethod
    def capture(cls, execution_id: ExecutionId, diagnostic: str, format: ProjectionFormat) -> "ProtectedFailure":
        format = ProjectionFormat.model_validate(format)
        return cls(execution_id, fingerprint(format, _address(execution_id, FailedOutcome), project_text(diagnostic)), format)

    def verify(self, execution_id: ExecutionId, diagnostic: str) -> None:
        if type(diagnostic) is not str or self != self.capture(execution_id, diagnostic, self.format):
            raise RestoreFailure("protected failure diagnostic changed")
