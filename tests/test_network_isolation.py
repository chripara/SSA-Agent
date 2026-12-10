"""US-SSA-E01-S03 I1: talking to the local model opens no connection to a non-loopback address."""

import ipaddress
import socket

import pytest

from ssa.config import Settings
from ssa.llm import LocalModel
from tests.test_llm import FakeOllama, server  # noqa: F401 - fixture


@pytest.fixture
def connections(monkeypatch):
    seen = []
    real_connect = socket.socket.connect

    def guarded(self, address):
        host = address[0]
        seen.append(host)
        if not ipaddress.ip_address(host).is_loopback:
            raise AssertionError(f"non-loopback connection attempted: {address}")
        return real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
    return seen


def test_no_outbound_connections(server, connections, monkeypatch):  # noqa: F811
    monkeypatch.setenv("HTTP_PROXY", "http://10.0.0.1:3128")
    LocalModel(Settings(model_id="m", ollama_url=server, timeout_s=5.0)).generate_json("x", seed=1)
    assert connections and all(ipaddress.ip_address(h).is_loopback for h in connections)
