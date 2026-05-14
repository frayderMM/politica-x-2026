"""Login interactivo a X usando Playwright y guardado de sesion.

Este script se corre UNA SOLA VEZ por cuenta. Abre un navegador real, te
deja loguearte a mano (resuelves Cloudflare/captcha tu mismo) y guarda
las cookies + localStorage en data/auth/session.json. Despues el
recolector reusa ese archivo y nunca mas pide login.

Uso:
    python -m src.collection.login

Variables de entorno opcionales (.env):
    X_USERNAME      -> autocompleta usuario (igual debes confirmar)
    X_PASSWORD      -> autocompleta contrasena
    X_SESSION_PATH  -> ruta de salida (por defecto data/auth/session.json)
"""
from __future__ import annotations
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from src.utils.logger import setup_logger, logger


X_LOGIN_URL = "https://x.com/i/flow/login"
X_HOME_URL = "https://x.com/home"


def login_and_save_session(session_path: Path) -> None:
    """Abre un navegador para login manual y guarda la sesion."""
    session_path.parent.mkdir(parents=True, exist_ok=True)

    username = os.getenv("X_USERNAME", "")
    logger.info("Abriendo navegador para login manual en X...")
    if username:
        logger.info(f"Usuario sugerido: {username} (igual tendras que confirmar)")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=["--disable-blink-features=AutomationControlled"])
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            locale="es-PE",
        )
        page = context.new_page()
        page.goto(X_LOGIN_URL, wait_until="domcontentloaded")

        logger.info("=" * 60)
        logger.info("ACCION MANUAL REQUERIDA:")
        logger.info("  1. Loguea tu cuenta de X en la ventana que se abrio.")
        logger.info("  2. Si Cloudflare muestra un captcha, resuelvelo.")
        logger.info("  3. Cuando llegues a tu home (x.com/home), regresa aqui.")
        logger.info("  4. Presiona ENTER en esta terminal para guardar la sesion.")
        logger.info("=" * 60)
        input(">>> Presiona ENTER cuando estes logueado en x.com/home: ")

        # Verificacion rapida: el usuario deberia estar en una URL autenticada
        current_url = page.url
        if "login" in current_url or "i/flow" in current_url:
            logger.warning(f"URL actual: {current_url}")
            logger.warning("Parece que no completaste el login. Igual guardare la sesion.")

        context.storage_state(path=str(session_path))
        logger.success(f"Sesion guardada en: {session_path}")
        logger.info("Ya puedes correr el recolector: python -m src.collection.collect")
        browser.close()


def main() -> None:
    load_dotenv()
    setup_logger()
    session_path = Path(os.getenv("X_SESSION_PATH", "data/auth/session.json"))
    if session_path.exists():
        logger.warning(f"Ya existe una sesion en {session_path}.")
        resp = input("Sobrescribirla? [s/N]: ").strip().lower()
        if resp != "s":
            logger.info("Cancelado. La sesion existente se mantiene.")
            return
    login_and_save_session(session_path)


if __name__ == "__main__":
    main()
