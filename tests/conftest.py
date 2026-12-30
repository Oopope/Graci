"""Configuración global de pytest: aislamiento en graci_prueba y límite de tiempo por prueba."""

import _thread
import os
import threading

import pytest

TIEMPO_LIMITE_PRUEBA_SEG = 30.0


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "timeout(seconds): tiempo límite por prueba")


@pytest.fixture(autouse=True)
def _aislar_base_prueba(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garantiza que ninguna prueba use graci_app."""
    monkeypatch.setenv("GRACI_DB_NAME", "graci_prueba")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item: pytest.Item):
    """Aplica un límite de tiempo por prueba sin depender de plugins externos."""
    marca = item.get_closest_marker("timeout")
    limite = float(marca.args[0]) if (marca and marca.args) else TIEMPO_LIMITE_PRUEBA_SEG
    temporizador = threading.Timer(limite, _thread.interrupt_main)
    temporizador.daemon = True
    temporizador.start()
    try:
        yield
    finally:
        temporizador.cancel()
        assert os.environ.get("GRACI_DB_NAME", "graci_prueba") == "graci_prueba"
