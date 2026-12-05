import unittest

import numpy as np

from training.segment_stability import align_segments, segment_scores


class SegmentStabilityTests(unittest.TestCase):
    def test_label_permutation_preserves_all_memberships(self):
        labels = np.arange(3)
        published = np.array([0, 0, 1, 1, 2, 2])
        trial = np.array([2, 2, 0, 0, 1, 1])
        np.testing.assert_array_equal(align_segments(published, trial, labels), published)

    def test_segment_scores_distinguish_retention_from_overlap(self):
        reference = np.array([0, 0, 0, 1, 1, 2])
        aligned = np.array([0, 0, 1, 0, 1, 2])
        first = segment_scores(reference, aligned, np.arange(3))[0]
        self.assertEqual(first["retained_customers"], 2)
        self.assertAlmostEqual(first["retention"], 2 / 3)
        self.assertAlmostEqual(first["jaccard"], 1 / 2)
