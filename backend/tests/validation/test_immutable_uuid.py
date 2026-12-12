from dataclasses import dataclass
import unittest
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.dataModel.engine.dag.identity import ExecutionId, InvocationId
from app.dataModel.validation.immutableValue import validate_immutable
from app.dataModel.worldPack.read.pinnedManifest import ManifestPinRead


@dataclass(frozen=True)
class FrozenRecord:
    value: object


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True)
    values: tuple[UUID, ...]


class MutableUUID(UUID):
    notes: list[str]

    def __init__(self):
        super().__init__(int=1)
        self.notes = []

    def __setattr__(self, name: str, value: object) -> None:
        object.__setattr__(self, name, value)


class ImmutableUUIDTests(unittest.TestCase):
    def test_exact_uuid_and_nested_records(self):
        value = UUID(int=1)
        pin = ManifestPinRead(store_id=value, execution_id=ExecutionId("execution"), invocation_id=InvocationId("root/probe"),
                              logical_read_key="manifest", pin_id="pin", world_uid="world", max_bytes=64)
        for payload in (value, (value,), frozenset((value,)), FrozenRecord((value,)),
                        FrozenModel(values=(value,)), pin):
            with self.subTest(payload=type(payload)):
                validate_immutable(payload)
        with self.assertRaises(TypeError):
            setattr(value, "int", 2)

    def test_mutable_subclass_and_unsupported_values_rejected(self):
        subclass = MutableUUID()
        subclass.notes.append("mutable")
        self.assertEqual(subclass.notes, ["mutable"])
        for value in (subclass, [], {}, set(), object(), float("nan")):
            for payload in (value, (value,), FrozenRecord(value)):
                with self.subTest(value=type(value), container=type(payload)):
                    with self.assertRaises(ValueError):
                        validate_immutable(payload)
