'use strict';

(function () {
  const fileInput = document.getElementById('refImg');
  if (!fileInput) return;

  const preview = document.createElement('img');
  preview.className = 'jn-upload-preview';
  preview.alt = 'Selected custom design reference preview';
  fileInput.insertAdjacentElement('afterend', preview);

  fileInput.addEventListener('change', () => {
    const file = fileInput.files && fileInput.files[0];
    if (!file) {
      preview.style.display = 'none';
      preview.removeAttribute('src');
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      preview.src = String(ev.target.result || '');
      preview.style.display = 'block';
    };
    reader.readAsDataURL(file);
  });
})();
