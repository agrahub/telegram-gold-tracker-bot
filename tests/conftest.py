import sys
from types import ModuleType

import pytest


@pytest.fixture
def mock_workers(monkeypatch: pytest.MonkeyPatch):
    workers_module = ModuleType("workers")

    class WorkerEntrypoint:
        def __init__(self, ctx: object, env: object) -> None:
            self.ctx = ctx
            self.env = env

    class Response:
        def __init__(self, body, status=200):
            self.body = body
            self.status = status

        @staticmethod
        def from_json(data, status=200):
            response = Response(data, status)
            return response

    setattr(workers_module, "WorkerEntrypoint", WorkerEntrypoint)  # noqa: B010
    setattr(workers_module, "Response", Response)  # noqa: B010

    monkeypatch.setitem(sys.modules, "workers", workers_module)

    return workers_module
