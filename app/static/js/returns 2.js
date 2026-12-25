'use strict';

(function () {
  document.querySelectorAll('.js-return-review-form').forEach((form) => {
    form.addEventListener('submit', (ev) => {
      const statusSel = form.querySelector('select[name="status"]');
      if (statusSel && statusSel.value === 'rejected') {
        const reasonInput = form.querySelector('input[name="decision_reason"]');
        if (reasonInput && reasonInput.value.trim().length < 5) {
          ev.preventDefault();
          alert('Please enter a clear recorded reason when rejecting a return/exchange request.');
          reasonInput.focus();
        }
      }
    });
  });
})();
