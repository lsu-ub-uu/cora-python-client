# cora-python-client

A standalone Python client for Cora, targeting Python 3.11+. It simplifies interacting with the Cora REST API from Python applications.

The distribution is named `cora-python-client`; the Python import package is
`cora_python_client`. XML is the supported format.
XML records and data groups use `xml.etree.ElementTree.Element`.
Get, list, and update use a `Record` dataclass with `id` and `type` properties
and an `xml: Element` field. `Record.data_group` returns the record's editable
data group as an `Element`.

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

## Usage

```python
from xml.etree import ElementTree as ET

from cora_python_client import CoraClient

cora_client = CoraClient(base_url="https://cora.example.org")
cora_client.login(
    login_id="me@example.org",
    app_token="your-app-token",
)

record = cora_client.get_record(
    record_type="some_record_type",
    record_id="some_record_id",
)
data_group = record.xml.find("./data/someDataGroup")
if data_group is None:
    raise ValueError("The expected data group is missing")

data_group.append(ET.Element("someEl"))
updated_record = cora_client.update_record(record)
```

Use the actual data group name in place of `someDataGroup`. Credentials in this
example are placeholders; applications should obtain real tokens securely.

### URLs

`base_url` denotes the deployment root, including any deployment path prefix,
not the record API endpoint. The endpoints are:

- Record API: `{base_url}/record/`
- Application-token login: `{base_url}/login`

Construction requests deployment information from `{base_url}/rest/` using
`application/vnd.cora.deploymentInfo+json`. This verifies that the API is
reachable and logs the deployment name, application version, and URL. The
deployment's `urls.appTokenLogin` value is the default login endpoint; supply
`login_url` to override it.

`login` accepts an optional `app_token`. When omitted, the client uses a token
from deployment `exampleUsers` only when both `loginId` matches exactly and
`type` is `appTokenLogin`. It raises `LoginError` when no matching example user
is available. Explicit tokens take precedence. `CoraClient` retains its
`AppTokenClient` after login; it renews the token using a daemon timer, and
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

- `get_record(*, record_type, record_id)` returns a `Record` with its ID and complete XML record.
- `list_records(*, record_type)` returns a `RecordList` with pagination metadata
  and records in response order, including each record's complete XML and action links.
- `search_records(*, search_id, search_data)` accepts a Cora search ID and an XML
  search data group, returning a `RecordList` with records and pagination metadata.
- `create_record(data_group, *, record_type)` posts a UTF-8 XML data group and
  returns the created `Record` on HTTP 201.
- `update_record(record)` posts the record's data group using its update action
  URL, `contentType`, and `accept`, and returns a new `Record` on HTTP 200.
  Missing action metadata or a missing data group raises `ValueError` before
  sending a request. The supplied record is not replaced or modified.
- `delete_record(record)` accepts a `Record`, follows its delete action link,
  and returns `None` on success. A missing delete URL raises `ValueError`.
- `get_incoming_links(record)` follows the record's incoming-links action link
  and returns a `RecordList[RecordToRecordLink]` with pagination metadata. Each
  link exposes `from_record_type`, `from_record_id`, optional `from_read_url`,
  `to_record_type`, and `to_record_id`, along with its original XML.
- `upload_binary(*, visibility, host_record_type, host_record_id,
original_file_name, data)` creates a generic binary record, computes its
  expected file size and SHA-512 checksum, uploads the bytes, and returns the
  created binary `Record`. Visibility is `published` or `unpublished`.
- `validate_record(data_group, *, record_type)` returns `None` for valid data and raises `ValidationError` for invalid data.

Validation posts a work order to `{base_url}/record/workOrder`, using the
existing `divaData` data divider, `metadataToValidate=new`, and
`validateLinks=false`. `ValidationError.errors` contains all nonempty validation
messages in response order; its string representation includes those messages.
HTTP and transport failures remain separate exceptions. A response without a
recognized validation result raises `ValueError`.

Retain the record's action links when editing its data group. Create and update
have no retry parameters or automatic retries.

`Record` exposes `read_url`, `update_url`, `delete_url`, and `incoming_links_url`
properties. Each reads the current XML and returns `None` when its action-link
URL is missing or empty. These properties do not perform HTTP requests.

### Errors

Integration exceptions are exported from `cora_python_client`:

| Exception             | Meaning                                             |
| --------------------- | --------------------------------------------------- |
| `CoraError`           | Base exception for integration failures             |
| `TransportError`      | Request could not complete                          |
| `CoraHTTPError`       | Unsuccessful HTTP response                          |
| `AuthenticationError` | Authentication failed or credentials required       |
| `AuthorizationError`  | Insufficient permissions                            |
| `NotFoundError`       | Resource not found                                  |
| `ConflictError`       | Resource state conflict                             |
| `ValidationError`     | Invalid data group, distinct from a request failure |

Authentication, authorization, not-found, and conflict errors inherit from
`CoraHTTPError`. Transport, HTTP, and validation errors inherit from `CoraError`.
There are no success/failure result wrappers.

## Installing and Distributing

For local use from another project, install this project's directory:

```sh
python -m pip install /path/to/cora-python-client
```

PyPI publication is not required for GitHub installation. Once this project is
pushed to a GitHub repository, use the following template, replacing `<owner>`
and `<tag-or-commit>` with real values:

```sh
python -m pip install "cora-python-client @ git+https://github.com/<owner>/cora-python-client.git@<tag-or-commit>"
```

Pin a tag or commit for reproducible installations. Git must be installed when
using this form. Installation does not change the import name:

```python
from cora_python_client import CoraClient
```

Build and validate distributions locally with the packaging extra installed:

```sh
python -m build
python -m twine check dist/*
```

PyPI publication requires checking name availability, a PyPI account, and
configuring an upload or trusted publishing
workflow. `pip` installs packages; PyPI hosts published distributions. No release
or upload workflow is configured here.

## License

GPL-3.0-only. See [LICENSE.txt](LICENSE.txt).

GPL is a copyleft license, not a permissive license. Third-party integrators
should review its requirements before distributing software incorporating this
library.
