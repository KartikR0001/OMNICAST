import base64
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "datasets/acquisition"))
from common import file_hashes, gcs_md5


def test_file_hashes(tmp_path, observe):
    p = tmp_path / "f.bin"
    p.write_bytes(b"omnicast")
    assert file_hashes(p, ("sha256", "md5")) == {
        "sha256": hashlib.sha256(b"omnicast").hexdigest(), "md5": hashlib.md5(b"omnicast").hexdigest()}
    observe(**file_hashes(p, ("sha256", "md5")))


def test_gcs_md5_header_parsing(observe):
    md5 = hashlib.md5(b"x").digest()
    hdr = {"x-goog-hash": f"crc32c=abc==,md5={base64.b64encode(md5).decode()}"}
    assert gcs_md5(hdr) == md5.hex()
    assert gcs_md5({}) is None
    observe(parsed_md5=gcs_md5(hdr), missing_header=gcs_md5({}))


def test_manifest_fixture_path_guard(tmp_path, observe):
    import pytest
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "datasets/validation"))
    from build_manifests import COLUMNS, FixtureInManifestError, guard_rows, write_csv

    bad_path_row = {c: "x" for c in COLUMNS}
    bad_path_row["file_path"] = "tests/fixtures/fake.wav"
    bad_path_row["data_class"] = "REAL"
    with pytest.raises(FixtureInManifestError):
        guard_rows([bad_path_row])

    bad_class_row = {c: "x" for c in COLUMNS}
    bad_class_row["file_path"] = "raw/fleurs/sample.wav"
    bad_class_row["data_class"] = "FIXTURE"
    with pytest.raises(FixtureInManifestError):
        write_csv(tmp_path / "out.csv", [bad_class_row])

    good_row = {c: "x" for c in COLUMNS}
    good_row["file_path"] = "raw/fleurs/sample.wav"
    good_row["data_class"] = "REAL"
    write_csv(tmp_path / "good.csv", [good_row])
    assert (tmp_path / "good.csv").exists()
    observe(fixture_path_row="FixtureInManifestError", fixture_class_row="FixtureInManifestError", real_row="written")
