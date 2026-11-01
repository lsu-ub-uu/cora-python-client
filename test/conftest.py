import time

import pytest

from cora_python_client import CoraClient

mock_base_url = "http://test.com"


@pytest.fixture
def cora_client():
    return CoraClient(base_url=mock_base_url)


@pytest.fixture
def cora_client_authenticated(requests_mock):
    requests_mock.post(
        f"{mock_base_url}/login",
        status_code=201,
        json={
            "authentication": {
                "data": {
                    "children": [
                        {"name": "token", "value": "someAuthToken"},
                        {
                            "name": "validUntil",
                            "value": str(int((time.time() + 3600) * 1000)),
                        },
                    ]
                },
                "actionLinks": {
                    "renew": {
                        "url": f"{mock_base_url}/renew",
                        "accept": "application/vnd.cora.authentication+json",
                    }
                },
            }
        },
    )
    client = CoraClient(base_url=mock_base_url)
    client.log_in_with_app_token(login_id="someLoginId", app_token="someAppToken")

    try:
        yield client
    finally:
        if client._app_token_client is not None:
            client._app_token_client.timer.cancel()
