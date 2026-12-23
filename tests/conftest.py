import os

import pytest

# Run the whole suite as the browser build does:
#   QB_MPL_STUB=1   -> matplotlib replaced by a stub
#   QB_SCIPY_LITE=1 -> SciPy replaced by quickerbridge._scipy_lite
if os.environ.get("QB_MPL_STUB"):
    from quickerbridge import _mpl_stub

    _mpl_stub.install(force=True)
if os.environ.get("QB_SCIPY_LITE"):
    from quickerbridge import _scipy_lite

    _scipy_lite.install(force=True)


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "self_weight: keep the automatic girder self-weight of the app"
    )


# The app adds the girder self-weight to the permanent loads by default. Most
# tests check closed-form results of the entered loads (and modal masses)
# alone: they run without it, unless they carry the self_weight marker.
@pytest.fixture(autouse=True)
def _entered_loads_only(request, monkeypatch):
    if request.node.get_closest_marker("self_weight"):
        return
    import quickerbridge.loads as loads
    import quickerbridge.modal as modal

    monkeypatch.setattr(loads, "self_weight_intervals", lambda *a, **k: [])
    monkeypatch.setattr(modal, "self_weight_intervals", lambda *a, **k: [])
