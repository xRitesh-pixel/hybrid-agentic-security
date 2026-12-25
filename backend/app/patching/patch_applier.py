"""Patch application is intentionally not automated in the starter project."""


def apply_patch(*args: object, **kwargs: object) -> None:
    raise NotImplementedError(
        "Review and validate proposed patches before implementing an application workflow."
    )
