import time

import pytest
import requests

from cora_python_client import (
    CoraClient,
    CoraConnectionError,
    CoraLoginError,
)

deployment_info_url = "https://cora.example.org/rest/"
app_token_login_url = "https://cora.example.org/login/rest/apptoken"
deployment_info = {
    "applicationName": "diva",
    "deploymentName": "DiVA - preview",
    "applicationVersion": "2026.9-dev",
    "urls": {
        "REST": deployment_info_url,
        "appTokenLogin": app_token_login_url,
    },
    "exampleUsers": [
        {
            "type": "appTokenLogin",
            "loginId": "example@diva.org",
            "appToken": "example-app-token",
        },
        {
            "type": "passwordLogin",
            "loginId": "password-user@diva.org",
            "appToken": "must-not-be-used",
        },
    ],
}


def mock_deployment_info(requests_mock):
    return requests_mock.get(
        deployment_info_url,
        json=deployment_info,
        request_headers={"Accept": "application/vnd.cora.deploymentInfo+json"},
    )


def test_constructor_fetches_and_logs_deployment_info(requests_mock, caplog):
    caplog.set_level("INFO")
    deployment_request = mock_deployment_info(requests_mock)

    client = CoraClient(base_url="https://cora.example.org")

    assert deployment_request.called
    assert client.base_url == "https://cora.example.org"
    assert client.rest_url == "https://cora.example.org/rest"
    assert client.deployment_info == deployment_info
    assert client.login_url == app_token_login_url
    assert (
        "Connected to Cora API: DiVA - preview 2026.9-dev at "
        "https://cora.example.org"
    ) in caplog.text


def test_constructor_does_not_accept_login_url_override(requests_mock):
    mock_deployment_info(requests_mock)

    with pytest.raises(TypeError):
        CoraClient(
            base_url="https://cora.example.org",
            login_url="https://login.example.org/apptoken",
        )


def test_constructor_falls_back_to_base_url_when_login_url_is_missing(requests_mock):
    requests_mock.get(
        deployment_info_url,
        json={"deploymentName": "Test deployment"},
        request_headers={"Accept": "application/vnd.cora.deploymentInfo+json"},
    )

    client = CoraClient(base_url="https://cora.example.org")

    assert client.login_url == "https://cora.example.org/login"


def test_constructor_raises_http_error_when_deployment_info_is_unavailable(
    requests_mock,
):
    requests_mock.get(deployment_info_url, status_code=503, text="Unavailable")

    with pytest.raises(CoraConnectionError) as error:
        CoraClient(base_url="https://cora.example.org")

    assert "https://cora.example.org/rest" in str(error.value)
    assert "base URL" in str(error.value)
    assert error.value.__cause__.code == 503
    assert error.value.__cause__.message == "Unavailable"


def test_constructor_raises_transport_error_when_api_cannot_be_reached(requests_mock):
    request_error = requests.ConnectionError("Cannot connect")
    requests_mock.get(deployment_info_url, exc=request_error)

    with pytest.raises(CoraConnectionError) as error:
        CoraClient(base_url="https://cora.example.org")

    assert error.value.__cause__.__cause__ is request_error


def test_login_uses_matching_example_user_when_token_omitted(requests_mock):
    mock_deployment_info(requests_mock)
    login_request = requests_mock.post(
        app_token_login_url,
        status_code=201,
        json={
            "authentication": {
                "data": {
                    "children": [
                        {"name": "token", "value": "authenticated-token"},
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
    client = CoraClient(base_url="https://cora.example.org")

    try:
        client.login_with_app_token(login_id="example@diva.org")

        assert login_request.last_request.text == (
            "example@diva.org\nexample-app-token"
        )
        assert client.auth_token == "authenticated-token"
    finally:
        if client._app_token_client is not None:
            client._app_token_client.timer.cancel()


def test_login_does_not_match_non_app_token_example_user(requests_mock):
    mock_deployment_info(requests_mock)
    client = CoraClient(base_url="https://cora.example.org")

    with pytest.raises(CoraLoginError, match="No application token provided"):
        client.login_with_app_token(login_id="password-user@diva.org")

    assert requests_mock.call_count == 1
