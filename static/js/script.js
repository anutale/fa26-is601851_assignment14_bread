window.calculationValidation = (() => {
  const operationTypes = new Set([
    'addition',
    'subtraction',
    'multiplication',
    'division',
    'modulus'
  ]);
  const numberPattern = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;

  function validate(type, inputValue) {
    if (!operationTypes.has(type)) {
      return { valid: false, error: 'Select a valid operation type.' };
    }

    const values = inputValue.split(',').map(value => value.trim());
    if (values.some(value => value === '' || !numberPattern.test(value))) {
      return { valid: false, error: 'Enter only valid numbers separated by commas.' };
    }

    const inputs = values.map(Number);
    if (!inputs.every(Number.isFinite)) {
      return { valid: false, error: 'Each number must be finite.' };
    }

    if (inputs.length < 2) {
      return { valid: false, error: 'Enter at least two numbers.' };
    }

    if (type === 'division' && inputs.slice(1).some(value => value === 0)) {
      return { valid: false, error: 'Division by zero is not allowed.' };
    }
    if (type === 'modulus' && inputs.slice(1).some(value => value === 0)) {
      return { valid: false, error: 'Modulus by zero is not allowed.' };
    }

    return { valid: true, inputs };
  }

  return {
    isValidType: type => operationTypes.has(type),
    validate
  };
})();
