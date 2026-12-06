"""Keep the former public import working while new code uses Lost Pet Watch API."""

import aiotasso_tierregister as legacy
import lost_pet_watch_api as current


def test_legacy_import_alias_exports_the_same_public_api():
    assert legacy.__all__ == current.__all__
    for name in current.__all__:
        assert getattr(legacy, name) is getattr(current, name)
