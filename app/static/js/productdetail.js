'use strict';

(function () {
  // Gallery thumbnail switching
  const mainImg = document.getElementById('mainGalleryImg');
  const captionEl = document.getElementById('photoCaption');
  const zoomStage = document.getElementById('zoomStage');
  const zoomBtn = document.getElementById('zoomToggleBtn');

  document.querySelectorAll('.js-gallery-thumb').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.js-gallery-thumb').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (mainImg) mainImg.src = btn.dataset.src;
      if (captionEl) captionEl.textContent = btn.dataset.caption || '';
    });
  });

  // Interactive Zoom Lens
  let zoomed = false;
  function setZoom(enable) {
    zoomed = enable;
    if (!zoomStage || !mainImg) return;
    zoomStage.classList.toggle('zoomed', zoomed);
    mainImg.style.transform = zoomed ? 'scale(2)' : 'scale(1)';
    if (!zoomed) mainImg.style.transformOrigin = 'center center';
    if (zoomBtn) zoomBtn.textContent = zoomed ? 'Reset Zoom' : 'Zoom 2×';
  }

  if (zoomStage && mainImg) {
    zoomStage.addEventListener('click', () => setZoom(!zoomed));
    zoomStage.addEventListener('mousemove', (e) => {
      if (!zoomed) return;
      const rect = zoomStage.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      mainImg.style.transformOrigin = `${x.toFixed(1)}% ${y.toFixed(1)}%`;
    });
  }
  if (zoomBtn) {
    zoomBtn.addEventListener('click', () => setZoom(!zoomed));
  }

  // Size selector chips
  document.querySelectorAll('.js-size-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      document.querySelectorAll('.js-size-chip').forEach((c) => c.classList.remove('selected'));
      chip.classList.add('selected');
    });
  });

  // Gallery vs 360-degree tabs
  const tabGalleryBtn = document.getElementById('tabGalleryBtn');
  const tab360Btn = document.getElementById('tab360Btn');
  const galleryPanel = document.getElementById('galleryPanel');
  const viewer360Panel = document.getElementById('viewer360Panel');

  if (tabGalleryBtn && tab360Btn && galleryPanel && viewer360Panel) {
    tabGalleryBtn.addEventListener('click', () => {
      tabGalleryBtn.classList.add('active');
      tabGalleryBtn.setAttribute('aria-selected', 'true');
      tab360Btn.classList.remove('active');
      tab360Btn.setAttribute('aria-selected', 'false');
      galleryPanel.classList.remove('hidden');
      viewer360Panel.classList.add('hidden');
    });

    tab360Btn.addEventListener('click', () => {
      tab360Btn.classList.add('active');
      tab360Btn.setAttribute('aria-selected', 'true');
      tabGalleryBtn.classList.remove('active');
      tabGalleryBtn.setAttribute('aria-selected', 'false');
      viewer360Panel.classList.remove('hidden');
      galleryPanel.classList.add('hidden');
    });
  }

  // 360-degree image sequence viewer
  if (viewer360Panel) {
    let frames = [];
    try {
      frames = JSON.parse(viewer360Panel.dataset.frames || '[]');
    } catch {
      frames = [];
    }
    const img360 = document.getElementById('img360');
    const slider360 = document.getElementById('slider360');
    const caption360 = document.getElementById('caption360');
    const stage360 = document.getElementById('stage360');
    const prevBtn = document.getElementById('prev360Btn');
    const nextBtn = document.getElementById('next360Btn');
    const autoBtn = document.getElementById('autoSpinBtn');

    let currentIdx = 0;
    let spinTimer = null;

    function showFrame(idx) {
      if (!frames.length || !img360) return;
      currentIdx = ((idx % frames.length) + frames.length) % frames.length;
      img360.src = frames[currentIdx];
      if (slider360) slider360.value = String(currentIdx);
      const deg = Math.round((currentIdx / frames.length) * 360);
      if (caption360) {
        caption360.textContent = `360° Angle ${deg}° (Frame ${currentIdx + 1} of ${frames.length})`;
      }
    }

    if (slider360) {
      slider360.addEventListener('input', () => showFrame(Number(slider360.value)));
    }
    if (prevBtn) prevBtn.addEventListener('click', () => showFrame(currentIdx - 1));
    if (nextBtn) nextBtn.addEventListener('click', () => showFrame(currentIdx + 1));
    if (autoBtn) {
      autoBtn.addEventListener('click', () => {
        if (spinTimer) {
          clearInterval(spinTimer);
          spinTimer = null;
          autoBtn.textContent = 'Auto-Spin';
        } else {
          spinTimer = setInterval(() => showFrame(currentIdx + 1), 320);
          autoBtn.textContent = 'Stop Spin';
        }
      });
    }

    if (stage360 && frames.length > 1) {
      let dragging = false;
      let startX = 0;
      stage360.addEventListener('mousedown', (e) => {
        dragging = true;
        startX = e.clientX;
        stage360.style.cursor = 'grabbing';
      });
      window.addEventListener('mouseup', () => {
        dragging = false;
        stage360.style.cursor = 'grab';
      });
      stage360.addEventListener('mousemove', (e) => {
        if (!dragging) return;
        const delta = e.clientX - startX;
        if (Math.abs(delta) >= 24) {
          showFrame(currentIdx + (delta > 0 ? 1 : -1));
          startX = e.clientX;
        }
      });
    }
  }
})();
