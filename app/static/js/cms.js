'use strict';

(function () {
  const form = document.getElementById('cmsForm');
  if (!form) return;

  const headingEl = document.getElementById('cmsFormHeading');
  const resetBtn = document.getElementById('cmsResetBtn');

  document.querySelectorAll('.js-edit-cms').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.getElementById('cmsContentId').value = btn.dataset.id || '';
      document.getElementById('cType').value = btn.dataset.type || 'banner';
      document.getElementById('cStatus').value = btn.dataset.status || 'published';
      document.getElementById('cTitle').value = btn.dataset.title || '';
      document.getElementById('cPromo').value = btn.dataset.promo || '';
      document.getElementById('cStart').value = btn.dataset.start || '';
      document.getElementById('cEnd').value = btn.dataset.end || '';
      document.getElementById('cEff').value = btn.dataset.eff || '';
      document.getElementById('cImg').value = btn.dataset.img || '';
      document.getElementById('cBody').value = btn.dataset.body || '';
      if (headingEl) headingEl.textContent = `Edit Content: ${btn.dataset.title || ''}`;
      if (resetBtn) resetBtn.style.display = 'inline-block';
      form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      form.reset();
      document.getElementById('cmsContentId').value = '';
      if (headingEl) headingEl.textContent = 'Create or Update Content Item';
      resetBtn.style.display = 'none';
    });
  }
})();
