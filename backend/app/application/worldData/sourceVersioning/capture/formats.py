"""Canonical Source formats for the G0 capture and its collection bodies."""

from app.application.encoding.boundedCanonicalDecode import decode_bounded
from app.application.worldData.sourceVersioning.encoding.sourceProofSchemaV1 import SOURCE_PROOF_SCHEMA_V1
from app.dataModel.artifacts.references import ArtifactFormatKey, ArtifactKind, ArtifactRef
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.patch.values import FormatVersion
from app.dataModel.registryKey import RegistryKey
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceCollection import SourceCollectionBody
from app.encoding.canonicalCodec import CanonicalCodec, content_digest


CAPTURE: ArtifactFormatKey = RegistryKey("source.capture")
COLLECTION: ArtifactFormatKey = RegistryKey("source.collection")
WITNESS: ArtifactFormatKey = RegistryKey("source.capture-witness")
CODEC = CanonicalCodec(SOURCE_PROOF_SCHEMA_V1)


def decode_body[T: (SourceCapture, SourceCollectionBody, SourceCaptureWitness)](
    payload: bytes, expected: type[T], limits: DecodeLimits,
) -> T:
    return decode_bounded(payload, expected, SOURCE_PROOF_SCHEMA_V1, limits=limits)


def witness_rows(witness: SourceCaptureWitness) -> int:
    SourceCaptureWitness.model_validate(witness, strict=True)
    return 1


def decode_witness(payload: bytes, version: FormatVersion, *, limits: DecodeLimits) -> SourceCaptureWitness:
    if type(version) is not int or version != 1:
        raise ValueError("unsupported source.capture-witness version")
    return decode_body(payload, SourceCaptureWitness, limits)


def witness_ref(witness: SourceCaptureWitness) -> ArtifactRef:
    rows = witness_rows(witness)
    payload = CODEC.encode(witness)
    return ArtifactRef(kind=ArtifactKind.SQL_ROWS, format_key=WITNESS, format_version=1,
                       content_hash=content_digest(payload).hex(), nbytes=len(payload), row_count=rows)
