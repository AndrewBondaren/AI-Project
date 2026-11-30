"""Closed mock DAG envelopes. Refusals are output values, never NodeError."""
from typing import Annotated, Never, get_args
from pydantic import BaseModel, ConfigDict, GetCoreSchemaHandler, GetPydanticSchema
from pydantic_core import CoreSchema, core_schema
from app.application.engine.contracts.nodeContract import NodeContract
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from app.dataModel.lifecycle.results.errors import LifecycleFieldError, LifecycleLogicError, LifecycleSectionRefused
from tests.lifecycle.support import mixedContracts as m


def _exact_payload_schema(source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
    schema = handler(source)
    allowed = get_args(source) or (source,)

    def exact(value: object) -> object:
        if type(value) not in allowed:
            raise ValueError("node payload requires an exact declared model")
        return value

    return core_schema.json_or_python_schema(
        json_schema=core_schema.no_info_after_validator_function(exact, schema),
        python_schema=core_schema.no_info_after_validator_function(exact,
            core_schema.no_info_before_validator_function(exact, schema)),
    )


class RequestEnvelope[Q: BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: Annotated[Q, GetPydanticSchema(_exact_payload_schema)]


class OutputEnvelope[V: BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: Annotated[V, GetPydanticSchema(_exact_payload_schema)]


class CreateNodeInputA(RequestEnvelope[m.CreateRequestA]):
    pass


class CreateNodeOutputA(OutputEnvelope[m.CreateA | LifecycleFieldError | LifecycleLogicError]):
    pass


CREATEA_CONTRACT: NodeContract[CreateNodeInputA, CreateNodeOutputA, Never] = NodeContract(
    CreateNodeInputA, CreateNodeOutputA, ContractId("engine.lifecycle.test_a.prepare_create"), ContractVersion("1"), (), error_types=(),
)


class CreateNodeInputB(RequestEnvelope[m.CreateRequestB]):
    pass


class CreateNodeOutputB(OutputEnvelope[m.CreateB | LifecycleFieldError | LifecycleLogicError]):
    pass


CREATEB_CONTRACT: NodeContract[CreateNodeInputB, CreateNodeOutputB, Never] = NodeContract(
    CreateNodeInputB, CreateNodeOutputB, ContractId("engine.lifecycle.test_b.prepare_create"), ContractVersion("1"), (), error_types=(),
)


class ReplaceNodeInputA(RequestEnvelope[m.ReplaceRequestA]):
    pass


class ReplaceNodeOutputA(OutputEnvelope[m.ReplaceA | LifecycleFieldError | LifecycleLogicError]):
    pass


REPLACEA_CONTRACT: NodeContract[ReplaceNodeInputA, ReplaceNodeOutputA, Never] = NodeContract(
    ReplaceNodeInputA, ReplaceNodeOutputA, ContractId("engine.lifecycle.test_a.prepare_replacement"), ContractVersion("1"), (), error_types=(),
)


class ReplaceNodeInputB(RequestEnvelope[m.ReplaceRequestB]):
    pass


class ReplaceNodeOutputB(OutputEnvelope[m.ReplaceB | LifecycleFieldError | LifecycleLogicError]):
    pass


REPLACEB_CONTRACT: NodeContract[ReplaceNodeInputB, ReplaceNodeOutputB, Never] = NodeContract(
    ReplaceNodeInputB, ReplaceNodeOutputB, ContractId("engine.lifecycle.test_b.prepare_replacement"), ContractVersion("1"), (), error_types=(),
)


class EndNodeInputA(RequestEnvelope[m.EndRequestA]):
    pass


class EndNodeOutputA(OutputEnvelope[m.EndA | LifecycleFieldError | LifecycleLogicError]):
    pass


ENDA_CONTRACT: NodeContract[EndNodeInputA, EndNodeOutputA, Never] = NodeContract(
    EndNodeInputA, EndNodeOutputA, ContractId("engine.lifecycle.test_a.prepare_end"), ContractVersion("1"), (), error_types=(),
)


class EndNodeInputB(RequestEnvelope[m.EndRequestB]):
    pass


class EndNodeOutputB(OutputEnvelope[m.EndB | LifecycleFieldError | LifecycleLogicError]):
    pass


ENDB_CONTRACT: NodeContract[EndNodeInputB, EndNodeOutputB, Never] = NodeContract(
    EndNodeInputB, EndNodeOutputB, ContractId("engine.lifecycle.test_b.prepare_end"), ContractVersion("1"), (), error_types=(),
)


class ReactivateNodeInputA(RequestEnvelope[m.ReactivateRequestA]):
    pass


class ReactivateNodeOutputA(OutputEnvelope[m.ReactivateA | LifecycleFieldError | LifecycleLogicError]):
    pass


REACTIVATEA_CONTRACT: NodeContract[ReactivateNodeInputA, ReactivateNodeOutputA, Never] = NodeContract(
    ReactivateNodeInputA, ReactivateNodeOutputA, ContractId("engine.lifecycle.test_a.prepare_reactivate"), ContractVersion("1"), (), error_types=(),
)


class ReactivateNodeInputB(RequestEnvelope[m.ReactivateRequestB]):
    pass


class ReactivateNodeOutputB(OutputEnvelope[m.ReactivateB | LifecycleFieldError | LifecycleLogicError]):
    pass


REACTIVATEB_CONTRACT: NodeContract[ReactivateNodeInputB, ReactivateNodeOutputB, Never] = NodeContract(
    ReactivateNodeInputB, ReactivateNodeOutputB, ContractId("engine.lifecycle.test_b.prepare_reactivate"), ContractVersion("1"), (), error_types=(),
)


class SectionNodeInputAB(RequestEnvelope[m.PrepareLifecycleSectionAB]):
    pass


class SectionNodeOutputAB(OutputEnvelope[m.LifecycleSectionAB | LifecycleSectionRefused]):
    pass


SECTIONAB_CONTRACT: NodeContract[SectionNodeInputAB, SectionNodeOutputAB, Never] = NodeContract(
    SectionNodeInputAB, SectionNodeOutputAB, ContractId("engine.lifecycle.prepare_section"), ContractVersion("1"), (), error_types=(),
)

