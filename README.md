# cora-python-client

A standalone Python client for Cora, targeting Python 3.11+. It simplifies interacting with the Cora REST API from Python applications.

The distribution is named `cora-python-client`; the Python import package is
`cora_python_client`. The client uses XML, represented by
`xml.etree.ElementTree.Element`. Individual records are represented by
`CoraRecord`; list and search responses use `CoraRecordList[CoraRecord]`, while incoming
links use `CoraRecordList[CoraRecordToRecordLink]`.

## Development

From this project's root, create and activate a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test,packaging]'
```

Run tests in the `test/` directory with `python -m pytest`.

The HTTP client uses `requests`. Test and packaging dependencies are
optional extras, not requirements for third-party consumers.

## Usage example

Log in, get a record and update it.

```python
from xml.etree import ElementTree as ET

from cora_python_client import CoraClient

cora_client = CoraClient(base_url="https://cora.example.org")
cora_client.login_with_app_token(
    login_id="me@example.org",
    app_token="your-app-token",
)

record = cora_client.get_record(record_type="diva-output", record_id="123")
record.data_group.append(ET.Element("someElement"))
updated_record = cora_client.update_record(record)
```

`CoraRecord.data_group` returns the first data-group element under `<data>`; edits to
it modify the record's XML before the update request. Replace the example login
ID and token with credentials for your Cora deployment, or use a matching
deployment example user as described below.

### URLs

`base_url` denotes the deployment root, including any deployment path prefix,
not the record API endpoint. The endpoints are:

- REST API root (`client.rest_url`): `{base_url}/rest`
- Record API: `{client.rest_url}/record/`
- Deployment info: `{client.rest_url}/`
- Application-token login: deployment-provided `urls.appTokenLogin`

Construction requests deployment information from `{client.rest_url}/` using
`application/vnd.cora.deploymentInfo+json`. This verifies that the API is
reachable and logs the deployment name, application version, and URL. If this
request fails, construction raises `CoraConnectionError`, chained from the
underlying HTTP or transport error, with the Cora API URL to check. The
deployment's `urls.appTokenLogin` value is the default login endpoint; if it is
missing, the client falls back to `{base_url}/login`.

`login_with_app_token` accepts an optional `app_token`. When omitted, the client
uses a token from deployment `exampleUsers` only when both `loginId` matches
exactly and `type` is `appTokenLogin`. It raises `LoginError` when no matching
example user is available. Explicit tokens take precedence. `CoraClient` retains
its `AppTokenClient` after login; it renews the token using a daemon timer, and
record requests use its current token. `LoginError` is exported from
`cora_python_client` and is separate from the `CoraError` hierarchy.

The deployment info is available as the `client.deployment_info` dictionary.
For example, to inspect the available application-token example users without
printing their credentials:

```python
for user in cora_client.deployment_info.get("exampleUsers", []):
    if user.get("type") == "appTokenLogin":
        print(f"{user.get('name')}: {user.get('loginId')}")
```

Example-user entries include their deployment-provided `appToken` values.

### Records and Data Groups

Import the public models from the package root:

```python
from cora_python_client import CoraRecord, CoraRecordList, CoraRecordToRecordLink
```

A **record** is the complete structure, including data and action links. The
element inside `data` is a **data group**:

```xml
<record>
  <data>
    <someDataGroup>
      <someEl>value</someEl>
    </someDataGroup>
  </data>
  <actionLinks>...</actionLinks>
</record>
```

Keep the record's action links when editing its data group. `CoraRecord.data_group`
returns the editable data-group element. `CoraRecordList` contains `from_no`,
`to_no`, `total_no`, and `records`; list and search operations contain `CoraRecord`
objects, while incoming-link lists contain `CoraRecordToRecordLink` objects.
`CoraRecord` exposes its complete XML through `xml`, its identifiers through `id`
and `type`, and action URLs through `read_url`, `update_url`, `delete_url`, and
`incoming_links_url`. Missing action URLs return `None`; missing required record
data such as the ID, type, or data group raises `ValueError`. A
`CoraRecordToRecordLink` retains its XML and exposes the linked record type and ID
for both its `from` and `to` ends.

## Operations

All operations use the current authentication token when the client has been
authenticated. HTTP failures raise `CoraHTTPError` or a status-specific subclass;
connection failures raise `CoraTransportError`. Create and update do not retry
automatically.

### `get_record`

```python
record = cora_client.get_record(record_type="diva-output", record_id="123")
```

Fetches one record and returns a `CoraRecord` containing the complete response XML,
including data and action links. A missing record raises `CoraNotFoundError`.

### `get_incoming_links`

```python
incoming = cora_client.get_incoming_links(record)
```

Finds all records that link to the provided record. Returns
`CoraRecordList[CoraRecordToRecordLink]`. Each link retains its XML and exposes
`from_record_type`, `from_record_id`, optional `from_read_url`, `to_record_type`, and `to_record_id`.
A missing
incoming-links URL raises `ValueError`.

### `list_records`

```python
record_list = cora_client.list_records(record_type="diva-output")
for record in record_list.records:
    print(record.id)
