"""Check actual retry warnings. Everything in the simulated exception is a local placeholder."""
from types import SimpleNamespace

import pytest
from aiohttp import ClientError, WSServerHandshakeError
from yarl import URL

from pyhomecast.websocket import HomecastWebSocket


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [401, 403, 503, OSError, ClientError])
async def test_retry_warning_excludes_query_parameters(failure, caplog):
    async def reject(url, **kwargs):
        # End the loop after exactly one failed attempt.
        client._closing = True
        if isinstance(failure, int):
            raise WSServerHandshakeError(
                SimpleNamespace(real_url=URL(url)), (), status=failure, message="Synthetic failure"
            )
        raise failure(f"Failed to connect to {url}")

    client = HomecastWebSocket(
        SimpleNamespace(ws_connect=reject),
        api_url="https://local.example.invalid",
        device_id="demo-device",
    )
    client.set_token("simulated-value")
    client._reconnect_delay = 0
    await client._auto_reconnect()
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1 and "Reconnect failed" in warnings[0]
    assert not any(s in caplog.text for s in ["simulated-value", "demo-device", "wss://"])
    assert (str(failure) if isinstance(failure, int) else failure.__name__) in warnings[0]
