"""Regression fixture. No real user, URL, access token or HTTP connection."""
import traceback
from types import SimpleNamespace
from unittest.mock import AsyncMock
from aiohttp import WSServerHandshakeError
from yarl import URL
import pytest
from pyhomecast.websocket import HomecastWebSocket
from pyhomecast.exceptions import HomecastError

@pytest.mark.asyncio
@pytest.mark.parametrize('status',[401,403,503])
async def test_handshake_failure_message_does_not_expose_connection_parameters(status):
    session=SimpleNamespace(ws_connect=AsyncMock())
    client=HomecastWebSocket(session,api_url='https://local.example.invalid',device_id='demo-device')
    marker='simulated-value'
    async def rejected(url,**opts):
        request=SimpleNamespace(real_url=URL(url))
        raise WSServerHandshakeError(request,(),status=status,message="Test only")
    session.ws_connect.side_effect=rejected
    with pytest.raises(HomecastError) as caught:
        await client.connect(marker)
    text=str(caught.value)
    assert marker not in text
    assert 'demo-device' not in text
    assert caught.value.status==status
    trace="".join(traceback.format_exception(caught.value))
    assert marker not in trace and 'demo-device' not in trace

