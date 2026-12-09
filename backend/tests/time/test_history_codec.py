"""Bounded original-patch representation, without a public history read route."""

import unittest
from dataclasses import replace

from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.encoding.canonicalCodec import CanonicalEncodingError
from tests.time.publicApplyFixture import TIME_TEST_BINDING
from tests.time.test_public_apply import batch


class HistoryCodecTests(unittest.TestCase):
    def test_roundtrip_and_bounded_rejections(self):
        publication = WorldPublicationRef(world_uid="w1", publication_id="initial", pack_hash="d" * 64,
            snapshot_head=None, active_timeline_id="t1", gameplay_started=True)
        patch = batch(publication).sections[0].patches[0]
        codec = TimeHistoryCodec(TIME_TEST_BINDING.limits)
        data = codec.encode(patch)
        self.assertEqual(codec.decode(data), patch)
        for corrupt in (b"", data[:-1], data + b"extra"):
            with self.assertRaises(CanonicalEncodingError):
                codec.decode(corrupt)
        small = TimeHistoryCodec(replace(TIME_TEST_BINDING.limits, max_bytes=1))
        with self.assertRaises(CanonicalEncodingError):
            small.encode(patch)
        with self.assertRaises(CanonicalEncodingError):
            small.decode(data)
        with self.assertRaises(ValueError):
            TimeHistoryCodec(replace(TIME_TEST_BINDING.limits, max_bytes=0))
