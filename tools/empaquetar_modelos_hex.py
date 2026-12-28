"""Baja de Hugging Face un modelo GGUF que usa Hex, lo verifica y lo deja listo para una release de GitHub.

Uso:  python tools/empaquetar_modelos_hex.py [carpeta_salida] [--existentes archivo] [modelo ...]
Por defecto escribe en ./dist todos los modelos de MODELS. Con --existentes (una lista de
nombres de adjuntos, uno por línea) se salta los modelos cuyo archivo de sumas ya está. Lo usa el flujo
.github/workflows/modelos-hex.yml, que crea la release "modelos-hex-v1" (CHG-025)
y le suma lo que falte (CHG-026). Deja en carpeta_salida/assets.txt la lista de
archivos para subir.

El .gguf va sin cambios y con su nombre exacto, porque Hex reconoce un modelo de su
catálogo por nombre y tamaño en %LOCALAPPDATA%\\hex\\models\\. Como GitHub no acepta
adjuntos de más de 2 GiB, un .zip de más de 1.200 MiB se parte en trozos (.001,
.002…) que se unen con `copy /b` en Windows; uno más pequeño queda entero.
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
        "sums": "sha256sums.txt",
        "title": "Cohere Transcribe 2",
        "hex_name": "Cohere Transcribe 2",
        "what": 'el modelo "Cohere Transcribe 2"',
        "origin": """- Modelo original: Cohere Labs `cohere-transcribe-2.0` (commit 2562dea) — https://huggingface.co/CohereLabs/cohere-transcribe-2.0
- Licencia: Apache-2.0 (ver LICENSE.txt). Desarrollado por Cohere y Cohere Labs.
- Conversión a GGUF y cuantización Q8_0: handy-computer, con transcribe.cpp — https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf
- Cambios respecto al original: conversión de formato (Transformers -> GGUF) y cuantización Q8_0, hechas por handy-computer. Esta copia no modifica el archivo.""",
    },
    # Hex lo baja aparte de cada modelo; si falta, lo reintenta en cada dictado (CHG-026).
    "silero-vad-v6.2": {
        "file": "silero-vad-v6.2-F32.gguf",
        "repository": "handy-computer/silero-vad-v6.2-gguf",
        "revision": "a9b2d61c20ae4ddf3644edb34969e8185a485448",
        "bytes": 1_241_056,
        "sha256": "0d871a800c420fdd5d1b17a3aea4296d1c39608f0ff4a9295eb76457eb1c88e6",
        "license": "silero-vad-mit.txt",
        "sums": "silero-vad-v6.2-sha256sums.txt",
        "title": "Silero VAD v6.2, detector de voz de Hex",
        "hex_name": "Silero VAD v6.2",
        "what": "su detector de voz",
        "origin": """- Modelo original: Silero VAD (`snakers4/silero-vad`) de Silero Team — https://github.com/snakers4/silero-vad
- Licencia: MIT (ver LICENSE.txt).
- Conversión a GGUF: handy-computer, con transcribe.cpp — https://huggingface.co/handy-computer/silero-vad-v6.2-gguf
- Cambios respecto al original (NOTICE de handy-computer): convirtió snakers4/silero-vad en el commit 5cd7945 a GGUF para transcribe.cpp. La conversión reempaqueta los pesos, renombra y reordena los tensores; no los reentrena ni ajusta. Esta copia no modifica el archivo.
- Sin este archivo, Hex intenta bajarlo de Hugging Face en cada dictado.""",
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
    return f"""# {spec['title']} (GGUF, para Hex)

{spec['origin']}
- Archivo: `{spec['file']}`, {spec['bytes']} bytes, SHA-256 `{spec['sha256']}`, de {spec['repository']} en la revisión {spec['revision']}. Es el mismo que descarga Hex (anomalyco/hex) para {spec['what']}.
- Copia redistribuida para el proyecto transcriptor, por si Hugging Face no es accesible.

## Cómo usarlo en Hex (Windows)

{use_text(spec)}
"""


def use_text(spec):
    copy = f"Copia `{spec['file']}`, sin cambiarle el nombre, a `%LOCALAPPDATA%\\hex\\models\\`"
    if spec["file"].startswith("silero-vad"):
        return copy + ", junto al modelo, y vuelve a abrir Hex desde la bandeja."
    return (copy + f' y elige "{spec["hex_name"]}" en el selector de modelos de Hex.\n'
            'Otra opción: en el selector, "Add model file…" y elige el archivo.')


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


def write_sums(zpath, parts, spec):
    sums = Path(zpath).parent / spec["sums"]
    lines = [f"{sha256(p)}  {Path(p).name}" for p in [zpath, *parts]]
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums


def build(out, name, gguf=None, part_bytes=PART_BYTES):
    """Deja en out el .zip (o sus partes, si pasa de part_bytes) y su archivo de sumas.
    Sin gguf, lo baja de Hugging Face. Devuelve (archivos para subir, archivo de sumas)."""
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
    if zpath.stat().st_size <= part_bytes:
        return [zpath], write_sums(zpath, [], spec)
    parts = split(zpath, part_bytes)
    if any(p.stat().st_size >= GITHUB_LIMIT for p in parts):
        raise SystemExit("Una parte supera 2 GiB: GitHub no la aceptará")
    sums = write_sums(zpath, parts, spec)
    zpath.unlink()
    return parts, sums


def main():
    args = sys.argv[1:]
    existing = set()
    if "--existentes" in args:
        i = args.index("--existentes")
        existing = set(Path(args[i + 1]).read_text(encoding="utf-8").split())
        del args[i:i + 2]
    out = Path(args[0]) if args else Path("dist")
    out.mkdir(parents=True, exist_ok=True)
    names = args[1:] or list(MODELS)
    for name in names:
        if name not in MODELS:
            raise SystemExit(f"Modelo desconocido: {name}. Opciones: {', '.join(MODELS)}")
    names = [n for n in names if MODELS[n]["sums"] not in existing]
    assets = []
    for name in names:
        files, sums = build(out, name)
        assets += [*files, sums]
    (out / "assets.txt").write_text("".join(f"{a}\n" for a in assets), encoding="utf-8")
    for a in assets:
        print(f"- {a} ({a.stat().st_size / 2**20:,.1f} MB)")


if __name__ == "__main__":
    main()
