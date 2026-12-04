"""Choosing the drawing job's GPU (v19, Dec. 3).

The full-canvas tensors in AreaSampler.joint_volume scale with a region's
bounding box. At 0.2 m/px, lower_northeast's repair pass needed about 83 GiB
and ran out of memory on an 80 GB H100 (Dec. 3); upper_northeast needs about
104 GiB (estimate). 15_joint_sample.py --gpu H200 (141 GB) runs those two on
an H200, and the cost log uses that GPU's own rate."""

import importlib.util

import pytest

from pixelphilly.projection import REPO_ROOT


def _script():
    spec = importlib.util.spec_from_file_location("joint", REPO_ROOT / "scripts" / "15_joint_sample.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cost_uses_each_gpus_own_rate():
    js = _script()
    # Modal list prices, per second (modal.com/pricing, read Dec. 3, 2026)
    assert js.gpu_cost(3600, "H100") == pytest.approx(0.001192 * 3600)
    assert js.gpu_cost(3600, "H200") == pytest.approx(0.001386 * 3600)


def test_runs_started_before_the_gpu_choice_cost_as_h100():
    js = _script()
    assert js.run_gpu({"call_id": "fc-x"}) == "H100"
    assert js.run_gpu({"call_id": "fc-x", "gpu": "H200"}) == "H200"


class _FakeCls:
    def __init__(self):
        self.options = None

    def with_options(self, **kw):
        self.options = kw
        return self


class _FakeModal:
    def __init__(self):
        self.cls = _FakeCls()

    class Cls:
        pass


def _fake():
    m = _FakeModal()
    m.Cls = type("Cls", (), {"from_name": staticmethod(lambda app, name: m.cls)})
    return m


def test_h100_keeps_the_deployed_class_unchanged():
    js = _script()
    m = _fake()
    assert js.sampler_cls(m, "H100") is m.cls
    assert m.cls.options is None


def test_h200_overrides_the_gpu():
    js = _script()
    m = _fake()
    js.sampler_cls(m, "H200")
    assert m.cls.options == {"gpu": "H200"}


def test_unknown_gpu_is_refused():
    js = _script()
    with pytest.raises(ValueError):
        js.gpu_cost(10, "A100")


# The older GPU scripts priced the H100 at $3.95/hour (Oct. 20), after the
# rate rose to $0.001192/s ($4.29/hour, Dec. 3). They now read one shared
# table (pixelphilly.gpu_prices), so a price change is made once.

def _load(path):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("script", ["12_qwen_baseline.py", "20_landmark_experiment_a.py",
                                    "23_build_clean_trainset.py", "25_clean_v2.py"])
def test_older_scripts_use_the_shared_h100_rate(script):
    from pixelphilly.gpu_prices import H100_PER_HOUR
    assert H100_PER_HOUR == pytest.approx(0.001192 * 3600)
    assert _load(REPO_ROOT / "scripts" / script).H100_PER_HOUR == H100_PER_HOUR


def test_region_runner_uses_the_shared_h100_rate():
    from pixelphilly import region_runner
    from pixelphilly.gpu_prices import H100_PER_HOUR
    assert region_runner.H100_PER_HOUR == H100_PER_HOUR


def test_joint_sampler_reads_the_shared_table():
    from pixelphilly import gpu_prices
    assert _script().GPU_PER_SECOND is gpu_prices.GPU_PER_SECOND
