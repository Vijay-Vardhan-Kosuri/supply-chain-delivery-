"""Semantic model version incrementer for training runs."""


def next_minor_version(existing_count: int) -> str:
    return f"1.{int(existing_count) + 1}.0"
