"""Pixel sizes that mean real-world distances or areas scale with the camera's
meters per pixel (v19 at 0.2 m/px, Dec. 1); v18's 0.293 m/px keeps every
v18 value exactly."""

import pytest

from pixelphilly.projection import V18_MPP, scaled_px
from pixelphilly import invented_water as iw
from pixelphilly.qa import alignment_failed


def test_v18_scale_keeps_v18_values():
    for v in (24, 85, 128, 400, 5000):
        assert scaled_px(v, V18_MPP) == v
        assert scaled_px(v, V18_MPP, power=2) == v


def test_finer_scale_grows_lengths_and_areas():
    assert scaled_px(85, 0.2) == 125            # ~25 m
    assert scaled_px(24, 0.2) == 35             # ~7 m
    assert scaled_px(400, 0.2, power=2) == 858  # ~34 m2
    assert scaled_px(5000, 0.2, power=2) == 10731


def test_alignment_rule_scales_its_content_threshold():
    row = {"best_shift_px": [0, 0], "iou_1px": 0.5, "building_px": 8000}
    assert alignment_failed(row)                # v18: 8,000 px of buildings is enough to judge
    assert not alignment_failed(row, mpp=0.2)   # at 0.2 the same ground is ~17,000 px; 8,000 is too little


def test_courtyard_reach_is_a_parameter():
    import inspect
    assert inspect.signature(iw.courtyard_lawn).parameters["reach_px"].default == iw.COURTYARD_REACH_PX
