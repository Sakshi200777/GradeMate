/**
 * GradeMate Professional SaaS Animation Engine
 * - Smooth Cursor-Following Ambient Glow (RAF Lerp)
 * - 3D Mouse-Responsive Card Tilt with Subtle Perspective
 * - Interactive Click Ripple Waves & Press-Down Feedback
 * - Reusable Numeric Counters & Calculation Highlights
 * - Strictly zero stars, particles, or sparkles.
 */

(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isTouchDevice = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0);

  /* ==========================================================================
     1. Smooth Cursor-Following Ambient Glow (60+ FPS RAF Lerp)
     ========================================================================== */
  class CursorGlowEngine {
    constructor() {
      if (prefersReducedMotion || isTouchDevice) return;

      this.glow = document.getElementById('cursorGlow');
      if (!this.glow) {
        this.glow = document.createElement('div');
        this.glow.id = 'cursorGlow';
        this.glow.className = 'cursor-glow';
        this.glow.setAttribute('aria-hidden', 'true');
        document.body.appendChild(this.glow);
      }

      this.targetX = -500;
      this.targetY = -500;
      this.currentX = -500;
      this.currentY = -500;
      this.isTracking = false;
      this.rafId = null;

      this.init();
    }

    init() {
      // Linear interpolation factor for a natural, elegant slight delay
      const lerp = (start, end, factor) => start + (end - start) * factor;

      const render = () => {
        // Smoothly glide towards mouse coordinates
        this.currentX = lerp(this.currentX, this.targetX, 0.12);
        this.currentY = lerp(this.currentY, this.targetY, 0.12);

        this.glow.style.transform = `translate3d(${this.currentX}px, ${this.currentY}px, 0) translate(-50%, -50%)`;

        this.rafId = requestAnimationFrame(render);
      };

      window.addEventListener('pointermove', (e) => {
        this.targetX = e.clientX;
        this.targetY = e.clientY;

        if (!this.isTracking) {
          this.currentX = this.targetX;
          this.currentY = this.targetY;
          this.isTracking = true;
          this.glow.classList.add('is-visible');
          this.rafId = requestAnimationFrame(render);
        }
      }, { passive: true });

      document.addEventListener('mouseleave', () => {
        this.glow.classList.remove('is-visible');
      });

      document.addEventListener('mouseenter', () => {
        if (this.isTracking) {
          this.glow.classList.add('is-visible');
        }
      });

      // Enlarge glow subtly over clickable and card elements
      const hoverSelectors = 'a, button, .btn, .card, .futuristic-card, .quick-action-tile, .nav-item, input, select';
      document.addEventListener('pointerover', (e) => {
        if (e.target.closest && e.target.closest(hoverSelectors)) {
          this.glow.classList.add('is-hovering');
        }
      }, { passive: true });

      document.addEventListener('pointerout', (e) => {
        if (e.target.closest && e.target.closest(hoverSelectors)) {
          this.glow.classList.remove('is-hovering');
        }
      }, { passive: true });

      document.addEventListener('pointerdown', () => {
        this.glow.classList.add('is-clicking');
      }, { passive: true });

      document.addEventListener('pointerup', () => {
        this.glow.classList.remove('is-clicking');
      }, { passive: true });
    }
  }

  /* ==========================================================================
     2. 3D Mouse-Responsive Card Tilt & Spotlight
     ========================================================================== */
  function init3DTiltCards() {
    if (prefersReducedMotion || isTouchDevice) return;

    const cardSelectors = '.futuristic-card, .quick-action-tile, .stat-card, .card, .auth-card';

    document.addEventListener('mousemove', (e) => {
      // Do not tilt when dragging layout dividers or typing inside input elements
      if (document.body.classList.contains('is-resizing-layout')) return;
      if (['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName)) return;

      const card = e.target.closest(cardSelectors);
      if (!card) return;

      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      // Update inner card spotlight coordinates
      card.style.setProperty('--mouse-x', `${x}px`);
      card.style.setProperty('--mouse-y', `${y}px`);

      // Skip 3D perspective rotation on huge multi-section/table cards to avoid typing jitter
      if (rect.height > 460 || rect.width > 820) {
        card.style.transform = 'translateY(-3px)';
        return;
      }

      // Compute subtle gentle 3D tilt angles (clamped to max ±1.8 deg)
      const centerX = rect.width / 2;
      const centerY = rect.height / 2;
      const deltaX = (x - centerX) / (centerX || 1);
      const deltaY = (y - centerY) / (centerY || 1);

      const rotateX = (-deltaY * 1.8).toFixed(2);
      const rotateY = (deltaX * 1.8).toFixed(2);

      card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-4px) scale(1.008)`;
    }, { passive: true });

    document.addEventListener('mouseout', (e) => {
      const card = e.target.closest(cardSelectors);
      if (card && (!e.relatedTarget || !card.contains(e.relatedTarget))) {
        card.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg) translateY(0) scale(1)';
      }
    }, { passive: true });
  }

  /* ==========================================================================
     3. Smooth Click Ripple Waves on Buttons & Tiles
     ========================================================================== */
  function initClickRipples() {
    const clickableSelectors = '.btn, .quick-action-tile, .nav-item, .task-checkbox-btn';

    document.addEventListener('click', (e) => {
      const target = e.target.closest(clickableSelectors);
      if (!target) return;

      const rect = target.getBoundingClientRect();
      const ripple = document.createElement('span');
      ripple.className = 'saas-ripple';

      const diameter = Math.max(rect.width, rect.height);
      const radius = diameter / 2;

      const x = e.clientX - rect.left - radius;
      const y = e.clientY - rect.top - radius;

      ripple.style.width = ripple.style.height = `${diameter}px`;
      ripple.style.left = `${x}px`;
      ripple.style.top = `${y}px`;

      target.appendChild(ripple);

      // Clean up ripple element after animation finishes
      setTimeout(() => {
        ripple.remove();
      }, 550);
    });
  }

  /* ==========================================================================
     4. Reusable Numeric Counter Animation Utility
     ========================================================================== */
  window.animateNumber = function (element, endValue, decimals = 2, suffix = '', duration = 600) {
    if (!element || prefersReducedMotion) {
      if (element) element.textContent = Number(endValue).toFixed(decimals) + suffix;
      return;
    }

    const currentText = (element.textContent || '').replace(/[^\d.-]/g, '');
    const start = parseFloat(currentText) || 0;
    const end = parseFloat(endValue) || 0;
    if (start === end && element.textContent.includes(suffix)) return;

    const startTime = performance.now();

    function step(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Clean easeOutCubic curve
      const ease = 1 - Math.pow(1 - progress, 3);
      const current = start + (end - start) * ease;
      element.textContent = current.toFixed(decimals) + suffix;

      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        element.textContent = end.toFixed(decimals) + suffix;
      }
    }

    requestAnimationFrame(step);
  };

  /* ==========================================================================
     5. Calculation Visual Feedback Highlight
     ========================================================================== */
  window.triggerCalculationFeedback = function (target) {
    if (prefersReducedMotion) return;
    const el = typeof target === 'string' ? document.querySelector(target) : target;
    if (!el) return;

    el.classList.remove('calculation-feedback');
    void el.offsetWidth;
    el.classList.add('calculation-feedback');

    setTimeout(() => {
      el.classList.remove('calculation-feedback');
    }, 800);
  };

  /* ==========================================================================
     6. Professional SaaS Toast Notification Helper
     ========================================================================== */
  window.showToast = function (message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toastContainer';
      container.className = 'toast-container';
      container.setAttribute('role', 'status');
      container.setAttribute('aria-live', 'polite');
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast alert alert-${type}`;

    const iconName = type === 'success' ? 'check-circle-2' : type === 'danger' ? 'alert-circle' : type === 'warning' ? 'alert-triangle' : 'info';
    toast.innerHTML = `
      <i data-lucide="${iconName}" class="toast-icon"></i>
      <div class="toast-content">${message}</div>
    `;

    container.appendChild(toast);

    if (window.lucide && typeof window.lucide.createIcons === 'function') {
      window.lucide.createIcons({ root: toast });
    }

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(-6px)';
      setTimeout(() => toast.remove(), 260);
    }, 4000);
  };

  /* ==========================================================================
     7. Initialization on DOM Content Loaded
     ========================================================================== */
  document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize cursor glow engine
    new CursorGlowEngine();

    // 2. Initialize 3D card tilt & spotlight
    init3DTiltCards();

    // 3. Initialize click ripples
    initClickRipples();
  });

})();
