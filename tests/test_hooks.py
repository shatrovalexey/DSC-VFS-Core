"""Тесты реестра точек расширения (hooks)."""

from __future__ import annotations

import urllib.request

from dsc_vfs_core.hooks import ExtensionRegistry, hooks


def test_default_http_open_is_urlopen():
    """Без плугина http_open делегирует в urlopen (проверяем обращение)."""

    def fake_urlopen(request, timeout=None, **kwargs):
        return "opened"

    original = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    try:
        registry = ExtensionRegistry()
        req = urllib.request.Request("https://example.test/")
        assert registry.http_open(req, timeout=5) == "opened"
    finally:
        urllib.request.urlopen = original


def test_register_module_with_register_fn():
    """Плугин-модуль с register(hooks, settings)."""

    calls: list = []

    class FakeModule:
        def register(self, registry, settings=None):
            calls.append(("register", settings))
            registry.set_http_open(lambda request, timeout=None, **kw: "plg")

    registry = ExtensionRegistry()
    registry.register(FakeModule(), settings={"x": 1})
    assert calls == [("register", {"x": 1})]
    assert registry.http_open("req", timeout=1) == "plg"


def test_register_object_with_setup():
    """Плугин-объект с setup(registry)."""

    calls: list = []

    class FakePlugin:
        def setup(self, registry):
            calls.append("setup")
            registry.set_http_open(lambda request, timeout=None, **kw: "obj")

    registry = ExtensionRegistry()
    registry.register(FakePlugin())
    assert calls == ["setup"]
    assert registry.http_open("req", timeout=1) == "obj"


def test_register_is_idempotent_and_silent_on_unknown():
    """Плугин без register()/setup() не падает — просто ничего не делает."""

    class NoHook:
        pass

    registry = ExtensionRegistry()
    registry.register(NoHook())  # должен молча пройти
    assert registry._http_open is None


def test_set_http_open_replaces():
    registry = ExtensionRegistry()
    registry.set_http_open(lambda request, timeout=None, **kw: "a")
    assert registry.http_open("req", timeout=1) == "a"
    registry.set_http_open(lambda request, timeout=None, **kw: "b")
    assert registry.http_open("req", timeout=1) == "b"


def test_http_open_passes_kwargs_through():
    """Дополнительные kwargs (например proxy-параметры) доезжают до хука."""
    captured: list = []

    def fake(request, timeout=None, **kw):
        captured.append(kw)
        return "ok"

    registry = ExtensionRegistry()
    registry.set_http_open(fake)
    registry.http_open("req", timeout=7, custom_param="value")
    assert captured == [{"custom_param": "value"}]


def test_global_hooks_registry_is_module_level():
    """Глобальный экземпляр реестра — singleton модуля."""
    from dsc_vfs_core.hooks import hooks as h2

    assert h2 is hooks
    assert isinstance(hooks, ExtensionRegistry)
