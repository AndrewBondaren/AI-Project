"""Test-only SQL_ROWS binding with real stage/lease authority and physical rows."""
import sqlite3
import unittest
from unittest.mock import create_autospec
from app.application.artifacts.contracts.formatBackend import ArtifactBackend, ArtifactFormatContract
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.staging.artifactInputAdmission import ArtifactInputAdmission
from app.application.artifacts.staging.artifactOpenPipeline import ArtifactStageOpenPipeline
from app.application.artifacts.staging.artifactStageWriter import ArtifactStageWriter
from app.application.artifacts.staging.artifactReservationVerifier import ArtifactReservationVerifier
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.artifacts.references import ArtifactKind, ArtifactFormatRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput, StageRecoveryInput
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from tests.snapshotCore.support.fixtures import live_database, run_async
from tests.snapshotCore.support.artifactFixtures import adapters, preparing
from tests.snapshotCore.support.fakeSection import FakePrepared


class RowsBackend(ArtifactBackend[FakePrepared]):
    def __init__(self, leases):
        self.leases = leases
        self.seen = None
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute("CREATE TABLE body (hash TEXT, ordinal INTEGER, value INTEGER)")
        self._contract = ArtifactFormatContract(
            key=RegistryKey[ArtifactFormatRegistry]("test.rows"), kind=ArtifactKind.SQL_ROWS,
            supported_versions=frozenset({1}), content_model=FakePrepared,
            encode=lambda value: value.model_dump_json().encode(),
            decode=lambda data, version: FakePrepared.model_validate_json(data),
            row_count=lambda value: len(value.values))

    @property
    def contract(self):
        return self._contract

    @property
    def write_admission(self):
        return self.leases

    async def write(self, reservation, content):
        async with self.leases.writer(reservation):
            self.seen = content
            self.connection.executemany("INSERT INTO body VALUES (?,?,?)",
                ((reservation.ref.content_hash, index, value) for index, value in enumerate(content.values)))
            self.connection.commit()

    async def verify(self, ref):
        from app.encoding.canonicalCodec import content_digest
        values = tuple(row[0] for row in self.connection.execute(
            "SELECT value FROM body WHERE hash=? ORDER BY ordinal", (ref.content_hash,)))
        encoded = self.contract.encode(FakePrepared(values=values))
        if (content_digest(encoded).hex(), len(encoded), len(values)) != (ref.content_hash, ref.nbytes, ref.row_count):
            raise ValueError("physical rows differ from descriptor")

    async def delete(self, ref):
        self.connection.execute("DELETE FROM body WHERE hash=?", (ref.content_hash,))
        self.connection.commit()


class AuthorizedStageRouteTests(unittest.TestCase):
    def test_sql_rows_route_and_foreign_store_rejection(self):
        async def check():
            async with live_database() as bundle, live_database() as foreign:
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                drain = SqliteStageExecutionDrain(scopes.access)
                leases = SqliteArtifactLeases(scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=drain)
                attempts = SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=drain)
                foreign_catalog, _ = adapters(foreign)
                foreign_attempts = SqliteStageAttemptStore(foreign_catalog._scopes, foreign[-1], foreign_catalog,
                    stage_drain=SqliteStageExecutionDrain(foreign_catalog._scopes.access))
                backend = RowsBackend(leases)
                try:
                    registry = ArtifactFormatRegistryBinding()
                    registry.register(backend.contract, backend)
                    verifier = ArtifactReservationVerifier(registry, leases)
                    log = create_autospec(ArtifactLifecycleLog, instance=True)
                    with self.assertRaises(PublicationInfrastructureError):
                        ArtifactStageWriter(backend.contract, registry, catalog, leases, log,
                            attempts=foreign_attempts, verifier=verifier)
                    self.assertIsNone(backend.seen)
                    lease = await preparing(bundle)
                    builder = ArtifactDescriptorBuilder(backend.contract, 1, registry)
                    content = FakePrepared(values=(2, 5))
                    prepared = builder.prepare(content)
                    binding = StageBinding(stage_id="sql-route", lease=lease, artifact=prepared.descriptor)
                    allowed = await attempts.begin(StageBeginInput(binding=binding))
                    writer = ArtifactStageWriter(backend.contract, registry, catalog, leases, log,
                        attempts=attempts, verifier=verifier)
                    pipeline = ArtifactStageOpenPipeline(ArtifactInputAdmission(backend.contract), builder, writer)
                    request = ArtifactAuthorizedStageInput[FakePrepared](permit=allowed.permit, prepared=prepared)
                    result = await pipeline.stage(request)
                    self.assertIs(request.prepared, prepared)
                    self.assertIs(backend.seen, content)
                    self.assertEqual(result, prepared.descriptor)
                    self.assertTrue(await catalog.is_sealed(result))
                    outcome = await attempts.recover(StageRecoveryInput(binding=binding, generation=1))
                    self.assertEqual(outcome.kind, "confirmed")
                    async with scopes.read_scope() as read:
                        self.assertTrue(await drain.is_drained(read, lease.operation_id))
                    log.emit.assert_called_once()
                finally:
                    backend.connection.close()
        run_async(check())