```

Fetches all records for a record type and returns a
`CoraRecordList[CoraRecord]`, including `from_no`, `to_no`, and `total_no`. Records are
in response order and contain their complete XML. An empty response has an
empty `records` list and retains the pagination values from Cora.

### `search_records`

```python
from xml.etree import ElementTree as ET

search_data = ET.fromstring("<search><include /></search>")
results = cora_client.search_records(
    search_id="diva-outputSearch",
    search_data=search_data,
)
```

Submits an XML search data group to the named Cora search and returns a
`CoraRecordList[CoraRecord]` with pagination metadata. `search_data` must be an
`xml.etree.ElementTree.Element` representing the search request.

### `create_record`

```python
created = cora_client.create_record(data_group, record_type="diva-output")
```

Posts a data group as a new record and returns the created `CoraRecord` on HTTP 201. The record type is supplied separately from the data group. Conflicts
raise `CoraConflictError`; other HTTP failures use the appropriate Cora exception.

### `update_record`

```python
updated = cora_client.update_record(record)
```

Posts the record's data group to its update action URL, using the action link's
`contentType` and `accept` values. On HTTP 200 it returns a new `CoraRecord`; the
input record remains unchanged. Missing update URL, content type, accept value,
or data group raises `ValueError` before the request. No retries are performed.

### `delete_record`

```python
cora_client.delete_record(record)
```

Follows the record's delete action URL and returns `None` on HTTP 200. Unsuccessful responses raise the appropriate Cora HTTP exception.

### `create_and_upload_binary`

```python
binary_record = cora_client.create_and_upload_binary(
    visibility="published",
    host_record_type="diva-output",
    host_record_id=record.id,
    original_file_name="full-text.pdf",
    data=file_bytes,
)
```

Creates a generic binary record and then uploads the bytes through its upload
action URL. The client calculates `expectedFileSize` from `len(data)` and
`expectedChecksum` using SHA-512. `visibility` must be `published` or
`unpublished`. Returns the created binary `CoraRecord`. If upload fails after record
creation, `CoraUploadError.binary_record` provides the created record for recovery.

### `validate_record`

```python
cora_client.validate_record(data_group, record_type="diva-output")
```

Submits a validation work order and returns `None` when the data group is valid.
Invalid data raises `CoraValidationError`; its `errors` attribute contains the
nonempty validation messages in response order. A response without a recognized
validation result raises `ValueError`. HTTP and transport failures use their
usual separate exceptions.

Validation uses the `divaData` data divider, `metadataToValidate=new`, and
`validateLinks=false`.

Action URL properties read the current XML and do not perform HTTP requests.

### Errors

Integration exceptions are exported from `cora_python_client`:

| Exception                 | Meaning                                                    |
| ------------------------- | ---------------------------------------------------------- |
| `LoginError`              | Application-token login failed or no example token matched |
| `CoraError`               | Base exception for Cora integration failures               |
| `CoraTransportError`      | Request could not complete                                 |
| `CoraUploadError`         | Binary upload failed after binary-record creation          |
| `CoraHTTPError`           | Unsuccessful HTTP response                                 |
| `CoraAuthenticationError` | Authentication failed or credentials are required          |
| `CoraAuthorizationError`  | Insufficient permissions                                   |
| `CoraNotFoundError`       | Resource not found                                         |
| `CoraConflictError`       | Resource state conflict                                    |
| `CoraValidationError`     | Invalid data group, distinct from request failures         |

Authentication, authorization, not-found, and conflict errors inherit from
`CoraHTTPError`. `CoraHTTPError`, `CoraTransportError`, `CoraUploadError`, and
`CoraValidationError` inherit from `CoraError`. `LoginError` is separate from the
`CoraError` hierarchy. HTTP errors expose `code` and `message`;
`CoraValidationError.errors` contains the response's nonempty validation messages.
Operations return data or raise exceptions; they do not return success/failure
result wrappers.

## Installing and Distributing

Install directly from the GitHub repository:

```sh
python -m pip install "cora-python-client @ git+https://github.com/lsu-ub-uu/cora-python-client.git@main"
```

The `main` branch tracks the latest changes. For reproducible installations,
replace `main` with a release tag or commit SHA. Git must be installed to install
from the repository. The project requires Python 3.11 or newer and is not
currently published on PyPI. Installation does not change the import name:

```python
from cora_python_client import CoraClient
```

Build and validate a distribution locally with the packaging extra installed:

```sh
python -m build
python -m twine check dist/*
```

Packages are distributed from GitHub for now; PyPI publication is not planned
in the foreseeable future.

## License

GPL-3.0-only. See [LICENSE.txt](LICENSE.txt).

GPL is a copyleft license, not a permissive license. Third-party integrators
should review its requirements before distributing software incorporating this
library.
