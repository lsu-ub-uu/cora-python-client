# cora-python-client

A standalone Python client for Cora, targeting Python 3.11+.

The distribution is named `cora-python-client`; the Python import package is
`cora_python_client`. XML is the supported format.
Records and data groups use `xml.etree.ElementTree.Element`, not wrapper classes.

## Development

From this project's root, create and activate a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test,packaging]'
```

Run tests in the `test/` directory with `python -m pytest`.

There are no runtime dependencies. Test and packaging dependencies are
optional extras, not requirements for third-party consumers.

## Usage

```python
from xml.etree import ElementTree as ET

from cora_python_client import CoraClient

cora_client = CoraClient(base_url="https://cora.example.org")
cora_client.log_in_with_app_token(
    login_id="me@example.org",
    app_token="your-app-token",
)

record = cora_client.get_record(
    record_type="some_record_type",
    record_id="some_record_id",
)
data_group = record.find("./data/someDataGroup")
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

- Record API: `{base_url}/rest/record/`
- Application-token login: `{base_url}/login/rest/apptoken`

For deployments with a separate login service, supply the complete login endpoint
as `login_url` when constructing the client. No environment variables, named
DiVA environments, or implicit login are part of the client contract.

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

- `get_record(*, record_type, record_id)` returns a record.
- `list_records(*, record_type)` returns a list of records.
- `search_records(*, search_id, search_data)` accepts a Cora search ID and an XML
  search data group, returning matching records or an empty list.
- `create_record(data_group, *, record_type)` accepts a data group and returns a record.
- `update_record(record)` accepts a record and returns the updated record.
- `delete_record(*, record_type, record_id)` returns `None` on success.
- `upload_binary(binary_record, *, file_name, data)` accepts a binary record and file bytes, returning `None`.
- `validate_record(data_group, *, record_type)` returns `None` for valid data and raises `ValidationError` for invalid data.

Retain the record's action links when editing its data group. Create has no retry
parameters or automatic retries.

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
