"""Hazard check: hard rules that no model can override."""

from wicked_sorted.models import Category


def trash_forbidden(category: Category) -> bool:
    """True when an item may never be put in the trash.

    Hazardous items and items on the MassDEP waste-ban list are never Trash.
    """
    return category.hazardous or category.trash_banned
