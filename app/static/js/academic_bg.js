/**
 * GradeMate Interactive 3D Academic Environment Physics Engine
 * - Cursor-directed multi-plane 3D parallax (depth & opposing direction separation)
 * - Smooth perspective tilt & directional rotation towards cursor vector
 * - Proximity-aware Z-lift, magnetic drift & violet/cyan edge illumination
 * - Automatic idle settling (stops RAF loop when settled) for optimal CPU/GPU efficiency
 * - Touch device & prefers-reduced-motion graceful fallback
 */

(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isTouchDevice = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0);

  class Academic3DEnvironment {
    constructor() {
      this.stage = document.getElementById('academicBgStage');
      if (!this.stage) return;
      if (document.querySelector('.app-shell')) {
        this.stage.classList.add('has-sidebar');
      }
      if (prefersReducedMotion || isTouchDevice) return;

      this.items = Array.from(this.stage.querySelectorAll('.academic-obj-parallax')).map((el) => ({
        el,
        surface: el.querySelector('.obj-glass-surface, .obj-3d-pedestal-wrap, .obj-3d-sphere'),
        depth: parseFloat(el.getAttribute('data-depth')) || 0.5,
        direction: parseFloat(el.getAttribute('data-direction')) || 1,
        maxTilt: parseFloat(el.getAttribute('data-tilt')) || 10,
        maxProxScale: parseFloat(el.getAttribute('data-proximity-scale')) || 0.08,
        curX: 0,
        curY: 0,
        curZ: 0,
        curRx: 0,
        curRy: 0,
        curRz: 0,
        curScale: 1,
        curProx: 0,
        centerX: 0,
        centerY: 0,
      }));

      if (this.items.length === 0) return;

      this.targetNormX = 0;
      this.targetNormY = 0;
      this.mouseX = -9999;
      this.mouseY = -9999;
      this.hasCursor = false;
      this.rafId = null;

      this.measureCenters();
      this.bindEvents();
    }

    measureCenters() {
      this.items.forEach((item) => {
        const rect = item.el.getBoundingClientRect();
        item.centerX = rect.left + rect.width / 2;
        item.centerY = rect.top + rect.height / 2;
      });
    }

    bindEvents() {
      this.onPointerMove = (e) => {
        if (window.innerWidth <= 900) return;
        if (document.body.classList.contains('is-resizing-layout')) return;

        const vw = window.innerWidth || 1;
        const vh = window.innerHeight || 1;

        this.mouseX = e.clientX;
        this.mouseY = e.clientY;
        this.hasCursor = true;

        // Normalized [-1, 1] vector from viewport center
        this.targetNormX = Math.max(-1, Math.min(1, (e.clientX / vw) * 2 - 1));
        this.targetNormY = Math.max(-1, Math.min(1, (e.clientY / vh) * 2 - 1));

        this.ensureLoop();
      };

      this.onMouseLeave = () => {
        this.hasCursor = false;
        this.targetNormX = 0;
        this.targetNormY = 0;
        this.mouseX = -9999;
        this.mouseY = -9999;
        this.ensureLoop();
      };

      this.onResize = () => {
        if (window.innerWidth <= 900) {
          this.items.forEach((item) => {
            item.el.style.transform = '';
          });
          return;
        }
        this.measureCenters();
      };

      window.addEventListener('pointermove', this.onPointerMove, { passive: true });
      document.addEventListener('mouseleave', this.onMouseLeave, { passive: true });
      window.addEventListener('resize', this.onResize, { passive: true });
    }

    ensureLoop() {
      if (this.rafId === null) {
        this.rafId = requestAnimationFrame(() => this.tick());
      }
    }

    tick() {
      if (window.innerWidth <= 900) {
        this.rafId = null;
        return;
      }

      const ease = 0.08;
      let maxResidual = 0;

      for (let i = 0; i < this.items.length; i++) {
        const item = this.items[i];

        // 1. Multi-Plane Parallax Offset (up to ~46px * depth)
        const baseTravel = 46 * item.depth * item.direction;
        let goalX = this.targetNormX * baseTravel;
        let goalY = this.targetNormY * baseTravel;

        // 2. Smooth 3D Cursor-Directed Rotation
        let goalRy = this.targetNormX * item.maxTilt * item.direction;
        let goalRx = -this.targetNormY * item.maxTilt * item.direction;
        let goalRz = this.targetNormX * (item.maxTilt * 0.22) * item.direction;

        // 3. Proximity Hover Reaction (within 320px radius)
        let goalProx = 0;
        let goalScale = 1;
        let goalZ = 0;
        if (this.hasCursor) {
          const dx = this.mouseX - item.centerX;
          const dy = this.mouseY - item.centerY;
          const dist = Math.hypot(dx, dy);
          const proxRadius = 320;

          if (dist < proxRadius) {
            goalProx = 1 - dist / proxRadius;
            goalProx = goalProx * goalProx;
            goalScale = 1 + item.maxProxScale * goalProx;
            goalZ = 24 * goalProx;
            goalX += (dx / proxRadius) * 18 * item.direction * goalProx;
            goalY += (dy / proxRadius) * 18 * item.direction * goalProx;
          }
        }

        // Smooth Exponential Lerp
        item.curX += (goalX - item.curX) * ease;
        item.curY += (goalY - item.curY) * ease;
        item.curZ += (goalZ - item.curZ) * ease;
        item.curRx += (goalRx - item.curRx) * ease;
        item.curRy += (goalRy - item.curRy) * ease;
        item.curRz += (goalRz - item.curRz) * ease;
        item.curScale += (goalScale - item.curScale) * ease;
        item.curProx += (goalProx - item.curProx) * ease;

        maxResidual = Math.max(
          maxResidual,
          Math.abs(goalX - item.curX),
          Math.abs(goalY - item.curY),
          Math.abs(goalZ - item.curZ),
          Math.abs(goalRx - item.curRx),
          Math.abs(goalRy - item.curRy),
          Math.abs(goalProx - item.curProx)
        );

        item.el.style.transform = `translate3d(${item.curX.toFixed(2)}px, ${item.curY.toFixed(2)}px, ${item.curZ.toFixed(2)}px) rotateX(${item.curRx.toFixed(2)}deg) rotateY(${item.curRy.toFixed(2)}deg) rotateZ(${item.curRz.toFixed(2)}deg) scale(${item.curScale.toFixed(4)})`;

        if (item.surface) {
          item.surface.style.setProperty('--proximity', item.curProx.toFixed(3));
        }
      }

      if (maxResidual < 0.015) {
        this.rafId = null;
        return;
      }

      this.rafId = requestAnimationFrame(() => this.tick());
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    new Academic3DEnvironment();
  });
})();
