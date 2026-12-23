"""Reusable, side-effect-free functions for Booksd."""


def normalize_query(value, max_length=100):
    """Trim a search query and limit its length."""

    return value.strip()[:max_length]


def join_metadata(*values):
    """Remove empty values and join the remaining values as text."""

    return " · ".join(
        map(str, filter(None, values))
    )


def prioritize_exact_matches(results, query):
    """Return a new list with exact title matches first."""

    normalized_query = query.casefold()

    return sorted(
        results,
        key=lambda item: item["title"].casefold() != normalized_query
    )


def exclude_record(records, record_id):
    """Return a new list excluding the record with the given ID."""

    return list(
        filter(
            lambda record: record["id"] != record_id,
            records
        )
    )


def parse_reading_activity(status, rating, favourite, valid_statuses):
    """Validate form values and return normalized values for storage."""

    if status not in ("", *valid_statuses):
        raise ValueError("Invalid reading status.")

    if rating not in ("", "1", "2", "3", "4", "5"):
        raise ValueError("Rating must be between 1 and 5.")

    if favourite not in ("0", "1"):
        raise ValueError("Invalid favourite value.")

    return (
        status or None,
        int(rating) if rating else None,
        int(favourite)
    )