"""CHG-025 y CHG-026: los modelos para Hex se verifican antes de empaquetarlos; las partes unidas dan el mismo zip."""
import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent / "tools"))
import empaquetar_modelos_hex as emh  # noqa: E402

DATA = b"GGUF" + bytes(range(256)) * 40


def fake_spec(data=DATA, name="cohere-transcribe-2"):
    spec = dict(emh.MODELS[name])
    spec.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return spec


class EmpaquetarModelosHexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.gguf = self.tmp / "entrada" / "cohere-transcribe-2.0-Q8_0.gguf"
        self.gguf.parent.mkdir()
        self.gguf.write_bytes(DATA)
        self.out = self.tmp / "dist"

    def test_rechaza_archivo_distinto(self):
        for spec in (fake_spec(DATA + b"x"), dict(fake_spec(), sha256="0" * 64)):
            with mock.patch.dict(emh.MODELS, {"cohere-transcribe-2": spec}):
                with self.assertRaises(SystemExit):
                    emh.build(self.out, "cohere-transcribe-2", gguf=self.gguf, part_bytes=4000)
            self.assertFalse(list(self.out.glob("*.zip*")))

    def test_partes_unidas_dan_el_zip(self):
        with mock.patch.dict(emh.MODELS, {"cohere-transcribe-2": fake_spec()}):
            parts, sums = emh.build(self.out, "cohere-transcribe-2", gguf=self.gguf, part_bytes=4000)
        self.assertGreaterEqual(len(parts), 2)
        self.assertEqual([p.name for p in parts][:2], ["cohere-transcribe-2.zip.001", "cohere-transcribe-2.zip.002"])
        joined = self.tmp / "unido.zip"
        joined.write_bytes(b"".join(p.read_bytes() for p in parts))
        expected = {line.split()[1]: line.split()[0] for line in sums.read_text().splitlines()}
        self.assertEqual(hashlib.sha256(joined.read_bytes()).hexdigest(), expected["cohere-transcribe-2.zip"])
        for p in parts:
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), expected[p.name])
        with zipfile.ZipFile(joined) as z:
            self.assertEqual(
                sorted(z.namelist()),
                ["cohere-transcribe-2/LICENSE.txt", "cohere-transcribe-2/ORIGEN.md",
                 "cohere-transcribe-2/cohere-transcribe-2.0-Q8_0.gguf"],
            )
            self.assertEqual(z.read("cohere-transcribe-2/cohere-transcribe-2.0-Q8_0.gguf"), DATA)
            self.assertIn("Apache License", z.read("cohere-transcribe-2/LICENSE.txt").decode())
            self.assertIn("%LOCALAPPDATA%\\hex\\models\\", z.read("cohere-transcribe-2/ORIGEN.md").decode())

    def test_modelo_pequeno_sin_partes(self):
        vad = self.tmp / "entrada" / "silero-vad-v6.2-F32.gguf"
        vad.write_bytes(DATA)
        with mock.patch.dict(emh.MODELS, {"silero-vad-v6.2": fake_spec(name="silero-vad-v6.2")}):
            files, sums = emh.build(self.out, "silero-vad-v6.2", gguf=vad)
        self.assertEqual([f.name for f in files], ["silero-vad-v6.2.zip"])
        self.assertEqual(sums.name, "silero-vad-v6.2-sha256sums.txt")
        self.assertFalse(list(self.out.glob("*.001")))
        self.assertEqual(sums.read_text().split()[0], hashlib.sha256(files[0].read_bytes()).hexdigest())

    def test_detector_lleva_licencia_mit(self):
        vad = self.tmp / "entrada" / "silero-vad-v6.2-F32.gguf"
        vad.write_bytes(DATA)
        with mock.patch.dict(emh.MODELS, {"silero-vad-v6.2": fake_spec(name="silero-vad-v6.2")}):
            files, _ = emh.build(self.out, "silero-vad-v6.2", gguf=vad)
        with zipfile.ZipFile(files[0]) as z:
            self.assertEqual(z.read("silero-vad-v6.2/silero-vad-v6.2-F32.gguf"), DATA)
            license_text = z.read("silero-vad-v6.2/LICENSE.txt").decode()
            self.assertIn("MIT License", license_text)
            self.assertIn("Silero Team", license_text)
            self.assertIn("5cd7945", z.read("silero-vad-v6.2/ORIGEN.md").decode())


if __name__ == "__main__":
    unittest.main()
