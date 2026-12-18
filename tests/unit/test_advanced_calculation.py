import uuid

import pytest

from app.models.calculation import Calculation, Modulus


def test_modulus_calculation_applies_remainders_sequentially():
    calculation = Calculation.create(
        calculation_type="modulus",
        user_id=uuid.uuid4(),
        inputs=[29, 6, 4],
    )

    assert isinstance(calculation, Modulus)
    assert calculation.get_result() == 1


def test_modulus_calculation_rejects_zero_divisor():
    calculation = Modulus(user_id=uuid.uuid4(), inputs=[29, 0])

    with pytest.raises(ValueError, match="Cannot use zero as a modulus"):
        calculation.get_result()
