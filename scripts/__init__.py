"""learn-ukrainian product code.

The installed lu_machinery package derives no product and no shared-state anchor: a process
names them through ``LU_PRODUCT_ROOT`` and ``LEARN_UKRAINIAN_PRIMARY_REPO_ROOT``
(``lu_machinery.common.repo_root``). Importing this package names the checkout it is in as
the product unless the caller configured another product. Product code reads its own
checkout's files: a value naming another checkout of this repository was inherited from a
parent process that ran there (the dispatcher on the primary starting a worker in a linked
worktree) and must not redirect it, so it is replaced. A value naming a directory outside this
repository is the caller's explicit product (a launcher or a test product tree) and is kept.
The shared-state anchor is the primary of that checkout when no host binding exists and the
caller did not already set one (a launcher, a release snapshot's unit), as the in-tree
machinery copy derived both. When a host binding exists (queried through
``lu_machinery.common.repo_root.configured_host_state_root``), the binding itself supplies
the shared-state anchor and asserts that legacy primary variables match the machinery
checkout, so importing this package leaves ``LEARN_UKRAINIAN_PRIMARY_REPO_ROOT`` unset.

This package still holds the retained in-tree machinery copy, and some product tools run on a
bare interpreter (the OPSEC scans in CI). Where the release is not installed, importing the
package binds nothing; product modules that need the release fail at their own import.
"""

import importlib.util
import os
from pathlib import Path

if importlib.util.find_spec("lu_machinery") is not None:
    from lu_machinery.common.repo_root import (
        PRIMARY_ROOT_ENV,
        PRODUCT_ROOT_ENV,
        StateRootError,
        configured_host_state_root,
        main_checkout_root,
    )

    _CHECKOUT = Path(os.path.abspath(__file__)).parents[1]
    _INHERITED = os.environ.get(PRODUCT_ROOT_ENV)
    # Validate this checkout against the host binding before keeping an inherited product root,
    # so code loaded from an unregistered checkout cannot ride on a launcher-supplied primary.
    try:
        _HAS_HOST_BINDING = (
            configured_host_state_root(env={**os.environ, PRODUCT_ROOT_ENV: str(_CHECKOUT)})
            is not None
        )
        _CHECKOUT_VALID = True
    except StateRootError:
        _HAS_HOST_BINDING = True
        _CHECKOUT_VALID = False
    if (
        not _CHECKOUT_VALID
        or not _INHERITED
        or main_checkout_root(Path(_INHERITED)) == main_checkout_root(_CHECKOUT)
    ):
        os.environ[PRODUCT_ROOT_ENV] = str(_CHECKOUT)
    if not _HAS_HOST_BINDING:
        os.environ.setdefault(PRIMARY_ROOT_ENV, str(main_checkout_root(_CHECKOUT)))
