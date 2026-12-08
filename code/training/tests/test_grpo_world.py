"""scale_for_world keeps rollouts per optimizer step fixed across GPU counts (2026-12-08)."""
import pytest

from training.grpo import scale_for_world


def test_scale():
    assert scale_for_world({"gradient_accumulation_steps": 64}, 1)["gradient_accumulation_steps"] == 64
    assert scale_for_world({"gradient_accumulation_steps": 64}, 4)["gradient_accumulation_steps"] == 16
    assert scale_for_world({"gradient_accumulation_steps": 64}, 8)["gradient_accumulation_steps"] == 8


def test_indivisible():
    with pytest.raises(SystemExit):
        scale_for_world({"gradient_accumulation_steps": 64}, 3)
