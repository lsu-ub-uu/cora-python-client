import time

import pytest
import requests

from cora_python_client import CoraClient, LoginError

deployment_info_url = "https://cora.example.org/rest/"
default_login_url = "https://cora.example.org/login/rest/apptoken"


def mock_deployment_info(requests_mock):
    requests_mock.get(
        deployment_info_url,
        json={
            "deploymentName": "Test deployment",
            "applicationVersion": "test-version",
            "urls": {"appTokenLogin": default_login_url},
            "exampleUsers": [],
        },
        request_headers={"Accept": "application/vnd.cora.deploymentInfo+json"},
    )


@pytest.mark.parametrize("status_code", [200, 201])
@pytest.mark.parametrize("login_url", [None, "https://login.example.org/apptoken"])
def test_login_authenticates_record_requests(requests_mock, status_code, login_url):
    mock_deployment_info(requests_mock)
    login_request = requests_mock.post(
        login_url or default_login_url,
        status_code=status_code,
        json={
            "authentication": {
                "data": {
                    "children": [
                        {"name": "token", "value": "auth-token"},
                        {
                            "name": "validUntil",
                            "value": str(int((time.time() + 3600) * 1000)),
                        },
                    ]
                },
                "actionLinks": {
                    "renew": {
                        "url": "https://cora.example.org/renew",
                        "accept": "application/vnd.cora.authentication+json",
                    }
                },
            }
        },
    )
    record_request = requests_mock.get(
        "https://cora.example.org/rest/record/example/123",
        text="<record><data><example><recordInfo><id>123</id></recordInfo></example></data></record>",
    )
    client = CoraClient(base_url="https://cora.example.org", login_url=login_url)

    try:
        client.login_with_app_token(login_id="user@example.org", app_token="app-token")
        record = client.get_record(record_type="example", record_id="123")

        assert login_request.last_request.text == "user@example.org\napp-token"
        assert (
            login_request.last_request.headers["Content-Type"]
            == "application/vnd.cora.login"
        )
        assert (
            login_request.last_request.headers["Accept"]
            == "application/vnd.cora.authentication+json"
        )
        assert record_request.last_request.headers["authToken"] == "auth-token"
        assert record.id == "123"
    finally:
        app_token_client = getattr(client, "_app_token_client", None)
        if app_token_client is not None and hasattr(app_token_client, "timer"):
            app_token_client.timer.cancel()


def test_login_raises_login_error_for_rejected_credentials(requests_mock):
    mock_deployment_info(requests_mock)
    requests_mock.post(default_login_url, status_code=401)
    client = CoraClient(base_url="https://cora.example.org")

    with pytest.raises(LoginError) as error:
        client.login_with_app_token(login_id="user@example.org", app_token="invalid")

    assert isinstance(error.value.original_exception, LoginError)


def test_login_preserves_connection_failure(requests_mock):
    mock_deployment_info(requests_mock)
    connection_error = requests.ConnectionError("Cannot connect")
    requests_mock.post(default_login_url, exc=connection_error)
    client = CoraClient(base_url="https://cora.example.org")

    with pytest.raises(LoginError) as error:
        client.login_with_app_token(login_id="user@example.org", app_token="app-token")

    assert error.value.original_exception is connection_error
    assert error.value.__cause__ is connection_error
