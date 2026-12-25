import ast


def parse_python(source: str) -> ast.Module:
    """Parse Python source without executing it."""
    return ast.parse(source)
