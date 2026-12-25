'use strict';

(function () {
  const chatLog = document.querySelector('.jn-chat-log');
  if (chatLog) {
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  const productSelect = document.getElementById('negProduct');
  const subjectInput = document.getElementById('negSubject');
  if (productSelect && subjectInput) {
    productSelect.addEventListener('change', () => {
      if (!subjectInput.value.trim() && productSelect.value) {
        const text = productSelect.options[productSelect.selectedIndex].text.split('(')[0].trim();
        subjectInput.value = `Price enquiry for ${text}`;
      }
    });
  }
})();
