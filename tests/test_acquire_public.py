import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "phase0_2_1" / "scripts" / "acquire_public.py"
FAKE_REQUESTS = types.SimpleNamespace(get=lambda *_args, **_kwargs: None)
FAKE_CLIENT = types.SimpleNamespace(Client=object)
FAKE_PC = types.SimpleNamespace(sign=lambda item: item)
SPEC = importlib.util.spec_from_file_location("acquire_public", MODULE_PATH)
acquire_public = importlib.util.module_from_spec(SPEC)
with patch.dict(
    sys.modules,
    {
        "requests": FAKE_REQUESTS,
        "pystac_client": FAKE_CLIENT,
        "planetary_computer": FAKE_PC,
    },
):
    SPEC.loader.exec_module(acquire_public)


class FakeResponse:
    def __init__(self, payload, status_code=200, headers=None):
        self.payload = payload
        self.status_code = status_code
        self.headers = headers or {}
        self.closed = False

    def raise_for_status(self):
        if self.status_code >= 400:
            error = RuntimeError(f"HTTP {self.status_code}")
            error.response = self
            raise error

    def iter_content(self, chunk_size):
        yield self.payload

    def close(self):
        self.closed = True


class TestResumableDownload(unittest.TestCase):
    def test_download_writes_atomically_and_removes_partial(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "asset.tif"
            response = FakeResponse(b"abcd", headers={"Content-Length": "4"})
            session = types.SimpleNamespace(get=lambda *_a, **_kw: response)

            result = acquire_public.download_asset(
                "https://example.test/asset.tif", target, session=session, sleep=lambda _: None
            )

            self.assertEqual(result.read_bytes(), b"abcd")
            self.assertFalse(target.with_name(target.name + ".part").exists())
            self.assertTrue(response.closed)

    def test_download_resumes_existing_partial_with_range_header(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "asset.tif"
            partial = target.with_name(target.name + ".part")
            partial.write_bytes(b"ab")
            response = FakeResponse(
                b"cd", status_code=206, headers={"Content-Length": "2"}
            )
            calls = []

            def get(_url, **kwargs):
                calls.append(kwargs)
                return response

            session = types.SimpleNamespace(get=get)
            acquire_public.download_asset(
                "https://example.test/asset.tif", target, session=session, sleep=lambda _: None
            )

            self.assertEqual(target.read_bytes(), b"abcd")
            self.assertEqual(calls[0]["headers"], {"Range": "bytes=2-"})

    def test_transient_error_retries_with_backoff(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "asset.tif"
            response = FakeResponse(b"x", headers={"Content-Length": "1"})
            calls = []
            delays = []

            def get(_url, **_kwargs):
                calls.append(True)
                if len(calls) == 1:
                    raise OSError("temporary connection failure")
                return response

            session = types.SimpleNamespace(get=get)
            acquire_public.download_asset(
                "https://example.test/asset.tif",
                target,
                session=session,
                sleep=delays.append,
            )

            self.assertEqual(len(calls), 2)
            self.assertEqual(delays, [1.0])
            self.assertEqual(target.read_bytes(), b"x")


class TestCertifiedAoiGate(unittest.TestCase):
    def test_current_blocked_manifest_rejects_aoi(self):
        path = PROJECT_ROOT / "raw" / "boundaries" / "HMDA_2008_CERTIFIED.geojson"
        with self.assertRaisesRegex(ValueError, "not marked CERTIFIED"):
            acquire_public.identify_certified_boundary(path)


if __name__ == "__main__":
    unittest.main()
