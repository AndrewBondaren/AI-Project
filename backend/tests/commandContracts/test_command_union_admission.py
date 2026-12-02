"""Runtime and schema admission regressions for command contracts."""

import unittest
import typing
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, RootModel, TypeAdapter, ValidationError, BeforeValidator, ValidationInfo, field_validator, model_validator

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.commandContracts.check import CommandContractCheck, CommandUnionDeclaration, PythonUnionValue
from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.issues import CommandContractIssueCode as Code
from app.dataModel.commandContracts.issues import (
    CommandContractIssue, CommandSchemaSegment, CommandSchemaFieldSegment,
    CommandSchemaIndexSegment, CommandSchemaSegmentKind as SegmentKind,
)
from app.dataModel.annotationPolicy import EnumWire
from pydantic import GetCoreSchemaHandler, PlainValidator, PydanticUserError
from pydantic_core import CoreSchema, core_schema


class Kind(StrEnum):
    CREATE = "create"
    UPDATE = "update"


class Payload(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    values: tuple[int, ...]


class Other(Payload):
    pass


type Create = CommandEnvelope[Literal[Kind.CREATE], Payload]
type Update = CommandEnvelope[Literal[Kind.UPDATE], Other]
type Commands = Annotated[CommandEnvelope[Literal[Kind.CREATE], Payload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type Untagged = CommandEnvelope[Literal[Kind.CREATE], Payload] | CommandEnvelope[Literal[Kind.UPDATE], Other]
type Items[T] = tuple[T, ...]


class Recursive(Payload):
    children: tuple['Recursive', ...] = ()
    generic_values: Items[int] = ()


class Unchecked(BaseModel):
    value: int


class Broken(Payload):
    nested: Unchecked
    open_value: object


type RecursiveCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], Recursive] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type BrokenCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], Broken] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type Duplicate = Annotated[CommandEnvelope[Literal[Kind.CREATE], Payload] | CommandEnvelope[Literal[Kind.CREATE], Other], Field(discriminator="kind")]
type Wide = Annotated[CommandEnvelope[Kind, Payload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type Aliased = Annotated[Create | Update, Field(discriminator="kind")]


class RootPayload(RootModel[tuple[int, ...]]):
    model_config = ConfigDict(frozen=True, strict=True, revalidate_instances="always")


type RootCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], RootPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


def untouched(value: object) -> object:
    raise AssertionError("static verification executed a value validator")


class Unsupported(Payload):
    opaque: Annotated[int, BeforeValidator(untouched)]
    untyped: typing.Any


type UnsupportedCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], Unsupported] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]

type Inner[T] = tuple[T, ...]
type Outer[T] = Inner[tuple[T, ...]]


if typing.TYPE_CHECKING:
    class MissingCommandUnionReviewType(Payload):
        pass


class NestedAliases(Payload):
    x: Outer[int]


class Incomplete(Payload):
    unresolved: 'MissingCommandUnionReviewType'
    unchecked: Unchecked
    open_value: object


type NestedCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], NestedAliases] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type WrappedCommands = Annotated[Untagged, Field(discriminator="kind")]
type IncompleteCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], Incomplete] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


class OpaqueEnumWire(EnumWire):
    def __get_pydantic_core_schema__(self, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.any_schema()


type Hidden = Annotated[int, OpaqueEnumWire()]


class HiddenPayload(Payload):
    hidden: Hidden


type HiddenCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], HiddenPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type ConflictingDiscriminators = Annotated[Untagged, Field(discriminator="kind"), Field(discriminator="other")]
type CorrectedDiscriminator = Annotated[Untagged, Field(discriminator="other"), Field(discriminator="kind")]
opaque_field = Field(discriminator="kind")
opaque_field.metadata.append(PlainValidator(untouched))
type OpaqueFieldCommands = Annotated[Untagged, opaque_field]


class OpaqueEnumBase(StrEnum):
    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.any_schema()


class OpaqueEnum(OpaqueEnumBase):
    VALUE = "value"


class EnumPayload(Payload):
    choice: OpaqueEnum


class EmptyTuplePayload(Payload):
    empty: tuple[()]


class Box[T](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, revalidate_instances="always")
    value: T


