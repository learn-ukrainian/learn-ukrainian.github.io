"""Product entry for the installed lu-machinery dispatcher: dispatch, wait, status and every other verb.

The release derives no product checkout and no shared-state anchor from its own location
(``lu_machinery.common.repo_root``). This entry names the primary checkout of the checkout that holds
it as the product, and as the shared-state anchor only when no host binding exists, as the in-tree
entry did by re-executing the primary's dispatcher: a linked worktree's files never become the
dispatcher's product inputs (its OPSEC linter, MCP configuration or sources server). On a bound host,
the host binding supplies the shared-state anchor and asserts that legacy primary variables match the
machinery checkout, so this entry leaves ``LEARN_UKRAINIAN_PRIMARY_REPO_ROOT`` unset. An inherited
product root naming a directory outside this repository is a caller's explicit product and is kept,
as ``scripts/__init__.py`` keeps it; an inherited shared-state anchor is kept.

The entry first re-executes itself under ``-I`` (which implies ``-E``, ``-P`` and ``-s``), so no
``lu_machinery`` import, here or in the release, can come from ``PYTHONPATH``, the user site or this
file's directory, and no in-tree dispatcher code runs from any checkout.
"""

import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # This interpreter and fixed argv lists throughout; no shell runs.
    if not sys.flags.isolated:
        argv = [sys.executable, "-I", os.path.abspath(__file__), *sys.argv[1:]]
        os.execv(sys.executable, argv)  # nosemgrep: python.lang.security.audit.dangerous-os-exec-audit
    from lu_machinery.common.repo_root import (
        PRIMARY_ROOT_ENV,
        PRODUCT_ROOT_ENV,
        StateRootError,
        configured_host_state_root,
        main_checkout_root,
    )

    checkout = Path(os.path.abspath(__file__)).parents[1]
    primary = main_checkout_root(checkout)
    inherited = os.environ.get(PRODUCT_ROOT_ENV)
    # Validate the invoking checkout against the host binding before substituting primary,
    # so an unregistered linked worktree cannot bypass host-context containment.
    try:
        has_host_binding = (
            configured_host_state_root(env={**os.environ, PRODUCT_ROOT_ENV: str(checkout)})
            is not None
        )
        checkout_valid = True
    except StateRootError:
        has_host_binding = True
        checkout_valid = False
    if has_host_binding and not checkout_valid:
        os.environ[PRODUCT_ROOT_ENV] = str(checkout)
    elif not inherited or main_checkout_root(Path(inherited)) == primary:
        os.environ[PRODUCT_ROOT_ENV] = str(primary)
    if not has_host_binding:
        os.environ.setdefault(PRIMARY_ROOT_ENV, str(primary))
    argv = [sys.executable, "-I", "-m", "lu_machinery.dispatch", *sys.argv[1:]]
    os.execv(sys.executable, argv)  # nosemgrep: python.lang.security.audit.dangerous-os-exec-audit
