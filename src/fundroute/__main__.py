"""Allow ``python -m fundroute`` to behave like the installed command."""

from fundroute.cli import main

raise SystemExit(main())