type BoxAlias[T] = Box[T]
type TupleBoxAlias[T] = Box[tuple[T, ...]]


class BoxPayload(Payload):
    box: BoxAlias[int]
    tuple_box: TupleBoxAlias[int]


class OpenBoxPayload(Payload):
    box: Box


class Node[T](BaseModel):
    model_config = ConfigDict(revalidate_instances="always", strict=True, frozen=True)
    value: T
    children: tuple['Node[T]', ...] = ()


type NodeAlias[T] = Node[T]


class NodePayload(Payload):
    node: NodeAlias[int]


class BrokenNode[T](BaseModel):
    model_config = ConfigDict(revalidate_instances="always", strict=True, frozen=True)
    value: T
    children: tuple['BrokenNode[T]', ...] = ()
    unchecked: Unchecked


type BrokenNodeAlias[T] = BrokenNode[T]


class BrokenNodePayload(Payload):
    node: BrokenNodeAlias[int]


type NodeCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], NodePayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type BrokenNodeCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], BrokenNodePayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


type BoxCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], BoxPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type OpenBoxCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], OpenBoxPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


class AddressPayload(Payload):
    mixed: tuple[int | object, ...]
    box: BoxAlias[object]


type AddressCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], AddressPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


type EmptyTupleCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], EmptyTuplePayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


type Seq[T] = tuple[T, ...]
type RecursiveSeq[T] = tuple[T, RecursiveSeq[T] | None]
type IndirectRecursiveSeq[T] = Seq[IndirectRecursiveSeq[T]]


class FiniteAliasPayload(Payload):
    nested: Seq[Seq[int]]
    deeper: Seq[Seq[Seq[int]]]


class RecursiveAliasPayload(Payload):
    nested: RecursiveSeq[int]
    indirect: IndirectRecursiveSeq[int]


type EnumCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], EnumPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type FiniteAliasCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], FiniteAliasPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]
type RecursiveAliasCommands = Annotated[CommandEnvelope[Literal[Kind.CREATE], RecursiveAliasPayload] | CommandEnvelope[Literal[Kind.UPDATE], Other], Field(discriminator="kind")]


def payload_path(*names: str) -> tuple[CommandSchemaSegment, ...]:
    return (
        CommandSchemaIndexSegment(kind=SegmentKind.BRANCH, index=0),
        CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="command"),
        *(CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name=name) for name in names),
    )


class CommandUnionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.verifier = CommandContractVerifier()
        self.declaration = CommandUnionDeclaration(Commands)

    def test_static_and_runtime(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((self.declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(self.declaration, PythonUnionValue({"kind": "create", "command": {"values": (1, 2)}}))
        self.assertIs(type(value), CommandEnvelope[Literal[Kind.CREATE], Payload])
        self.assertEqual(value.command.values, (1, 2))

    def test_json_tuple_and_python_list(self) -> None:
        adapter = TypeAdapter(Commands)
        value = adapter.validate_json('{"kind":"create","command":{"values":[1,2]}}', strict=True)
        self.assertEqual(value.command.values, (1, 2))
        with self.assertRaises(ValidationError):
            self.verifier.runtimeUnionVerify(self.declaration, PythonUnionValue({"kind": "create", "command": {"values": [1, 2]}}))

    def test_foreign_subclass_and_forged(self) -> None:
        for payload in (Other(values=(1,)), Payload.model_construct(values=("bad",)), Payload(values=(1,)).model_copy(update={"values": ("bad",)})):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                self.verifier.runtimeUnionVerify(self.declaration, PythonUnionValue({"kind": "create", "command": payload}))
        wrong = CommandEnvelope[Literal[Kind.UPDATE], Other](kind=Kind.UPDATE, command=Other(values=(1,)))
        with self.assertRaises(ValidationError):
            CommandEnvelope[Literal[Kind.CREATE], Payload].model_validate(wrong)

    def test_invalid_values(self) -> None:
        for value in ({}, {"kind": None}, {"kind": "unknown"}, {"kind": "create", "command": {"values": (1,)}, "extra": 1}):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.verifier.runtimeUnionVerify(self.declaration, PythonUnionValue(value))

    def test_schema_diagnostics(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(Untagged),)))
        self.assertFalse(result.ok)
        self.assertEqual(result.issues[0].code, "untagged_record_union")

    def test_recursive_and_generic(self) -> None:
        declaration = CommandUnionDeclaration(RecursiveCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        forged = Recursive.model_construct(values=(1,), children=(Recursive.model_construct(values=("bad",)),))
        with self.assertRaises(ValidationError):
            self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": forged}))

    def test_independent_diagnostics(self) -> None:
        request = CommandContractCheck((CommandUnionDeclaration(BrokenCommands), CommandUnionDeclaration(Untagged)))
        result = self.verifier.staticUnionVerify(request)
        self.assertEqual([issue.code for issue in result.issues[:3]], [Code.PAYLOAD_REVALIDATION_REQUIRED, Code.OPEN_TYPE, Code.UNTAGGED_RECORD_UNION])
        self.assertEqual(result.issues[0].schema_path, payload_path("nested"))
        self.assertEqual(result, self.verifier.staticUnionVerify(request))

    def test_metadata_admission(self) -> None:
        with self.assertRaises(ValueError):
            CommandContractCheck(())
        with self.assertRaises(ValueError):
            CommandContractCheck((self.declaration, self.declaration))

    def test_runtime_does_not_call_static(self) -> None:
        class RuntimeOnly(CommandContractVerifier):
            def staticUnionVerify(self, request: CommandContractCheck):
                raise AssertionError("static traversal called")
        RuntimeOnly().runtimeUnionVerify(self.declaration, PythonUnionValue({"kind": "create", "command": {"values": (1,)}}))

    def test_duplicate_and_wide_tags(self) -> None:
        for declaration in (CommandUnionDeclaration(Duplicate), CommandUnionDeclaration(Wide)):
            result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
            self.assertIn(Code.INVALID_DISCRIMINATOR, [issue.code for issue in result.issues])

    def test_branch_aliases_and_root_model(self) -> None:
        for declaration in (CommandUnionDeclaration(Aliased), CommandUnionDeclaration(RootCommands)):
            result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
            self.assertTrue(result.ok, result.issues)

    def test_exact_envelope_and_forgery(self) -> None:
        envelope = CommandEnvelope[Literal[Kind.CREATE], Payload]

        class SubEnvelope(envelope):
            pass

        for value in (SubEnvelope(kind=Kind.CREATE, command=Payload(values=(1,))), envelope.model_construct(kind=Kind.CREATE, command=Payload.model_construct(values=("bad",))), envelope(kind=Kind.CREATE, command=Payload(values=(1,))).model_copy(update={"kind": "unknown"})):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.verifier.runtimeUnionVerify(self.declaration, PythonUnionValue(value))

    def test_roundtrip_order(self) -> None:
        adapter = TypeAdapter(tuple[Commands, ...])
        values = (CommandEnvelope[Literal[Kind.UPDATE], Other](kind=Kind.UPDATE, command=Other(values=(2,))), CommandEnvelope[Literal[Kind.CREATE], Payload](kind=Kind.CREATE, command=Payload(values=(1,))))
        restored = adapter.validate_json(adapter.dump_json(values), strict=True)
        self.assertEqual(restored, values)
        self.assertEqual(tuple(type(value) for value in restored), tuple(type(value) for value in values))

    def test_unsupported_and_any_without_value_execution(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(UnsupportedCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA, Code.OPEN_TYPE])

    def test_json_preserves_context_and_validates_payload_once(self) -> None:
        calls: list[tuple[str, str, object]] = []
        context = {"authorized": True}

        class ContextPayload(Payload):
            @field_validator("values")
            @classmethod
            def require_context(cls, value: tuple[int, ...], info: ValidationInfo) -> tuple[int, ...]:
                calls.append(("field", info.mode, info.context))
                if info.context is not context:
                    raise ValueError("context lost")
                return value

            @model_validator(mode="after")
            def observe_model(self, info: ValidationInfo) -> typing.Self:
                calls.append(("model", info.mode, info.context))
                return self

        envelope = CommandEnvelope[Literal[Kind.CREATE], ContextPayload]
        value = envelope.model_validate_json('{"kind":"create","command":{"values":[1,2]}}', context=context)
        self.assertEqual(value.command.values, (1, 2))
        self.assertEqual(calls, [("field", "json", context), ("model", "json", context)])
        with self.assertRaises(ValidationError):
            envelope.model_validate_json('{"kind":"create","command":{"values":[1,2]}}')

    def test_nested_generic_alias_substitution(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(NestedCommands),)))
        self.assertTrue(result.ok, result.issues)

    def test_alias_inside_annotated(self) -> None:
        declaration = CommandUnionDeclaration(WrappedCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "update", "command": {"values": (1,)}}))
        self.assertIs(type(value.command), Other)

    def test_incomplete_model_keeps_independent_errors(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(IncompleteCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA, Code.PAYLOAD_REVALIDATION_REQUIRED, Code.OPEN_TYPE])
        self.assertEqual([issue.schema_path for issue in result.issues], [payload_path(name) for name in ("unresolved", "unchecked", "open_value")])

    def test_alias_metadata_schema_hook_is_rejected(self) -> None:
        declaration = CommandUnionDeclaration(HiddenCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA])
        self.assertEqual(result.issues[0].schema_path, payload_path("hidden"))
        sentinel = object()
        self.assertIs(HiddenPayload.model_validate({"values": (), "hidden": sentinel}).hidden, sentinel)

    def test_effective_discriminator_uses_pydantic_merge(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(ConflictingDiscriminators),)))
        self.assertFalse(result.ok)
        self.assertTrue(all(issue.code is Code.INVALID_DISCRIMINATOR for issue in result.issues))
        with self.assertRaises(PydanticUserError):
            TypeAdapter(ConflictingDiscriminators)
        corrected = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(CorrectedDiscriminator),)))
        self.assertFalse(corrected.ok)
        with self.assertRaises(PydanticUserError):
            TypeAdapter(CorrectedDiscriminator)

    def test_field_info_nested_metadata_is_rejected(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(OpaqueFieldCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA])
        with self.assertRaises(TypeError):
            TypeAdapter(OpaqueFieldCommands)

    def test_enum_schema_hook_is_rejected(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(EnumCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA])
        self.assertEqual(result.issues[0].schema_path, payload_path("choice"))
        sentinel = object()
        self.assertIs(EnumPayload.model_validate({"values": (), "choice": sentinel}).choice, sentinel)

    def test_finite_repeated_alias_is_not_a_cycle(self) -> None:
        declaration = CommandUnionDeclaration(FiniteAliasCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "nested": ((1,),), "deeper": (((2,),),)}}))
        self.assertIs(type(value.command), FiniteAliasPayload)

    def test_recursive_alias_still_refused(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(RecursiveAliasCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.UNSUPPORTED_SCHEMA, Code.UNSUPPORTED_SCHEMA])

    def test_root_payload_json_roundtrip(self) -> None:
        envelope = CommandEnvelope[Literal[Kind.CREATE], RootPayload]
        value = envelope(kind=Kind.CREATE, command=RootPayload((1, 2)))
        adapter = TypeAdapter(RootCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(RootCommands),)))
        self.assertTrue(result.ok, result.issues)
        restored = adapter.validate_json(adapter.dump_json(value), strict=True)
        self.assertIs(type(restored), envelope)
        self.assertIs(type(restored.command), RootPayload)
        self.assertEqual(restored, value)
        with self.assertRaises(ValidationError):
            adapter.validate_json('{"kind":"create","command":["bad"]}', strict=True)
        with self.assertRaises(ValidationError):
            adapter.validate_python({"kind": "create", "command": [1, 2]}, strict=True)

    def test_empty_tuple_is_closed(self) -> None:
        declaration = CommandUnionDeclaration(EmptyTupleCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "empty": ()}}))
        adapter = TypeAdapter(EmptyTupleCommands)
        self.assertEqual(adapter.validate_json(adapter.dump_json(value), strict=True), value)
        for empty in ((1,), []):
            with self.subTest(empty=empty), self.assertRaises(ValidationError):
                self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "empty": empty}}))

    def test_model_generic_alias_substitution(self) -> None:
        declaration = CommandUnionDeclaration(BoxCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "box": {"value": 1}, "tuple_box": {"value": (2,)}}}))
        self.assertIsInstance(value.command, BoxPayload)
        if isinstance(value.command, BoxPayload):
            self.assertIs(type(value.command.box), Box[int])
            self.assertIs(type(value.command.tuple_box), Box[tuple[int, ...]])
        with self.assertRaises(ValidationError):
            self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "box": {"value": "bad"}, "tuple_box": {"value": (2,)}}}))

    def test_unbound_model_generic_still_rejected(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(OpenBoxCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.OPEN_TYPE])

    def test_recursive_generic_model_alias(self) -> None:
        declaration = CommandUnionDeclaration(NodeCommands)
        result = self.verifier.staticUnionVerify(CommandContractCheck((declaration,)))
        self.assertTrue(result.ok, result.issues)
        value = self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "node": {"value": 1, "children": ({"value": 2},)}}}))
        adapter = TypeAdapter(NodeCommands)
        restored = adapter.validate_json(adapter.dump_json(value), strict=True)
        self.assertEqual(restored, value)
        self.assertIsInstance(restored.command, NodePayload)
        if isinstance(restored.command, NodePayload):
            self.assertIs(type(restored.command.node.children[0]), Node[int])
        with self.assertRaises(ValidationError):
            self.verifier.runtimeUnionVerify(declaration, PythonUnionValue({"kind": "create", "command": {"values": (), "node": {"value": 1, "children": ({"value": "bad"},)}}}))

    def test_recursive_generic_model_keeps_later_field_checks(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(BrokenNodeCommands),)))
        self.assertEqual([issue.code for issue in result.issues], [Code.PAYLOAD_REVALIDATION_REQUIRED])
        self.assertEqual(result.issues[0].schema_path, payload_path("node", "unchecked"))

    def test_schema_issue_serialization(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(BrokenCommands),)))
        for issue in result.issues:
            self.assertEqual(CommandContractIssue.model_validate_json(issue.model_dump_json()), issue)
        self.assertEqual(result.issues[0].model_dump(mode="json")["schema_path"], [
            {"kind": "branch", "index": 0}, {"kind": "field", "name": "command"},
            {"kind": "field", "name": "nested"},
        ])
        root = CommandContractIssue(code=Code.OPEN_TYPE, declaration_name="test.Commands", schema_path=(), message="open declaration")
        self.assertEqual(CommandContractIssue.model_validate_json(root.model_dump_json()), root)

    def test_schema_address_distinguishes_type_arguments_and_branches(self) -> None:
        result = self.verifier.staticUnionVerify(CommandContractCheck((CommandUnionDeclaration(AddressCommands),)))
        paths = tuple(issue.schema_path for issue in result.issues)
        self.assertIn(payload_path("mixed") + (
            CommandSchemaIndexSegment(kind=SegmentKind.TYPE_ARGUMENT, index=0),
            CommandSchemaIndexSegment(kind=SegmentKind.BRANCH, index=1),
        ), paths)
        self.assertIn(payload_path("box") + (CommandSchemaIndexSegment(kind=SegmentKind.PARAMETER, index=0),), paths)

    def test_schema_segment_admission(self) -> None:
        for data in ({"kind": "field", "name": ""}, {"kind": "branch", "name": "x"}, {"kind": "field", "name": "x", "extra": 1}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                CommandSchemaFieldSegment.model_validate(data)
        for data in ({"kind": "branch", "index": -1}, {"kind": "branch", "index": True}, {"kind": "field", "index": 0}, {"kind": "items", "index": 0}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                CommandSchemaIndexSegment.model_validate(data)
        for update in ({"declaration_name": ""}, {"message": ""}, {"schema_path": ("branch", 0)}):
            issue_data: dict[str, object] = {"code": Code.OPEN_TYPE, "declaration_name": "test.Commands", "schema_path": (), "message": "open"}
            issue_data.update(update)
            with self.subTest(update=update), self.assertRaises(ValidationError):
                CommandContractIssue.model_validate(issue_data)


if __name__ == "__main__":
    unittest.main()
