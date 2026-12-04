"""Complete owning annotation matching; callbacks must never run here."""
import unittest
from typing import Annotated, Any, Literal
from pydantic import AfterValidator, BeforeValidator, BaseModel, ConfigDict, Field

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.application.commandContracts.inspection.payloadInspector import PayloadInspector
from app.application.commandContracts.support.annotationSupportCompiler import AnnotationSupportCompiler
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport, RegistryKeyAnnotationSupport
from app.dataModel.registryKey import RegistryKey
from app.dataModel.annotationPolicy import StrictOnWire, WireFieldPolicy
from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.commandContracts.check import CommandContractCheck, CommandUnionDeclaration
from tests.commandContracts.test_command_union_admission import Kind, Other


class Owner(BaseModel):
    opaque: Any


def callback(value):
    raise AssertionError("static inspection executed callback")


def other(value):
    raise AssertionError("static inspection executed callback")


other.__name__ = callback.__name__
type Key[R] = Annotated[RegistryKey[R], AfterValidator(callback)]
type Alias = Key[Owner]


class Payload(BaseModel):
    model_config = ConfigDict(revalidate_instances="always")
    direct: Key[Owner]
    nested: tuple[Key[Owner], ...]
    wire: StrictOnWire[Key[Owner]]


type SupportedCommands = Annotated[
    CommandEnvelope[Literal[Kind.CREATE], Payload] | CommandEnvelope[Literal[Kind.UPDATE], Other],
    Field(discriminator="kind"),
]


class AnnotationSupportTests(unittest.TestCase):
    def test_public_facade_uses_prepared_support(self):
        request = CommandContractCheck((CommandUnionDeclaration(SupportedCommands),))
        support = CommandAnnotationSupport((RegistryKeyAnnotationSupport(Key[Owner]), RegistryKeyAnnotationSupport(StrictOnWire[Key[Owner]])))
        self.assertTrue(CommandContractVerifier(annotation_support=support).staticUnionVerify(request).ok)
        self.assertFalse(CommandContractVerifier().staticUnionVerify(request).ok)
        duplicate = CommandAnnotationSupport((RegistryKeyAnnotationSupport(Key[Owner]), RegistryKeyAnnotationSupport(Alias)))
        with self.assertRaises(ValueError):
            CommandContractVerifier(annotation_support=duplicate)

    def verifier(self, *annotations):
        return AnnotationSupportCompiler().prepare(CommandAnnotationSupport(tuple(RegistryKeyAnnotationSupport(a) for a in annotations)))

    def inspect(self, verifier, annotation):
        issues = []
        PayloadInspector.inspect(annotation, (), set(), lambda *issue: issues.append(issue), supported=verifier.signatures)
        return issues

    def test_alias_fields_and_containers(self):
        verifier = self.verifier(Key[Owner], StrictOnWire[Key[Owner]])
        self.assertEqual(self.inspect(verifier, Payload), [])
        self.assertEqual(self.inspect(verifier, Alias), [])
        self.assertTrue(self.inspect(self.verifier(), Payload))

    def test_complete_form_not_callback_permission(self):
        verifier = self.verifier(Key[Owner])
        forms = (StrictOnWire[Key[Owner]],
                 Annotated[RegistryKey[Owner], AfterValidator(other)],
                 Annotated[RegistryKey[Owner], BeforeValidator(callback)],
                 Annotated[str, AfterValidator(callback)],
                 Key[Any],
                 Annotated[RegistryKey[Owner], AfterValidator(callback), AfterValidator(callback)])
        for form in forms:
            with self.subTest(form=form):
                self.assertTrue(self.inspect(verifier, form))
        wire = self.verifier(StrictOnWire[Key[Owner]])
        reversed_form = Annotated[RegistryKey[Owner], WireFieldPolicy.STRICT_ON_WIRE, AfterValidator(callback)]
        self.assertTrue(self.inspect(wire, reversed_form))

    def test_configuration_rejects_duplicates_and_open_forms(self):
        with self.assertRaises(ValueError):
            self.verifier(Key[Owner], Alias)
        for form in (Key[Any], Key, Annotated[str, AfterValidator(callback)], RegistryKey[Owner]):
            with self.subTest(form=form), self.assertRaises((TypeError, ValueError)):
                self.verifier(form)
        with self.assertRaises(TypeError):
            CommandAnnotationSupport([])
