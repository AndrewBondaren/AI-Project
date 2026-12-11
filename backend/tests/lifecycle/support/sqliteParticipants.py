"""Local variant-A persistence; existing mock predicates, real borrowed SQLite scopes."""
from dataclasses import dataclass
from pydantic import TypeAdapter
from app.dataModel.patch.changes.patchData import PatchData
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext, SnapshotValidationContext
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.patch.results.sectionResult import SectionAccepted, SectionApplyReceipt
from app.dataModel.lifecycle.storage.acceptedChanges import AcceptedChangesQuery
from app.dataModel.lifecycle.publication.appendResult import LifecycleAppended
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from tests.lifecycle.support import mixedContracts as m
from tests.lifecycle.support.acceptedContracts import AcceptedChangesResultAB
from tests.lifecycle.support.domainSections import TestDomainSectionA, TestDomainSectionB, MockSubjectObservationA, MockSubjectObservationB
from tests.lifecycle.support.lifecycleParticipant import MockLifecycleParticipant
from tests.lifecycle.support.subjectParticipant import MockSubjectParticipant
from tests.lifecycle.support.snapshotContracts import MockLifecycleSectionRefused, MockSubjectSectionRefused
from tests.lifecycle.support.snapshotContracts import MockSectionUnion


@dataclass(frozen=True)
class _PayloadRow:
    payload: str


class SqliteMockRows:
    def __init__(self, access: ScopedSqliteAccess) -> None:
        self.access = access

    async def initialize(self, scope: CommitScope) -> None:
        self.access.registry.check(scope, True)
        await self.access.all_rows(scope, _PayloadRow, """CREATE TABLE IF NOT EXISTS test_lifecycle_sections
            (snapshot_id TEXT NOT NULL, section_key TEXT NOT NULL, payload TEXT NOT NULL,
             PRIMARY KEY(snapshot_id, section_key))""")

    async def read(self, publication: WorldPublicationRef, scope: CommitReadScope) -> tuple[str, ...]:
        if publication.snapshot_head is None:
            self.access.registry.check(scope)
            return ()
        rows = await self.access.all_rows(scope, _PayloadRow, """WITH RECURSIVE lineage(snapshot_id, depth) AS (
            SELECT snapshot_id, 0 FROM world_snapshots WHERE snapshot_id=? AND world_uid=?
            UNION ALL
            SELECT parent.snapshot_id, lineage.depth+1 FROM lineage
            JOIN world_snapshots child ON child.snapshot_id=lineage.snapshot_id
            JOIN world_snapshots parent ON parent.snapshot_id=child.parent_snapshot_id
            WHERE parent.world_uid=?
        ) SELECT payload FROM lineage JOIN test_lifecycle_sections USING(snapshot_id)
          ORDER BY depth DESC, section_key""",
            (publication.snapshot_head.snapshot_id, publication.world_uid, publication.world_uid))
        return tuple(row.payload for row in rows)

    async def append(self, section: m.LifecycleSectionAB | TestDomainSectionA | TestDomainSectionB,
                     target: WorldSnapshotRef, scope: CommitScope) -> None:
        self.access.registry.check(scope, True)
        await self.access.all_rows(scope, _PayloadRow, """INSERT INTO test_lifecycle_sections(snapshot_id,section_key,payload)
            VALUES (?,?,?) RETURNING payload""",
            (target.snapshot_id, section.header.key, section.model_dump_json()))


def borrowed(scope: CommitReadScope) -> CommitScope:
    # SQLite's issued token implements both interfaces; authority remains in registry.check.
    if not isinstance(scope, CommitScope):
        raise TypeError("expected an issued SQLite token")
    return scope


