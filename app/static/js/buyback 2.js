'use strict';

(function () {
  const rateSelect = document.getElementById('bbRate');
  const weightInput = document.getElementById('bbWeight');
  const liveNote = document.getElementById('bbLivePreview');
  if (!rateSelect || !weightInput || !liveNote) return;

  const updatePreview = () => {
    const opt = rateSelect.options[rateSelect.selectedIndex];
    const ratePerGram = parseFloat((opt && opt.dataset.rate) || '0');
    const weight = parseFloat(weightInput.value || '0');
    if (ratePerGram > 0 && weight > 0) {
      const gross = ratePerGram * weight;
      const deduction = gross * 0.02;
      const net = gross - deduction;
      liveNote.textContent = `Live Indicative Estimate: NPR ${Math.round(net).toLocaleString()} (after 2% inspection deduction; subject to physical hallmark check).`;
    } else {
      liveNote.textContent = '';
    }
  };

  rateSelect.addEventListener('change', updatePreview);
  weightInput.addEventListener('input', updatePreview);
  updatePreview();
})();
