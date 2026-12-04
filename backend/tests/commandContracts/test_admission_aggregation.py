"""Complete ordered schema diagnostics across fields, branches and declarations."""
import unittest

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.check import CommandContractCheck, CommandUnionDeclaration
from app.dataModel.commandContracts.issues import (
    CommandContractIssueCode as Code, CommandSchemaFieldSegment as Field,
    CommandSchemaIndexSegment as Index, CommandSchemaSegmentKind as Kind,
)
from tests.commandContracts.test_command_union_admission import BrokenCommands, UnsupportedCommands, Untagged


def request() -> CommandContractCheck:
    return CommandContractCheck((CommandUnionDeclaration(BrokenCommands),
                                CommandUnionDeclaration(UnsupportedCommands),
                                CommandUnionDeclaration(Untagged)))


class AggregationTests(unittest.TestCase):
    def test_complete_ordered_diagnostics(self):
        check = request()
        branch = Index(kind=Kind.BRANCH, index=0)
        command = Field(kind=Kind.FIELD, name="command")
        names = tuple(item.name for item in check.declarations)
        expected = (
            (names[0], Code.PAYLOAD_REVALIDATION_REQUIRED, (branch, command, Field(kind=Kind.FIELD, name="nested"))),
            (names[0], Code.OPEN_TYPE, (branch, command, Field(kind=Kind.FIELD, name="open_value"))),
            (names[1], Code.UNSUPPORTED_SCHEMA, (branch, command, Field(kind=Kind.FIELD, name="opaque"))),
            (names[1], Code.OPEN_TYPE, (branch, command, Field(kind=Kind.FIELD, name="untyped"))),
            (names[2], Code.UNTAGGED_RECORD_UNION, ()),
            (names[2], Code.INVALID_DISCRIMINATOR, (branch,)),
            (names[2], Code.INVALID_DISCRIMINATOR, (Index(kind=Kind.BRANCH, index=1),)),
        )
        verifier = CommandContractVerifier()
        for _ in range(3):
            result = verifier.staticUnionVerify(check)
            self.assertFalse(result.ok)
            self.assertEqual(tuple((i.declaration_name, i.code, i.schema_path) for i in result.issues), expected)
