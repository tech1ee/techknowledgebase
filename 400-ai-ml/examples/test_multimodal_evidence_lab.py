import io
import unittest
import wave
from multimodal_evidence_lab import CropResize, media_cache_key, pcm_wav_duration, sample_frame_indices


class EvidenceTests(unittest.TestCase):
    def test_crop_resize_maps_back_to_original(self):
        transform = CropResize((1200, 800), (200, 100, 1000, 700), (400, 300))
        self.assertEqual(transform.to_original((50, 25, 150, 75)), (300, 150, 500, 250))
        self.assertEqual(transform.to_original((0, 0, 400, 300)), transform.crop)

    def test_anisotropic_resize_uses_separate_scales(self):
        transform = CropResize((1200, 800), (0, 0, 1200, 800), (600, 200))
        self.assertEqual(transform.to_original((10, 10, 20, 20)), (20, 40, 40, 80))

    def test_outside_empty_and_nonfinite_boxes_rejected(self):
        transform = CropResize((100, 100), (0, 0, 100, 100), (100, 100))
        for box in [(-1, 0, 1, 1), (0, 0, 101, 1), (0, 0, 0, 1), (0, 0, float('nan'), 1)]:
            with self.subTest(box=box), self.assertRaises(ValueError):
                transform.to_original(box)
        with self.assertRaises(ValueError):
            CropResize((100, 100), (0, 0, 200, 200), (100, 100))

    def test_sampling_misses_short_event(self):
        self.assertEqual(sample_frame_indices([0, 500, 1000], 1000), [0, 2])

    def test_vfr_records_actual_frame_positions_without_duplicates(self):
        self.assertEqual(sample_frame_indices([0, 420, 2050], 1000), [0, 2])

    def test_invalid_timeline_rejected(self):
        for pts in [[], [0, 0], [1, 0], [-1, 0], [False, 1]]:
            with self.subTest(pts=pts), self.assertRaises(ValueError):
                sample_frame_indices(pts, 1000)
        with self.assertRaises(ValueError):
            sample_frame_indices([0], 0)

    def test_cache_key_is_canonical(self):
        args = dict(tenant="a", model_revision="m@1", prompt="read label")
        self.assertEqual(media_cache_key(b"pixels", transform={"x": 1, "y": 2}, **args),
                         media_cache_key(b"pixels", transform={"y": 2, "x": 1}, **args))

    def test_cache_identity_changes_for_each_relevant_input(self):
        args = dict(tenant="a", transform={"crop": [0, 0, 100, 100]}, model_revision="m@1", prompt="read label")
        original = media_cache_key(b"pixels", **args)
        for key, replacement in [("tenant", "b"), ("transform", {"crop": [1, 1, 100, 100]}),
                                 ("model_revision", "m@2"), ("prompt", "count objects")]:
            with self.subTest(key=key):
                self.assertNotEqual(original, media_cache_key(b"pixels", **dict(args, **{key: replacement})))
        self.assertNotEqual(original, media_cache_key(b"other pixels", **args))

    def fixture(self):
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(b'\0' * 16000 * 2 * 2)
        return buf.getvalue()

    def test_duration_counts_frames_not_individual_channel_samples(self):
        self.assertEqual(pcm_wav_duration(self.fixture()), 1.0)

    def test_truncated_audio_is_not_a_shorter_valid_recording(self):
        with self.assertRaises(ValueError):
            pcm_wav_duration(self.fixture()[:-4])


if __name__ == '__main__':
    unittest.main()
