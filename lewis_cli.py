"""CLI-точка входа: lewis init | lewis serve"""

import argparse
import os
import sys


def _ensure_path():
    root = os.path.dirname(os.path.abspath(__file__))
    if root not in sys.path:
        sys.path.insert(0, root)


def cmd_init():
    _ensure_path()
    from database.init_db import main as init_main

    init_main()


def cmd_migrate():
    _ensure_path()
    from alembic import command
    from alembic.config import Config

    root = os.path.dirname(os.path.abspath(__file__))
    cfg = Config(os.path.join(root, "alembic.ini"))
    command.upgrade(cfg, "head")
    print("Migrations applied (head).")


def cmd_serve(host: str, port: int, reload: bool):
    import uvicorn

    _ensure_path()
    uvicorn.run("main:app", host=host, port=port, reload=reload)


def main():
    parser = argparse.ArgumentParser(prog="lewis", description="Lewis platform CLI")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("init", help="Создать таблицы и admin-пользователя")
    sub.add_parser("migrate", help="Применить миграции Alembic (upgrade head)")

    serve_p = sub.add_parser("serve", help="Запустить сервер")
    serve_p.add_argument("--host", default=os.getenv("HOST", "0.0.0.0"))
    serve_p.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    serve_p.add_argument("--no-reload", action="store_true")

    args = parser.parse_args()

    if args.command == "init":
        cmd_init()
    elif args.command == "migrate":
        cmd_migrate()
    elif args.command == "serve":
        cmd_serve(args.host, args.port, reload=not args.no_reload)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
