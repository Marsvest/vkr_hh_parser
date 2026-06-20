from datetime import timedelta
from vac_hh.hh_tools2.scanner import Scanner, Mode


def parse() -> None:
    scanner = Scanner(mode=Mode.timedelta_split(td=timedelta(days=1)))
    scanner.make_scan_to_now()
