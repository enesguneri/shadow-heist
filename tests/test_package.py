"""Sprint 0 duman testi: paket ve alt paketler sorunsuz içe aktarılabiliyor mu?"""

import importlib

import pytest

import shadow_heist

SUBPACKAGES = ["env", "agents", "training", "viz", "server", "cli"]


def test_package_has_version():
    assert shadow_heist.__version__ == "0.1.0"


@pytest.mark.parametrize("name", SUBPACKAGES)
def test_subpackage_is_importable(name):
    module = importlib.import_module(f"shadow_heist.{name}")
    # Her alt paketin sorumluluğunu anlatan bir açıklaması olmalı.
    assert module.__doc__
