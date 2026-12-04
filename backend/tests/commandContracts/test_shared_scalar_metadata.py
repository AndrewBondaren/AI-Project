"""Exact standard metadata support for shared UID aliases."""

import unittest
from typing import Annotated, Any, TypeVar

from pydantic import BaseModel, StringConstraints
from pydantic.types import Strict

from app.application.commandContracts.inspection.payloadInspector import PayloadInspector
from app.dataModel.identity.uid import EntityUid
from app.dataModel.registryKey import RegistryKey


type UidAlias = EntityUid


class RegistryOwner(BaseModel):
    value: Any


class GenericOwner[T](BaseModel):
    value: T


class CustomKey(RegistryKey[RegistryOwner]):
    pass


type OwnerAlias = RegistryOwner
type KeyAlias[R] = RegistryKey[R]
type HiddenAny = Any
type Wrapped[T] = tuple[T, ...]


class CustomStrict(Strict):
    pass


class SharedScalarMetadataTests(unittest.TestCase):
    def test_registry_owner_is_nominal_not_payload(self):
        for annotation in (RegistryKey[RegistryOwner], RegistryKey[OwnerAlias], KeyAlias[RegistryOwner], RegistryKey[GenericOwner[Wrapped[int]]]):
            with self.subTest(annotation=annotation):
                issues = []
                PayloadInspector.inspect(annotation, (), set(), lambda *issue: issues.append(issue))
                self.assertEqual(issues, [])

    def test_registry_owner_rejects_open_and_foreign_forms(self):
        for annotation in (RegistryKey, RegistryKey[Any], RegistryKey[TypeVar('T')], RegistryKey[str], CustomKey, RegistryKey[GenericOwner], RegistryKey[GenericOwner[Any]], RegistryKey[GenericOwner[HiddenAny]], RegistryKey[GenericOwner[Wrapped[HiddenAny]]], RegistryKey[GenericOwner[GenericOwner[Any]]]):
            with self.subTest(annotation=annotation):
                issues = []
                PayloadInspector.inspect(annotation, (), set(), lambda *issue: issues.append(issue))
                self.assertTrue(issues)

    def test_standard_metadata_and_aliases(self):
        for annotation in (EntityUid, UidAlias, tuple[UidAlias, ...], Annotated[str, Strict(), StringConstraints(min_length=1)]):
            with self.subTest(annotation=annotation):
                issues = []
                PayloadInspector.inspect(annotation, (), set(), lambda *issue: issues.append(issue))
                self.assertEqual(issues, [])

    def test_opaque_and_substituted_metadata(self):
        for metadata in (object(), CustomStrict()):
            with self.subTest(metadata=metadata):
                issues = []
                PayloadInspector.inspect(Annotated[str, metadata], (), set(), lambda *issue: issues.append(issue))
                self.assertEqual([issue[2] for issue in issues], ["opaque annotation metadata"])
