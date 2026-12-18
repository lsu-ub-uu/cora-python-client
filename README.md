# cora-python-client

A standalone Python client for Cora, targeting Python 3.11+. It simplifies interacting with the Cora REST API from Python applications.

The distribution is named `cora-python-client`; the Python import package is
`cora_python_client`. The client uses XML, represented by
`xml.etree.ElementTree.Element`. Individual records are represented by
`CoraRecord`; list and search responses use `CoraRecordList[CoraRecord]`, while incoming
links use `CoraRecordList[CoraRecordToRecordLink]`.

## Contents

- [Installing](#installing)
- [Development](#development)
- [Usage example](#usage-example)
- [Connecting and authenticating](#connecting-and-authenticating)
- [Records and record lists](#records-and-record-lists)
- [Operations](#operations)
- [Errors](#errors)
- [License](#license)

## Installing

Install directly from the GitHub repository:

```sh
python -m pip install "cora-python-client @ git+https://github.com/lsu-ub-uu/cora-python-client.git@main"
```

The `main` branch tracks the latest changes. For reproducible installations,
replace `main` with a release tag or commit SHA. Git must be installed.

The project requires Python 3.11 or newer and is not currently published on
PyPI. The distribution name is `cora-python-client`; the import name is
`cora_python_client`:

```python
from cora_python_client import CoraClient
```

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

# Get a record
record = cora_client.get_record(record_type="someRecordType", record_id="123")

# Modify a field value
shoe_size = record.data.find("./shoeSize")
assert shoe_size is not None
shoe_size.text = "42"

# POST the record with updated data
updated_record = cora_client.update_record(record)
```

`CoraRecord.data` returns the first data-group element under `<data>`; edits to
it modify the record's XML before the update request.

### Connecting and authenticating

#### `CoraClient`

```python
CoraClient(base_url: str)
```

Creates a client for a Cora deployment. Pass the deployment root, including
any path prefix, rather than a REST or record endpoint:

```python
cora_client = CoraClient(base_url="https://cora.example.org")
```

Construction reads deployment information and stores it in
`client.deployment_info`. It raises `CoraConnectionError` when the deployment
cannot be reached. `client.rest_url` is set to `{base_url}/rest`.

To inspect non-secret deployment metadata:

```python
print(cora_client.deployment_info.get("deploymentName"))
print(cora_client.deployment_info.get("applicationVersion"))
```

#### `login_with_app_token`

```python
cora_client.login_with_app_token(
    login_id="me@example.org",
    app_token="your-app-token",
)
```

Authenticates the client for later operations. `app_token` is optional:

```python
cora_client.login_with_app_token(login_id="admin")
```

When omitted, the client looks for a deployment `exampleUsers` entry whose
`type` is `appTokenLogin` and whose `loginId` matches. It raises
`CoraLoginError` if no match is found. Explicit tokens take precedence.

The current token is available through `client.auth_token`. Tokens renew
automatically using the deployment's renewal action link.

Calling `login_with_app_token()` is optional. Without login, operations use
no authentication token and the client acts as a guest user. Guest access is
typically sufficient for many read-only operations, while creating, updating,
deleting, or reading restricted data may require authentication.

### Records and record lists

Import the public models from the package root:

```python
from cora_python_client import CoraRecord, CoraRecordList, CoraRecordToRecordLink
```

#### `CoraRecord`

`CoraRecord` is a lightweight mutable wrapper around one complete Cora record:

```python
CoraRecord(xml: xml.etree.ElementTree.Element | str)
```

The wrapped element includes the record data and action links. A string is
parsed into an `Element` during construction and invalid XML raises
`xml.etree.ElementTree.ParseError`. An existing element is stored directly;
the wrapper does not copy it. Consequently, modifications to either
`record.xml` or an element returned by `record.data` affect the same XML
tree.

A typical record has this structure:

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

Keep the record's action links when changing its data. Operations such as
`update_record()` use those links to select the request URL and media types.

The public `CoraRecord` API is:

| Member               | Type          | Behavior                                                       |
| -------------------- | ------------- | -------------------------------------------------------------- |
| `xml`                | `Element`     | The complete record XML.                                       |
| `data`               | `Element`     | The first direct child of `<data>`, returned by reference.     |
| `id`                 | `str`         | Value of `./data/*/recordInfo/id`.                             |
| `type`               | `str`         | Value of `./data/*/recordInfo/type/linkedRecordId`.            |
| `validation_type`    | `str`         | Value of `./data/*/recordInfo/validationType/linkedRecordId`.  |
| `data_divider`       | `str`         | Value of `./data/*/recordInfo/dataDivider/linkedRecordId`.     |
| `created_by`         | `str`         | Value of `./data/*/recordInfo/createdBy/linkedRecordId`.       |
| `ts_created`         | `str`         | Value of `./data/*/recordInfo/tsCreated`.                      |
| `updated`            | `str`         | Latest `./data/*/recordInfo/updated/updatedBy/linkedRecordId`. |
| `ts_updated`         | `str`         | Latest `./data/*/recordInfo/updated/tsUpdated`.                |
| `permission_unit`    | `str \| None` | Value of `./data/*/recordInfo/permissionUnit/linkedRecordId`.  |
| `visibility`         | `str \| None` | Value of `./data/*/recordInfo/visibility`.                     |
| `ts_visibility`      | `str \| None` | Value of `./data/*/recordInfo/tsVisibility`.                   |
| `in_trash_bin`       | `str \| None` | Value of `./data/*/recordInfo/inTrashBin`.                     |
| `urn`                | `str \| None` | Value of `./data/*/recordInfo/urn`.                            |
| `read_url`           | `str \| None` | URL in `./actionLinks/read/url`.                               |
| `update_url`         | `str \| None` | URL in `./actionLinks/update/url`.                             |
| `delete_url`         | `str \| None` | URL in `./actionLinks/delete/url`.                             |
| `incoming_links_url` | `str \| None` | URL in `./actionLinks/read_incoming_links/url`.                |
| `index_url`          | `str \| None` | URL in `./actionLinks/index/url`.                              |

The required-value properties raise `ValueError` when the expected XML is
missing. `updated` and `ts_updated` use the last `<updated>` entry in XML order.
Action URL properties return `None` for a missing or empty URL. All properties
read the current XML each time they are accessed, so they reflect subsequent
XML changes.

Constructing a record is useful in tests or when wrapping XML fetched by custom
integration code:

```python
from xml.etree import ElementTree as ET

from cora_python_client import CoraRecord

record = CoraRecord(ET.fromstring("""
    <record>
        <data>
            <output>
                <recordInfo>
                    <id>output:123</id>
                    <type>
                        <linkedRecordType>recordType</linkedRecordType>
                        <linkedRecordId>diva-output</linkedRecordId>
                    </type>
                </recordInfo>
                <title>Example</title>
            </output>
        </data>
        <actionLinks>
            <update>
                <url>https://cora.example.org/rest/record/diva-output/output:123</url>
            </update>
        </actionLinks>
    </record>
"""))

print(record.id)         # output:123
print(record.type)       # diva-output
print(record.data.findtext("./title"))  # Example
```

The same constructor also accepts the XML as a string:

```python
record = CoraRecord("""
    <record>
        <data><output><recordInfo><id>output:123</id></recordInfo></output></data>
    </record>
""")
```

For a new record, pass the data group itself to `create_record()` rather than
wrapping and submitting a complete `<record>`:

```python
data_group = ET.fromstring("<output>...</output>")
created = cora_client.create_record(
    data_group,
    record_type="diva-output",
)
```

#### `CoraRecordList`

`CoraRecordList[T]` represents one Cora list/search response page:

```python
CoraRecordList(
    records: list[T],
    from_no: int = 0,
    to_no: int = 0,
    total_no: int = 0,
)
```

It is generic, but performs no runtime type checks. Its fields are:

| Member     | Type      | Meaning                          |
| ---------- | --------- | -------------------------------- |
| `records`  | `list[T]` | Records in response order.       |
| `from_no`  | `int`     | Start position reported by Cora. |
| `to_no`    | `int`     | End position reported by Cora.   |
| `total_no` | `int`     | Total matches reported by Cora.  |

`list_records()` and `search_records()` return
`CoraRecordList[CoraRecord]`. `get_incoming_links()` returns
`CoraRecordList[CoraRecordToRecordLink]`. Pagination values are preserved even
when `records` is empty:

```python
result = cora_client.search_records(
    search_id="diva-outputSearch",
    search_data=search_data,
)

print(result.from_no, result.to_no, result.total_no)
for record in result.records:
    print(record.type, record.id)
```

`CoraRecordList` is a page container, not an automatic paginator. Iterating
`records` only visits that page, and `len(records)` need not equal `total_no`.
The current `list_records()` and `search_records()` methods each perform one
request. For subsequent search pages, include the desired paging fields in
`search_data` and call `search_records()` again.

Manual construction is also available for tests and adapters:

```python
page = CoraRecordList(
    records=[record],
    from_no=1,
    to_no=1,
    total_no=10,
)
```

`CoraRecordToRecordLink` is a separate XML wrapper for incoming-link entries. It
retains the complete XML in `xml` and exposes `from_record_type`,
`from_record_id`, `from_read_url`, `to_record_type`, and `to_record_id`.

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

Fetches one record page for a record type and returns a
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

### `index_record`

```python
indexed = cora_client.index_record(record)
```

Re-indexes a record by following its `index` action link. The action link must
be available to the authenticated user. On success, the method returns the
response as a `CoraRecord`. A missing link raises `ValueError`.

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
| `CoraLoginError`          | Application-token login failed or no example token matched |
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
`CoraValidationError` inherit from `CoraError`. `CoraLoginError` is separate from the
`CoraError` hierarchy. HTTP errors expose `code` and `message`;
`CoraValidationError.errors` contains the response's nonempty validation messages.
Operations return data or raise exceptions; they do not return success/failure
result wrappers.

## License

GPL-3.0-only. See [LICENSE.txt](LICENSE.txt).

GPL is a copyleft license, not a permissive license. Third-party integrators
should review its requirements before distributing software incorporating this
library.
