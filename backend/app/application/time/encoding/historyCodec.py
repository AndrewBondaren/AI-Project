"""Original patch codec; docs/tz_time.md#representation-и-диагностика-history."""

from app.application.encoding.boundedCanonicalDecode import decode_bounded, validate_decode_limits
from app.application.time.encoding.manifest import TIME_SECTION_SCHEMA
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.time.changes.section import TimeAdvancePatch
from app.encoding.canonicalCodec import CanonicalEncodingError, encode


class TimeHistoryCodec:
    def __init__(self, limits: DecodeLimits) -> None:
        validate_decode_limits(limits)
        self._limits = limits

    def encode(self, patch: TimeAdvancePatch) -> bytes:
        if type(patch) is not TimeAdvancePatch:
            raise TypeError("expected concrete TimeAdvancePatch")
        checked = TimeAdvancePatch.model_validate(patch, strict=True)
        payload = encode(checked, TIME_SECTION_SCHEMA)
        if self.decode(payload) != checked:
            raise CanonicalEncodingError("history round-trip differs from original patch")
        return payload

    def decode(self, payload: bytes) -> TimeAdvancePatch:
        return decode_bounded(payload, TimeAdvancePatch, TIME_SECTION_SCHEMA, limits=self._limits)