class SqliteMockLifecycle:
    def __init__(self, rows: SqliteMockRows) -> None:
        self.rows = rows

    async def participant(self, publication: WorldPublicationRef, scope: CommitReadScope,
                          writer: CommitScope | None = None) -> MockLifecycleParticipant:
        sections = tuple(TypeAdapter[MockSectionUnion](MockSectionUnion).validate_json(payload)
                         for payload in await self.rows.read(publication, scope))
        transitions = tuple(p.prepared.transition for section in sections
                            if isinstance(section, m.LifecycleSectionAB) for p in section.patches)
        states = {p.after.entity: p.after for transition in transitions for p in transition.participants}
        return MockLifecycleParticipant(scope=borrowed(scope) if writer is None else writer,
            read_scope=scope, publication=publication, states=tuple(states.values()), transitions=transitions)

    async def lookup_accepted_changes(self, request: AcceptedChangesQuery, *, scope: CommitReadScope) -> AcceptedChangesResultAB:
        return await (await self.participant(request.publication, scope)).lookup_accepted_changes(request, scope=scope)

    async def read_for_section(self, section: m.LifecycleSectionAB, *, publication: WorldPublicationRef,
                               scope: CommitReadScope) -> tuple[m.CaptureA | m.CaptureB, ...]:
        return await (await self.participant(publication, scope)).read_for_section(section, publication=publication, scope=scope)

    def bind(self, scope: CommitScope) -> "SqliteMockLifecycleWriter":
        self.rows.access.registry.check(scope, True)
        return SqliteMockLifecycleWriter(self, scope)


class SqliteMockLifecycleWriter:
    def __init__(self, owner: SqliteMockLifecycle, scope: CommitScope) -> None:
        self.owner, self.scope = owner, scope

    async def append(self, section: m.LifecycleSectionAB, *, expected: WorldPublicationRef,
                     target: WorldSnapshotRef) -> LifecycleAppended | MockLifecycleSectionRefused:
        participant = await self.owner.participant(expected, self.scope.read_scope, self.scope)
        result = await participant.append(section, expected=expected, target=target)
        if isinstance(result, LifecycleAppended) and result.changed:
            fresh = tuple(patch for patch in section.patches if patch.header.ref in result.changed)
            if tuple(patch.header.ref for patch in fresh) != result.changed:
                raise ValueError("Lifecycle changed refs must be an ordered subset of native patches")
            persisted = m.LifecycleSectionAB(header=section.header, patches=fresh,
                domain_evidence=section.domain_evidence)
            await self.owner.rows.append(persisted, target, self.scope)
        return result


class SqliteMockSubject(MockSubjectParticipant):
    def __init__(self, rows: SqliteMockRows) -> None:
        self.rows = rows

    async def participant(self, publication: WorldPublicationRef, scope: CommitReadScope,
                          writer: CommitScope | None = None) -> MockSubjectParticipant:
        sections = tuple(TypeAdapter[MockSectionUnion](MockSectionUnion).validate_json(payload)
                         for payload in await self.rows.read(publication, scope))
        observations: list[MockSubjectObservationA | MockSubjectObservationB] = []
        for section in sections:
            if isinstance(section, TestDomainSectionA):
                observations.extend(MockSubjectObservationA(entity=m.entity, slot=m.slot, value=m.after)
                                    for p in section.patches for m in p.mutations)
            elif isinstance(section, TestDomainSectionB):
                observations.extend(MockSubjectObservationB(entity=m.entity, slot=m.slot, value=m.after)
                                    for p in section.patches for m in p.mutations)
        return MockSubjectParticipant(scope=borrowed(scope) if writer is None else writer,
            read_scope=scope, publication=publication,
            observations=tuple({(o.entity, o.slot): o for o in observations}.values()))

    async def validate[S: DomainSection[PatchData]](self, section: TestDomainSectionA | TestDomainSectionB,
            context: SnapshotValidationContext[S]) -> SectionAccepted | MockSubjectSectionRefused:
        return await (await self.participant(context.expected_world, context.read_scope)).validate(section, context)

    async def apply[S: DomainSection[PatchData]](self, section: TestDomainSectionA | TestDomainSectionB,
            context: SnapshotApplyContext[S]) -> SectionApplyReceipt | MockSubjectSectionRefused:
        participant = await self.participant(context.validation.expected_world, context.scope.read_scope, context.scope)
        result = await participant.apply(section, context)
        if isinstance(result, SectionApplyReceipt) and result.changed:
            await self.rows.append(section, context.world_snapshot, context.scope)
        return result
