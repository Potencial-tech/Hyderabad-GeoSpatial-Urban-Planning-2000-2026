import importlib.util
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from pypdf import PdfWriter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "scripts" / "audit_project.py"
SPEC = importlib.util.spec_from_file_location("audit_project", MODULE_PATH)
audit_project = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit_project)


class TestTabularAudit(unittest.TestCase):
    def test_csv_with_unique_header_and_rows_passes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "source.csv"
            path.write_text("village_code,population\n001,42\n", encoding="utf-8")

            result = audit_project.audit_csv(path)

        self.assertEqual(result["audit_status"], "PASSED")
        self.assertEqual(result["row_count"], 1)
        self.assertEqual(result["column_count"], 2)

    def test_csv_duplicate_and_blank_headers_warn(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "source.csv"
            path.write_text("code,,code\n001,unused,001\n", encoding="utf-8")

            result = audit_project.audit_csv(path)

        self.assertEqual(result["audit_status"], "WARNING")
        self.assertIn("blank column name", result["audit_notes"])
        self.assertIn("duplicate column name", result["audit_notes"])

    def test_empty_csv_fails(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "source.csv"
            path.write_bytes(b"")

            with self.assertRaisesRegex(ValueError, "no header"):
                audit_project.audit_csv(path)

    def test_xlsx_workbook_xml_and_sheet_pass(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "source.xlsx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("[Content_Types].xml", "<Types/>")
                archive.writestr(
                    "xl/workbook.xml",
                    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<sheets><sheet name="PCA" sheetId="1" r:id="rId1"/></sheets></workbook>',
                )
                archive.writestr(
                    "xl/_rels/workbook.xml.rels",
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
                )
                archive.writestr(
                    "xl/worksheets/sheet1.xml",
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
                )

            result = audit_project.audit_excel(path)

        self.assertEqual(result["audit_status"], "PASSED")
        self.assertEqual(result["sheet_names"], "PCA")


class TestDocumentAudit(unittest.TestCase):
    def test_pdf_signature_and_eof_pass(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "dchb.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=612, height=792)
            with path.open("wb") as stream:
                writer.write(stream)

            result = audit_project.audit_pdf(path)

        self.assertEqual(result["audit_status"], "WARNING")
        self.assertEqual(result["page_count"], 1)
        self.assertEqual(result["text_page_count"], 0)
        self.assertIn("visual/OCR review", result["audit_notes"])


class TestRasterAudit(unittest.TestCase):
    class Mask:
        size = 2

    class Dataset:
        crs = "EPSG:32644"
        width = 2
        height = 1
        count = 1
        dtypes = ("uint16",)
        nodata = 0
        bounds = (1, 2, 3, 4)
        res = (30.0, -30.0)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def block_windows(self, _band):
            return iter([(0, None)])

        def read_masks(self, _band, window=None):
            return TestRasterAudit.Mask()

    def test_raster_with_crs_and_dimensions_passes(self):
        numpy = types.SimpleNamespace(count_nonzero=lambda _mask: 2)
        rasterio = types.SimpleNamespace(open=lambda _path: self.Dataset())
        with patch.dict("sys.modules", {"numpy": numpy, "rasterio": rasterio}):
            result = audit_project.audit_raster(Path("scene.tif"))

        self.assertEqual(result["audit_status"], "PASSED")
        self.assertEqual(result["band_count"], 1)
        self.assertEqual(result["valid_data_fraction_by_band"], "1.00000000")

    def test_raster_without_crs_warns(self):
        dataset = self.Dataset()
        dataset.crs = None
        numpy = types.SimpleNamespace(count_nonzero=lambda _mask: 2)
        rasterio = types.SimpleNamespace(open=lambda _path: dataset)
        with patch.dict("sys.modules", {"numpy": numpy, "rasterio": rasterio}):
            result = audit_project.audit_raster(Path("scene.tif"))

        self.assertEqual(result["audit_status"], "WARNING")
        self.assertIn("missing CRS", result["audit_notes"])


class TestVectorAudit(unittest.TestCase):
    class Values:
        def __init__(self, values):
            self.values = values

        def sum(self):
            return sum(self.values)

        def __call__(self):
            return self

    class InvertibleValues(Values):
        def __invert__(self):
            return TestVectorAudit.Values([not value for value in self.values])

    class Geometry:
        def __init__(self, valid=True):
            self.valid = valid
            self.isna = TestVectorAudit.Values([False])
            self.is_empty = TestVectorAudit.Values([False])
            self.is_valid = TestVectorAudit.InvertibleValues([valid])
            self.geom_type = types.SimpleNamespace(
                value_counts=lambda: {"Polygon": 1}
            )

    class Frame:
        def __init__(self, crs="EPSG:32644", valid=True):
            self.geometry = TestVectorAudit.Geometry(valid)
            self.crs = crs
            self.columns = ["code", "geometry"]
            self.total_bounds = [1, 2, 3, 4]

        def __len__(self):
            return 1

        def duplicated(self):
            return TestVectorAudit.Values([False])

    def test_valid_vector_passes(self):
        geopandas = types.SimpleNamespace(
            read_file=lambda _path: self.Frame()
        )
        with patch.dict("sys.modules", {"geopandas": geopandas}):
            result = audit_project.audit_vector(Path("villages.gpkg"))

        self.assertEqual(result["audit_status"], "PASSED")
        self.assertEqual(result["feature_count"], 1)
        self.assertEqual(result["crs"], "EPSG:32644")

    def test_invalid_vector_warns(self):
        geopandas = types.SimpleNamespace(
            read_file=lambda _path: self.Frame(valid=False)
        )
        with patch.dict("sys.modules", {"geopandas": geopandas}):
            result = audit_project.audit_vector(Path("villages.geojson"))

        self.assertEqual(result["audit_status"], "WARNING")
        self.assertIn("invalid=1", result["audit_notes"])


class TestDatasetClassification(unittest.TestCase):
    def test_empty_expected_source_folder_is_not_acquired(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "raw" / "landsat").mkdir(parents=True)
            rows = audit_project.classify_raw_folders([], root=root)

        landsat = next(row for row in rows if row["dataset_folder"] == "raw/landsat")
        self.assertEqual(landsat["status"], "NOT_ACQUIRED")
        self.assertEqual(landsat["file_count"], 0)

    def test_folder_status_is_worst_file_status(self):
        rows = [
            {"relative_path": "raw/census2011/pca.csv", "audit_status": "PASSED", "audit_notes": ""},
            {"relative_path": "raw/census2011/dchb.pdf", "audit_status": "WARNING", "audit_notes": "checksum only"},
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "raw" / "census2011").mkdir(parents=True)
            result = audit_project.classify_raw_folders(rows, root=root)

        census = next(row for row in result if row["dataset_folder"] == "raw/census2011")
        self.assertEqual(census["status"], "WARNING")
        self.assertEqual(census["file_count"], 2)


if __name__ == "__main__":
    unittest.main()
