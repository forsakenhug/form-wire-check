# Form Wire Check

A successful HTTP status does not prove that a server received the fields your browser sent. If a client puts a JSON header on an encoded form, a server can ignore its body and silently use defaults. This offline check catches that mismatch in browser/test captures and confirms expected field names are present.

```sh
python form_wire_check.py example.har --url https://example.invalid/layout --field name --field folderId
python -m unittest -v
```

Requires Python 3.10+, no dependencies. Use a synthetic or sanitized fixture; HARs can contain credentials and personal data. The checker does not replay traffic and does not print URLs, field names, or values in its reports. It checks every matching request by exact URL and method (POST by default). It requires the captured Content-Type header, rather than trusting the HAR's secondary MIME metadata. It checks field presence, not values, server behavior, or multipart bodies. Return codes: 0 passes, 1 contract failure (including no match), 2 invalid input.

## Example regression

[Xibo #4156](https://github.com/xibosignage/xibo/issues/4156) describes a URL-encoded body carrying a folder selection but labeled as JSON. The tests model the faulty header and the corrected request. This standalone tool was tested only on synthetic captures. It is not a modification of Xibo.
