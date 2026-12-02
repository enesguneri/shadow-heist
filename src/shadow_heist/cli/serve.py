"""Web arayüzünü başlatır.

Kullanım:
    python -m shadow_heist.cli.serve            → http://127.0.0.1:8000
    python -m shadow_heist.cli.serve --open     → tarayıcıyı da açar

Sunucu yalnızca bu bilgisayardan erişilebilir (127.0.0.1); ağdaki diğer cihazlara açık değildir.
"""

import argparse
import sys
import threading
import webbrowser

import uvicorn

from shadow_heist.server.app import create_app


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Shadow Heist web arayüzü")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="Tarayıcıyı otomatik aç")
    args = parser.parse_args()

    url = f"http://127.0.0.1:{args.port}"
    print(f"Shadow Heist: {url}  (durdurmak için Ctrl+C)")
    if args.open:
        # Sunucu ayağa kalkmadan sayfa açılmasın diye kısa bir gecikme.
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(create_app(), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
