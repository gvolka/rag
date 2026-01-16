"""Errors with a message meant for the user, shown without a traceback."""


class IndexMissing(Exception):
    """Nothing has been indexed yet, or another process has the index open."""


KNOWN_ERRORS = (IndexMissing,)
