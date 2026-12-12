"""The admission scripts' shared error types.

A leaf module: it imports nothing from the scripts, so check_admission_closure.py and the
frozen-grammar modules under legacy/ share one class object for each error, whether
check_admission_closure.py is imported or run as __main__.
"""

from __future__ import annotations


class InputError(Exception):
    """A required input is missing, unreadable or malformed: UNRESOLVED, never a rung."""


class SelectorError(Exception):
    """A selector is outside the l9.selector/v1 grammar or does not fit its source."""
