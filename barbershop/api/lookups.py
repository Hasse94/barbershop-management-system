"""Shared lookup helpers for the routers."""

from fastapi import HTTPException, status


def get_or_404(repository, obj_id: int, label: str):
    """Load an object by id, or answer 404 Not Found.

    Args:
        repository: Any repository with a get(id) method.
        obj_id: The id from the URL.
        label: What to call it in the error, e.g. "Barber".
    """
    obj = repository.get(obj_id)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found.")
    return obj
