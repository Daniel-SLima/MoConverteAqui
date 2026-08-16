from pathlib import Path

from moconverte.services.outputs import safe_output_path


def test_safe_output_path_preserves_source_and_avoids_collisions(tmp_path: Path):
    source = tmp_path / "recibo.pdf"
    source.write_bytes(b"original")

    target = safe_output_path(source, tmp_path, "comprimido")
    target.write_bytes(b"first")
    second = safe_output_path(source, tmp_path, "comprimido")

    assert source.read_bytes() == b"original"
    assert target.name == "recibo_comprimido.pdf"
    assert second.name == "recibo_comprimido_2.pdf"
