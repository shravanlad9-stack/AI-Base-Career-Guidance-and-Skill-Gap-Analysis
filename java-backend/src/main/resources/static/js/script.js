/* ============================================================
   AI Career Guidance & Skill Gap Analysis System
   Client-Side Interaction & UI Behaviors
   ============================================================ */

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.style.display = 'flex';
    document.body.style.overflow = 'hidden';
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.style.display = 'none';
    document.body.style.overflow = 'auto';
  }
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') {
    const modals = document.querySelectorAll('.modal-overlay, .modal');
    modals.forEach(m => {
      m.style.display = 'none';
    });
    document.body.style.overflow = 'auto';
  }
});

document.addEventListener('DOMContentLoaded', function () {
  // 1. Mobile Menu Drawer Toggle
  const mobileToggle = document.querySelector('.mobile-toggle');
  const navbarMenu = document.getElementById('navbarMenu');

  if (mobileToggle && navbarMenu) {
    mobileToggle.addEventListener('click', function (e) {
      e.stopPropagation();
      navbarMenu.classList.toggle('active');
    });

    document.addEventListener('click', function (e) {
      if (!navbarMenu.contains(e.target) && !mobileToggle.contains(e.target)) {
        navbarMenu.classList.remove('active');
      }
    });
  }

  // 2. Alert Auto-Dismiss (5 Seconds)
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      alert.style.opacity = '0';
      alert.style.transition = 'opacity 0.4s ease';
      setTimeout(function () {
        alert.remove();
      }, 400);
    }, 5000);
  });

  // 3. Modal Backdrop Click Dismissal
  window.addEventListener('click', function (e) {
    if (e.target.classList.contains('modal-overlay') || e.target.classList.contains('modal')) {
      e.target.style.display = 'none';
      document.body.style.overflow = 'auto';
    }
  });

  // 4. File Drag & Drop Setup
  const dropzone = document.querySelector('.dropzone');
  const fileInput = document.querySelector('input[type="file"]');

  if (dropzone && fileInput) {
    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, e => {
        e.preventDefault();
        dropzone.classList.add('highlight');
      }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, e => {
        e.preventDefault();
        dropzone.classList.remove('highlight');
      }, false);
    });

    dropzone.addEventListener('drop', e => {
      const dt = e.dataTransfer;
      const files = dt.files;
      if (files.length) {
        fileInput.files = files;
        const fileNameDisplay = document.querySelector('.file-name-display');
        if (fileNameDisplay) {
          fileNameDisplay.textContent = files[0].name;
        }
      }
    });
  }
});
