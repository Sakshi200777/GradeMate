/**
 * GradeMate Core JavaScript Module (ES Module)
 * Handles layout interactions, toast dismissal, mobile sidebar, and CSRF utilities.
 */

// Retrieve CSRF token from document meta tag
export function getCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute('content') : '';
}

// Helper to make authenticated fetch requests with CSRF headers
export async function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  const csrfToken = getCsrfToken();
  if (csrfToken && !headers.has('X-CSRFToken')) {
    headers.set('X-CSRFToken', csrfToken);
  }
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  return fetch(url, {
    ...options,
    headers,
  });
}

// Auto-dismiss toast notifications after 5 seconds
export function initToastDismissal() {
  const toasts = document.querySelectorAll('.toast');
  toasts.forEach((toast) => {
    setTimeout(() => {
      toast.style.transition = 'opacity 300ms ease, transform 300ms ease';
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      setTimeout(() => toast.remove(), 300);
    }, 5000);
  });
}

// Mobile sidebar toggle handler
export function initMobileSidebar() {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.querySelector('.app-sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('is-open');
    });
  }
}

// Initialize on DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
  initToastDismissal();
  initMobileSidebar();
});
