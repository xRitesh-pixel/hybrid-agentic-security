"""Containerized verification runner interface.

Configure isolation, resource limits, and allowed images before adding execution.
"""


def run_in_container(*args: object, **kwargs: object) -> None:
    raise NotImplementedError("Container verification has not been configured.")
