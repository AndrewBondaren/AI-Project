"""Exact standard metadata support for shared UID aliases."""

import unittest
from typing import Annotated

from pydantic import StringConstraints
from pydantic.types import Strict

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.identity.uid import EntityUid


type UidAlias = EntityUid


class CustomStrict(Strict):
    pass


class SharedScalarMetadataTests(unittest.TestCase):
    def test_standard_metadata_and_aliases(self):
        for annotation in (EntityUid, UidAlias, tuple[UidAlias, ...], Annotated[str, Strict(), StringConstraints(min_length=1)]):
            with self.subTest(annotation=annotation):
                issues = []
                CommandContractVerifier._inspect(annotation, (), set(), lambda *issue: issues.append(issue))
                self.assertEqual(issues, [])

    def test_opaque_and_substituted_metadata(self):
        for metadata in (object(), CustomStrict()):
            with self.subTest(metadata=metadata):
                issues = []
                CommandContractVerifier._inspect(Annotated[str, metadata], (), set(), lambda *issue: issues.append(issue))
                self.assertEqual([issue[2] for issue in issues], ["opaque annotation metadata"])
