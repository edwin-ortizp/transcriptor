"""Baja de Hugging Face un modelo GGUF que usa Hex, lo verifica y lo deja listo para una release de GitHub.

Uso:  python tools/empaquetar_modelos_hex.py [carpeta_salida] [modelo]
Por defecto escribe en ./dist el modelo "cohere-transcribe-2". Lo usa el flujo
.github/workflows/modelos-hex.yml, que crea la release "modelos-hex-v1" (CHG-025).

El .gguf va sin cambios y con su nombre exacto, porque Hex reconoce un modelo de su
catálogo por nombre y tamaño en %LOCALAPPDATA%\\hex\\models\\. Como GitHub no acepta
adjuntos de más de 2 GiB, el .zip se parte en trozos (.001, .002…) que se unen con
`copy /b` en Windows.
"""
import hashlib
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LICENSES = HERE / "licencias"
PART_BYTES = 1200 * 2**20
GITHUB_LIMIT = 2**31

MODELS = {
    "cohere-transcribe-2": {
        "file": "cohere-transcribe-2.0-Q8_0.gguf",
        "repository": "handy-computer/cohere-transcribe-2.0-gguf",
        "revision": "c5ee570b152bafdede71a08da15a10526d889209",
        "bytes": 2_352_361_856,
        "sha256": "5541edf296d1c2eac72aa299d653ad750dc1161c8986e1a3df560c3f1507d9ca",
        "license": "apache-2.0.txt",
        "hex_name": "Cohere Transcribe 2",
        "origin": """- Modelo original: Cohere Labs `cohere-transcribe-2.0` (commit 2562dea) — https://huggingface.co/CohereLabs/cohere-transcribe-2.0
- Licencia: Apache-2.0 (ver LICENSE.txt). Desarrollado por Cohere y Cohere Labs.
- Conversión a GGUF y cuantización Q8_0: handy-computer, con transcribe.cpp — https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf
- Cambios respecto al original: conversión de formato (Transformers -> GGUF) y cuantización Q8_0, hechas por handy-computer. Esta copia no modifica el archivo.""",
    },
}


def url(spec):
    return f"https://huggingface.co/{spec['repository']}/resolve/{spec['revision']}/{spec['file']}"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path, spec):
    """Falla si el archivo no tiene el tamaño y la huella fijados."""
    size = Path(path).stat().st_size
    if size != spec["bytes"]:
        raise SystemExit(f"{path}: {size} bytes, se esperaban {spec['bytes']}")
    digest = sha256(path)
    if digest != spec["sha256"]:
        raise SystemExit(f"{path}: SHA-256 {digest}, se esperaba {spec['sha256']}")


def download(spec, dest):
    print(f"Bajando {url(spec)}")
    with urllib.request.urlopen(url(spec)) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 24)


def origin_text(name, spec):
    return f"""# {spec['hex_name']} (GGUF, para Hex)

{spec['origin']}
- Archivo: `{spec['file']}`, {spec['bytes']} bytes, SHA-256 `{spec['sha256']}`, de {spec['repository']} en la revisión {spec['revision']}. Es el mismo que descarga Hex (anomalyco/hex) para el modelo "{spec['hex_name']}".
- Copia redistribuida para el proyecto transcriptor, por si Hugging Face no es accesible.

## Cómo usarlo en Hex (Windows)

Copia `{spec['file']}`, sin cambiarle el nombre, a `%LOCALAPPDATA%\\hex\\models\\` y elige "{spec['hex_name']}" en el selector de modelos de Hex.
Otra opción: en el selector, "Add model file…" y elige el archivo.
"""


def package(gguf, out, name, spec):
    """Verifica el .gguf y arma <name>.zip con el modelo, LICENSE.txt y ORIGEN.md."""
    verify(gguf, spec)
    zpath = Path(out) / f"{name}.zip"
    # el .gguf ya viene cuantizado: ZIP_STORED es casi igual de pequeño y mucho más rápido
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        z.write(gguf, f"{name}/{spec['file']}")
        z.write(LICENSES / spec["license"], f"{name}/LICENSE.txt")
        z.writestr(f"{name}/ORIGEN.md", origin_text(name, spec))
    return zpath


def split(zpath, part_bytes=PART_BYTES):
    """Parte el .zip en <zip>.001, .002… de part_bytes como máximo."""
    parts = []
    with open(zpath, "rb") as src:
        index = 1
        while True:
            part = Path(f"{zpath}.{index:03d}")
            written = 0
            with open(part, "wb") as dst:
                while written < part_bytes:
                    chunk = src.read(min(1 << 24, part_bytes - written))
                    if not chunk:
                        break
                    dst.write(chunk)
                    written += len(chunk)
            if written == 0:
                part.unlink()
                break
            parts.append(part)
            index += 1
    return parts


def write_sums(zpath, parts):
    sums = Path(zpath).parent / "sha256sums.txt"
    lines = [f"{sha256(p)}  {Path(p).name}" for p in [zpath, *parts]]
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums


def build(out, name, gguf=None, part_bytes=PART_BYTES):
    """Deja en out las partes del .zip y sha256sums.txt. Sin gguf, lo baja de Hugging Face."""
    spec = MODELS[name]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    downloaded = gguf is None
    if downloaded:
        gguf = out / spec["file"]
        download(spec, gguf)
    zpath = package(gguf, out, name, spec)
    if downloaded:
        Path(gguf).unlink()
    parts = split(zpath, part_bytes)
    if any(p.stat().st_size >= GITHUB_LIMIT for p in parts):
        raise SystemExit("Una parte supera 2 GiB: GitHub no la aceptará")
    sums = write_sums(zpath, parts)
    zpath.unlink()
    return parts, sums


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist")
    name = sys.argv[2] if len(sys.argv) > 2 else "cohere-transcribe-2"
    parts, sums = build(out, name)
    for p in [*parts, sums]:
        print(f"- {p} ({p.stat().st_size / 2**20:,.0f} MB)")


if __name__ == "__main__":
    main()
