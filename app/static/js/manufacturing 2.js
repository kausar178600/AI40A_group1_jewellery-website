'use strict';

(function () {
  const typeSelect = document.getElementById('mTargetType');
  const targetSelect = document.getElementById('mTargetId');
  if (!typeSelect || !targetSelect) return;

  const syncTargets = () => {
    const kind = typeSelect.value;
    let firstVisible = null;
    Array.from(targetSelect.options).forEach((opt) => {
      const optKind = opt.dataset.kind || (opt.text.startsWith('Order:') ? 'order' : 'custom');
      const match = optKind === kind;
      opt.hidden = !match;
      opt.disabled = !match;
      if (match && !firstVisible) firstVisible = opt;
    });
    if (firstVisible && (targetSelect.selectedOptions.length === 0 || targetSelect.selectedOptions[0].disabled)) {
      firstVisible.selected = true;
    }
  };

  typeSelect.addEventListener('change', syncTargets);
  syncTargets();
})();
