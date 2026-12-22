"""

ID filtering for logging.

"""


__all__ = [
    "Filter",
]


class Filter(object):
    """ Filter for packet and frame IDs, used to select what gets logged. """

    def __init__(self) -> None:
        self.allowed_ids: set[int] = set()
        self.denied_ids: set[int] = set()

    def allow_ids(self, ids: set[int]) -> None:
        """ Allow only the given IDs, in addition to those allowed before. """
        self.allowed_ids.update(ids)

    def deny_ids(self, ids: set[int]) -> None:
        """ Deny the given IDs, in addition to those denied before. """
        self.denied_ids.update(ids)

    def filter(self, target_id: int | None) -> bool:
        """ Return True if an ID should be filtered out. None is never filtered out. """
        if target_id is not None:
            if self.allowed_ids and target_id not in self.allowed_ids:
                return True
            if self.denied_ids and target_id in self.denied_ids:
                return True
        return False
