import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("form_wire_check.py").resolve()
URL = "https://example.invalid/layout"
FORM = "application/x-www-form-urlencoded"


class FormWire(unittest.TestCase):
    def request(self, body="name=Untitled+Layout&folderId=2", types=(FORM,),
                url=URL, method="POST"):
        return {"request": {"url": url, "method": method,
                            "headers": [{"name": "cOntent-TYpe", "value": v} for v in types],
                            "postData": {"mimeType": FORM, **({"text": body} if body is not None else {})}}}

    def run_har(self, *entries):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "demo.har"
            file.write_text(json.dumps({"log": {"entries": entries}}), encoding="utf-8")
            r = subprocess.run([sys.executable, "-B", str(CLI), str(file), "--url", URL,
                                "--field", "name", "--field", "folderId"],
                               check=False, capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        return r.returncode, json.loads(r.stdout), r.stdout

    def test_json_header_over_a_real_form_string(self):
        result, out, _ = self.run_har(self.request(types=("application/json",)))
        self.assertEqual((result, out["problems"][0]["code"]), (1, "expected_one_form_content_type"))

    def test_real_form_header_and_media_parameters(self):
        result, out, _ = self.run_har(self.request(types=(FORM.upper() + "; charset=UTF-8",)))
        self.assertEqual((result, out), (0, {"matched": 1, "problems": []}))

    def test_case_sensitive_field_names_and_no_value_leak(self):
        result, out, raw = self.run_har(self.request("name=private_value&folderid=2"))
        self.assertEqual((result, out["problems"][0]["missing"]), (1, 1))
        self.assertNotIn("private_value", raw)
        self.assertNotIn(URL, raw)

    def test_percent_escaped_names_and_blank_values(self):
        self.assertEqual(self.run_har(self.request("name=&folder%49d=2"))[0], 0)

    def test_invalid_percent_or_utf8(self):
        for body in ("name=%X&folderId=2", "name=ok&folderId=%FF", '{"name":"bad"}'):
            with self.subTest(body=body):
                self.assertEqual(self.run_har(self.request(body))[1]["problems"][0]["code"],
                                 "invalid_form_encoding")

    def test_raw_text_required(self):
        self.assertEqual(self.run_har(self.request(None))[1]["problems"][0]["code"], "raw_body_missing")

    def test_duplicate_content_type_rejected(self):
        self.assertEqual(self.run_har(self.request(types=(FORM, FORM)))[0], 1)

    def test_no_unrelated_match(self):
        result, out, _ = self.run_har(self.request(url="https://other.invalid/layout"),
                                      self.request(method="GET"))
        self.assertEqual((result, out["matched"], out["problems"][0]["code"]), (1, 0, "matching_request_not_found"))

    def test_one_bad_request_out_of_two_matching_entries(self):
        result, out, _ = self.run_har(self.request(), self.request("name=1"))
        self.assertEqual((result, out["matched"], out["problems"][0]["entry"]), (1, 2, 2))
