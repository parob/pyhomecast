import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from pyhomecast import HomecastWebSocket


@pytest.mark.parametrize(("origin", "port", "expected"), [
    ("https://example.org", None, "wss://example.org/ws"),
    ("https://example.org:443", 6000, "wss://example.org/ws"),
    ("http://localhost:5656", None, "ws://localhost:5657/ws"),
    ("http://[fe80::1]:5656", 5659, "ws://[fe80::1]:5659/ws"),
    ("https://[::1]", None, "wss://[::1]/ws"),
])
def test_community_routes(origin, port, expected):
    ws = HomecastWebSocket(MagicMock(), origin, community=True, ws_port=port)
    assert ws._build_ws_url() == expected


@pytest.mark.asyncio
async def test_reader_and_server_share_one_retry_and_shutdown_cancels():
    ws = HomecastWebSocket(MagicMock())
    ws.set_token("fixture")
    ws._connect = AsyncMock()
    ws._handle_message({"type": "reconnect"})
    restart = ws._restart
    ws._queue_reconnect()
    assert restart is ws._restart
    await asyncio.sleep(0)
    await ws.disconnect()
    assert restart.done()
    ws._queue_reconnect()
    assert ws._restart is None
    ws._connect.assert_not_awaited()


@pytest.mark.asyncio
async def test_resubscribes_once_using_current_token():
    ws = HomecastWebSocket(MagicMock())
    ws.set_token("first")
    await ws.subscribe(["home"])
    ws._reconnect_delay = 0
    ws._connect = AsyncMock()
    ws.subscribe = AsyncMock()
    ws._queue_reconnect()
    ws.set_token("second")
    ws._queue_reconnect()
    await ws._restart
    ws._connect.assert_awaited_once()
    ws.subscribe.assert_awaited_once_with(["home"])
    assert ws._token == "second"
    await ws.disconnect()
