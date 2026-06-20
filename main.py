from argparse import ArgumentParser, Namespace

from parser import parse


def entry_point(args: list[str] = None) -> str | int | None:
    parser = ArgumentParser(prog="vac_hh", description="Парсер вакансий в hh.ru")

    parser.add_argument(
        "run_mode",
        nargs="?",
        default="help",
        choices=["parser", "filler"],
        help="Режим запуска: parser (полный парсинг), filler (донасыщение необработанны вакансий)",
    )

    try:
        parsed_args: Namespace = parser.parse_args(args)
    except SystemExit as e:
        return e.code if e.code is not None else 1

    try:
        return dispatch_action(parsed_args)

    except KeyboardInterrupt:
        return 130
    except Exception:
        return 1


def dispatch_action(args: Namespace) -> int:
    run_mode = args.run_mode

    if run_mode == "parser":
        parse()
    elif run_mode == "filler":
        pass

    else:
        raise ValueError(f"Неизвестное действие: {run_mode}")

    return 0
