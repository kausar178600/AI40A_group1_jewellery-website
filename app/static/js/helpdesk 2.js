'use strict';

(function () {
  const thread = document.querySelector('.jn-ticket-thread');
  if (thread) {
    thread.scrollTop = thread.scrollHeight;
  }

  const fileInput = document.getElementById('hFile');
  if (fileInput) {
    const preview = document.createElement('img');
    preview.className = 'jn-ticket-attachment';
    preview.style.display = 'none';
    preview.alt = 'Selected helpdesk attachment preview';
    fileInput.insertAdjacentElement('afterend', preview);

    fileInput.addEventListener('change', () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        preview.style.display = 'none';
        return;
      }
      const reader = new FileReader();
      reader.onload = (ev) => {
        preview.src = String(ev.target.result || '');
        preview.style.display = 'block';
      };
      reader.readAsDataURL(file);
    });
  }
})();
