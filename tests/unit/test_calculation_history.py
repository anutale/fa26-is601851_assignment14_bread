from app.operations.calculation_history import summarize_operand_counts


def test_summarize_operand_counts_calculates_count_and_average():
    total, average = summarize_operand_counts([2, 3, 4])

    assert total == 3
    assert average == 3


def test_summarize_operand_counts_returns_zeroes_for_empty_history():
    assert summarize_operand_counts([]) == (0, 0.0)
