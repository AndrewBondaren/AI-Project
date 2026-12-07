"""Typed availability through real registry/BLOB/SQLite staging into Snapshot."""
import asyncio
from pathlib import Path
import unittest
from unittest.mock import patch
from app.application.artifacts.verificationErrors import ArtifactContentUnavailable, ArtifactVerificationUnavailable
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.dataModel.artifacts.lifecycle.holders import OperationHolder
from app.dataModel.artifacts.verification import ArtifactVerificationCode as Code, ArtifactVerificationFailure
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode
from tests.snapshotCore.support.fixtures import live_database, run_async
from tests.snapshotCore.storage.artifacts.test_staging import SqliteBlobFixture


class VerificationFailureTests(unittest.TestCase):
    def test_real_content_failures_and_snapshot_mapping(self):
        async def check():
            async with live_database() as bundle:
                fixture = SqliteBlobFixture(bundle)
                lease = await fixture.open("verification")
                holder = OperationHolder(lease=lease)
                ref = await fixture.stager.stage(lease, b"data")
                self.assertEqual((await fixture.service.verify(ref, holder)).ref, ref)
                for code in (Code.MISSING_CONTENT, Code.CORRUPT_CONTENT):
                    path = fixture.backend._path(ref)
                    path.unlink()
                    if code is Code.CORRUPT_CONTENT:
                        path.write_bytes(b"wrong")
                    with self.assertRaises(ArtifactVerificationUnavailable) as caught:
                        await fixture.service.verify(ref, holder)
                    failure = caught.exception.failure
                    self.assertEqual((failure.ref, failure.holder, failure.code), (ref, holder, code))
                    self.assertEqual(ArtifactVerificationFailure.model_validate_json(failure.model_dump_json()), failure)
                    self.assertIsInstance(caught.exception.__cause__, ArtifactContentUnavailable)
                    if code is Code.MISSING_CONTENT:
                        self.assertIsInstance(caught.exception.__cause__.__cause__, FileNotFoundError)
                    with self.assertRaises(_SnapshotValidationRefused) as refused:
                        await SnapshotArtifactVerifier(fixture.service).verify(ref, holder)
                    self.assertEqual(refused.exception.diagnostics[0].code, SnapshotApplyCode.ARTIFACT_UNAVAILABLE)
                    self.assertIsInstance(refused.exception.__cause__, ArtifactVerificationUnavailable)
                    if not path.exists():
                        path.write_bytes(b"data")
        run_async(check())

    def test_owning_sites_and_infrastructure_are_distinct(self):
        async def check():
            async with live_database() as bundle:
                fixture = SqliteBlobFixture(bundle)
                lease = await fixture.open("verification")
                holder = OperationHolder(lease=lease)
                ref = await fixture.stager.stage(lease, b"data")
                for owner, method, code in ((fixture.catalog, "is_sealed", Code.NOT_SEALED),
                                            (fixture.holders, "is_held", Code.NOT_HELD)):
                    with patch.object(owner, method, return_value=False):
                        with self.assertRaises(ArtifactVerificationUnavailable) as caught:
                            await fixture.service.verify(ref, holder)
                        self.assertIs(caught.exception.failure.code, code)
                for method, failure in (("verify", ValueError("backend bug")),
                                         ("verify", PublicationInfrastructureError("invariant")),
                                         ("verify", asyncio.CancelledError())):
                    with patch.object(fixture.backend, method, side_effect=failure):
                        with self.assertRaises(type(failure)) as caught:
                            await SnapshotArtifactVerifier(fixture.service).verify(ref, holder)
                        self.assertIs(caught.exception, failure)
                for failure in (PermissionError("denied"), OSError("device failure")):
                    with patch.object(Path, "open", side_effect=failure):
                        with self.assertRaises(type(failure)) as caught:
                            await SnapshotArtifactVerifier(fixture.service).verify(ref, holder)
                        self.assertIs(caught.exception, failure)
                with patch("app.storage.artifacts.blobBackend.os.fsync", side_effect=FileNotFoundError("fsync")):
                    with self.assertRaises(FileNotFoundError):
                        await fixture.service.verify(ref, holder)
                unsupported = type(ref)(kind=ref.kind, format_key=ref.format_key, format_version=2,
                    content_hash=ref.content_hash, nbytes=ref.nbytes, row_count=ref.row_count)
                with self.assertRaises(ArtifactContentUnavailable) as caught:
                    await fixture.service._registry.verify(unsupported)
                self.assertIs(caught.exception.code, Code.UNSUPPORTED_FORMAT)
        run_async(check())
