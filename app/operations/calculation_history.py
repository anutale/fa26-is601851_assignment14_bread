from collections.abc import Iterable


def summarize_operand_counts(operand_counts: Iterable[int]) -> tuple[int, float]:
    """Return the calculation count and average operands per calculation."""
    counts = list(operand_counts)
    total_calculations = len(counts)
    average_operands = (
        sum(counts) / total_calculations if total_calculations else 0.0
    )
    return total_calculations, average_operands
