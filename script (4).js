// Basic client-side checks + nice submit state
document.addEventListener('DOMContentLoaded', function(){
  const form = document.getElementById('predictForm');
  const submitBtn = document.getElementById('submitBtn');
  const resetBtn = document.getElementById('resetBtn');

  form.addEventListener('submit', (e) => {
    // Simple client validations (HTML has required, but double-check)
    const age = Number(form.age.value);
    const bmi = Number(form.bmi.value);
    const glu = Number(form.avg_glucose_level.value);

    if (isNaN(age) || age < 0 || age > 120) {
      e.preventDefault();
      alert('Please enter a valid age between 0 and 120.');
      return;
    }
    if (isNaN(bmi) || bmi < 5 || bmi > 80) {
      e.preventDefault();
      alert('Please enter a realistic BMI (5 - 80).');
      return;
    }
    if (isNaN(glu) || glu < 40 || glu > 400) {
      e.preventDefault();
      alert('Please enter a realistic average glucose level (40 - 400).');
      return;
    }

    // show submitting state
    submitBtn.disabled = true;
    submitBtn.textContent = 'Predicting...';
  });

  // Re-enable button on reset
  resetBtn.addEventListener('click', () => {
    submitBtn.disabled = false;
    submitBtn.textContent = 'Predict Risk';
  });
});
