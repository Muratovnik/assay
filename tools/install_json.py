"""Reject ambiguous keys in client installation evidence."""


def unique_object(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields
