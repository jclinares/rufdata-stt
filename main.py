import os
import sys
from pathlib import Path

MODELO = "sherpa-onnx-whisper-base"

ARCHIVOS = [
    "base-encoder.int8.onnx",
    "base-decoder.int8.onnx",
    "base-tokens.txt"
]

# Directorios principales donde buscar
DIRECTORIOS_BASE = [
    "/usr/src/node-red",
    "/data",
    "/files",
    "/mnt",
    "/app",
    "/opt",
    "/home",
    "/var/lib",
    "/workspace"
]

MAX_DIRECTORIOS = 2000
MAX_PROFUNDIDAD = 7


def buscar_modelo():

    encontrados = []
    revisados = 0
    errores = []
    visitados = set()

    # Agregar directorio actual y HOME
    bases = DIRECTORIOS_BASE + [
        os.getcwd(),
        str(Path.home())
    ]

    for base in bases:

        raiz_base = Path(base)

        if not raiz_base.is_dir():
            continue

        for raiz, carpetas, archivos in os.walk(
            raiz_base,
            topdown=True,
            followlinks=False
        ):

            if revisados >= MAX_DIRECTORIOS:
                return encontrados, revisados, errores

            ruta = Path(raiz)

            # Evitar revisar dos veces el mismo directorio
            ruta_real = str(ruta.resolve())

            if ruta_real in visitados:
                carpetas[:] = []
                continue

            visitados.add(ruta_real)
            revisados += 1

            profundidad = (
                len(ruta.parts) - len(raiz_base.parts)
            )

            # Evitar directorios innecesarios
            carpetas[:] = [
                carpeta
                for carpeta in carpetas
                if carpeta not in {
                    "node_modules",
                    ".git",
                    ".venv",
                    "__pycache__",
                    "site-packages",
                    "python-envs"
                }
            ]

            if profundidad >= MAX_PROFUNDIDAD:
                carpetas[:] = []

            # Buscar carpeta del modelo
            if ruta.name == MODELO:

                archivos_modelo = {}

                for nombre in ARCHIVOS:

                    archivo = ruta / nombre

                    archivos_modelo[nombre] = {
                        "existe": archivo.is_file(),
                        "tamano_mb": (
                            round(
                                archivo.stat().st_size
                                / (1024 * 1024),
                                2
                            )
                            if archivo.is_file()
                            else None
                        )
                    }

                completo = all(
                    dato["existe"]
                    for dato in archivos_modelo.values()
                )

                encontrados.append({
                    "ruta": str(ruta),
                    "archivos": archivos_modelo,
                    "completo": completo
                })

                if completo:
                    return encontrados, revisados, errores

                carpetas[:] = []

    return encontrados, revisados, errores


def main(msg):

    request_id = msg.get("requestId")

    try:

        import sherpa_onnx
        import numpy
        import soundfile

        encontrados, revisados, errores = buscar_modelo()

        modelo_encontrado = any(
            item["completo"]
            for item in encontrados
        )

        return {
            "payload": {
                "0k": True,
                "servicio": "RUFDATA STT",
                "mensaje": "Busqueda finalizada",
                "python": sys.version,
                "sherpa_onnx": True,
                "numpy": numpy.__version__,
                "soundfile": soundfile.__version__,
                "modelo": MODELO,
                "modelo_encontrado": modelo_encontrado,
                "directorios_revisados": revisados,
                "rutas_encontradas": encontrados,
                "errores": errores
            },
            "requestId": request_id
        }

    except Exception as e:

        return {
            "payload": {
                "ok": False,
                "error": str(e)
            },
            "requestId": request_id
        }