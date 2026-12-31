"""Console entry for the portable folder. No user-specified module loading."""
import sys

import audit_cod
import import_net
import invoice
import local_ui
import map_cod
import settle_cod

ENGINES = {
    "audit_cod.py": audit_cod.main,
    "map_cod.py": map_cod.main,
    "settle_cod.py": settle_cod.main,
    "import_net.py": import_net.main,
}


def main():
    args = sys.argv[1:]
    if args[:1] == ["--engine"]:
        if len(args) < 2 or args[1] not in ENGINES:
            return 2
        sys.argv = args[1:]
        return ENGINES[args[1]]()
    if args[:1] == ["--pdf-worker"]:
        if len(args) != 5:
            return 2
        invoice.worker()
        return 0
    if args not in ([], ["--no-browser"]):
        print("Open CODSettlementAuditor without arguments.")
        return 2
    local_ui.serve(open_browser=not args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
