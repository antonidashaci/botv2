import sys
import types
from pathlib import Path

try:  # pragma: no cover - dependency shim for test environment
    import aiohttp  # type: ignore
except ModuleNotFoundError:  # noqa: N818
    aiohttp_stub = types.ModuleType("aiohttp")

    class ClientSession:  # type: ignore
        closed = False

        async def request(self, *args, **kwargs):  # pragma: no cover - placeholder
            raise RuntimeError("aiohttp is not available in test environment")

        async def ws_connect(self, *args, **kwargs):  # pragma: no cover - placeholder
            raise RuntimeError("aiohttp is not available in test environment")

        async def close(self):
            self.closed = True

    class WSMsgType:  # pragma: no cover - placeholder
        TEXT = "TEXT"
        ERROR = "ERROR"

    aiohttp_stub.ClientSession = ClientSession
    aiohttp_stub.WSMsgType = WSMsgType
    sys.modules["aiohttp"] = aiohttp_stub

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
