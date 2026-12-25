"""Project test runner interface; execution policy must be configured by the operator."""


def run_tests(*args: object, **kwargs: object) -> None:
    raise NotImplementedError("Project test execution has not been configured.")
