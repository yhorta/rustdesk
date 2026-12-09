#!/usr/bin/env python3
"""Aplica la marca RemoteStics sobre el código de RustDesk (solo Windows x64).

Se ejecuta desde la raíz del repositorio, con el submódulo libs/hbb_common
descargado. Necesita Pillow y el logo en remotestics/logo.png.
Si algún texto a reemplazar ya no existe (versión nueva de RustDesk), se detiene.
"""
import re
import sys
from pathlib import Path

from PIL import Image

APP = "RemoteStics"
EMPRESA = "Stics Consultores"

# Servidor propio (opcional). Vacío = servidores públicos de RustDesk.
SERVIDOR = ""  # ej. "soporte.tudominio.com"
CLAVE = ""     # contenido del archivo id_ed25519.pub de tu servidor

AQUI = Path(__file__).resolve().parent
RAIZ = Path.cwd()


def reemplazar(archivo, patron, nuevo):
    ruta = RAIZ / archivo
    texto = ruta.read_bytes().decode("utf-8")
    texto, n = re.subn(patron, lambda m: nuevo, texto)
    if n == 0:
        sys.exit(f"ERROR: no encontré {patron!r} en {archivo}")
    ruta.write_bytes(texto.encode("utf-8"))
    print(f"ok  {archivo}: {n} cambio(s)")


def nombre():
    reemplazar("libs/hbb_common/src/config.rs",
               r'APP_NAME: RwLock<String> = RwLock::new\("RustDesk"\.to_owned\(\)\)',
               f'APP_NAME: RwLock<String> = RwLock::new("{APP}".to_owned())')
    for archivo in ("Cargo.toml", "libs/portable/Cargo.toml"):
        reemplazar(archivo, r'ProductName = "RustDesk"', f'ProductName = "{APP}"')
        reemplazar(archivo, r'FileDescription = "RustDesk Remote Desktop"',
                   f'FileDescription = "{APP}"')
        reemplazar(archivo, r'OriginalFilename = "rustdesk\.exe"',
                   f'OriginalFilename = "{APP}.exe"')
    rc = "flutter/windows/runner/Runner.rc"
    for campo, valor in (("CompanyName", EMPRESA), ("FileDescription", APP),
                         ("ProductName", APP), ("OriginalFilename", f"{APP}.exe")):
        reemplazar(rc, rf'VALUE "{campo}", "[^"]*"', f'VALUE "{campo}", "{valor}"')
    # El instalador MSI no debe borrar el crédito de copyright original.
    reemplazar("res/msi/preprocess.py",
               r'license_content = re\.sub\(r"Purslane[^\n]*', "pass")


def acerca_de():
    """Marca en la pantalla Acerca de, conservando el crédito y copyright originales."""
    texto = (r"'RemoteStics es una marca de Stics Consultores.\n'"
             r" 'Versión de RustDesk modificada por Stics Consultores (2026). Código fuente: https://github.com/yhorta/rustdesk\n\n'"
             r" 'Copyright © ${DateTime")
    reemplazar("flutter/lib/desktop/pages/desktop_setting_page.dart",
               r"'Copyright © \$\{DateTime", texto)


def servidor():
    if not SERVIDOR and not CLAVE:
        return
    if not (SERVIDOR and CLAVE):
        sys.exit("ERROR: define SERVIDOR y CLAVE juntos, o ninguno")
    config = "libs/hbb_common/src/config.rs"
    reemplazar(config, r'RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\]',
               f'RENDEZVOUS_SERVERS: &[&str] = &["{SERVIDOR}"]')
    reemplazar(config, r'RS_PUB_KEY: &str = "[^"]*"', f'RS_PUB_KEY: &str = "{CLAVE}"')


def iconos():
    origen = AQUI / "logo.png"
    if not origen.exists():
        sys.exit("ERROR: falta remotestics/logo.png (cuadrado, idealmente 1024x1024)")
    logo = Image.open(origen).convert("RGBA")
    lado = max(logo.size)
    if lado < 256:
        sys.exit("ERROR: el logo debe medir al menos 256 px")
    # Si no es cuadrado, se centra sobre fondo transparente sin deformarlo.
    lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    lienzo.paste(logo, ((lado - logo.width) // 2, (lado - logo.height) // 2))

    tamanos = [(t, t) for t in (16, 24, 32, 48, 64, 128, 256)]
    for destino in ("res/icon.ico", "res/tray-icon.ico",
                    "flutter/windows/runner/resources/app_icon.ico",
                    "flutter/assets/icon.ico"):
        lienzo.save(RAIZ / destino, format="ICO", sizes=tamanos)
        print(f"ok  {destino}")
    lienzo.resize((512, 512), Image.LANCZOS).save(RAIZ / "flutter/assets/icon.png")
    print("ok  flutter/assets/icon.png")


if __name__ == "__main__":
    iconos()
    nombre()
    acerca_de()
    servidor()
    print(f"\nMarca {APP} aplicada.")
