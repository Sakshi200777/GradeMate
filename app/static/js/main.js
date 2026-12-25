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

// Mobile sidebar toggle handler with backdrop and Escape key cleanup
export function initMobileSidebar() {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.querySelector('.app-sidebar');
  const backdrop = document.getElementById('sidebarBackdrop');

  if (!toggleBtn || !sidebar) return;

  const closeSidebar = () => {
    sidebar.classList.remove('is-open');
    if (backdrop) backdrop.classList.remove('is-open');
  };

  toggleBtn.addEventListener('click', () => {
    const willOpen = !sidebar.classList.contains('is-open');
    sidebar.classList.toggle('is-open', willOpen);
    if (backdrop) backdrop.classList.toggle('is-open', willOpen);
  });

  if (backdrop) {
    backdrop.addEventListener('click', closeSidebar);
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sidebar.classList.contains('is-open')) {
      closeSidebar();
    }
  });
}

// Draggable Resizable Sidebar & Optional Main Content Width Engine
export function initResizableLayout() {
  const STORAGE_KEY = 'grademate_layout_prefs';
  const DEFAULT_SIDEBAR_WIDTH = 260;
  const MIN_SIDEBAR_WIDTH = 200;
  const MAX_SIDEBAR_WIDTH = 400;
  const MIN_CONTENT_WIDTH = 720;

  const sidebar = document.getElementById('appSidebar') || document.querySelector('.app-sidebar');
  const sidebarHandle = document.getElementById('sidebarResizeHandle');
  const contentArea = document.getElementById('appContent') || document.querySelector('.app-content');
  const contentFrame = document.getElementById('appContentFrame') || document.querySelector('.app-content-frame');
  const contentHandle = document.getElementById('contentResizeHandle');
  const resetBtn = document.getElementById('resetLayoutBtn');

  if (!sidebar || !sidebarHandle) return;

  let resizeRafId = null;
  const triggerResponsiveSync = () => {
    if (resizeRafId !== null) return;
    resizeRafId = requestAnimationFrame(() => {
      resizeRafId = null;
      window.dispatchEvent(new Event('resize'));
    });
  };

  const readPrefs = () => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  };

  const writePrefs = (prefs) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore storage errors (e.g. private mode quota)
    }
  };

  const state = {
    sidebarWidth: DEFAULT_SIDEBAR_WIDTH,
    contentWidth: '100%',
  };

  // Sync initial state with localStorage
  const saved = readPrefs();
  if (typeof saved.sidebarWidth === 'number') {
    state.sidebarWidth = Math.min(MAX_SIDEBAR_WIDTH, Math.max(MIN_SIDEBAR_WIDTH, saved.sidebarWidth));
  }
  if (typeof saved.contentWidth === 'number') {
    state.contentWidth = Math.max(MIN_CONTENT_WIDTH, saved.contentWidth);
  } else if (saved.contentWidth === '100%') {
    state.contentWidth = '100%';
  }

  const updateResetButtonState = () => {
    if (!resetBtn) return;
    const isCustom = state.sidebarWidth !== DEFAULT_SIDEBAR_WIDTH || state.contentWidth !== '100%';
    resetBtn.classList.toggle('has-custom-layout', isCustom);
  };

  const getAvailableContentWidth = () => {
    if (!contentArea) return Math.max(MIN_CONTENT_WIDTH, window.innerWidth - state.sidebarWidth - 64);
    const style = window.getComputedStyle(contentArea);
    const padL = parseFloat(style.paddingLeft) || 0;
    const padR = parseFloat(style.paddingRight) || 0;
    return Math.max(MIN_CONTENT_WIDTH, contentArea.clientWidth - padL - padR);
  };

  const applyDimensions = () => {
    const maxAllowedSidebar = Math.max(
      MIN_SIDEBAR_WIDTH,
      Math.min(MAX_SIDEBAR_WIDTH, window.innerWidth - 420)
    );
    const clampedSidebar = Math.round(
      Math.min(maxAllowedSidebar, Math.max(MIN_SIDEBAR_WIDTH, state.sidebarWidth))
    );
    document.documentElement.style.setProperty('--sidebar-width', `${clampedSidebar}px`);

    if (state.contentWidth === '100%' || typeof state.contentWidth !== 'number') {
      document.documentElement.style.setProperty('--content-max-width', '100%');
    } else {
      const avail = getAvailableContentWidth();
      const clampedContent = Math.round(Math.min(avail, Math.max(MIN_CONTENT_WIDTH, state.contentWidth)));
      document.documentElement.style.setProperty('--content-max-width', `${clampedContent}px`);
    }

    updateResetButtonState();
  };

  const resetLayout = () => {
    state.sidebarWidth = DEFAULT_SIDEBAR_WIDTH;
    state.contentWidth = '100%';
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      writePrefs(state);
    }
    applyDimensions();
    triggerResponsiveSync();
  };

  // Apply validated dimensions on load
  applyDimensions();

  // Desktop Collapse / Expand Sidebar Toggle
  const desktopCollapseBtn = document.getElementById('desktopSidebarCollapseBtn');
  if (desktopCollapseBtn) {
    const syncCollapseIcon = () => {
      const collapsed = document.documentElement.classList.contains('is-sidebar-collapsed');
      const iconName = collapsed ? 'panel-left-open' : 'panel-left-close';
      desktopCollapseBtn.innerHTML = `<i data-lucide="${iconName}" style="width: 17px; height: 17px;"></i>`;
      desktopCollapseBtn.setAttribute('aria-pressed', collapsed ? 'true' : 'false');
      if (window.lucide) window.lucide.createIcons();
    };
    syncCollapseIcon();

    desktopCollapseBtn.addEventListener('click', () => {
      if (window.innerWidth <= 768) return;
      const willCollapse = !document.documentElement.classList.contains('is-sidebar-collapsed');
      document.documentElement.classList.toggle('is-sidebar-collapsed', willCollapse);
      const nextPrefs = readPrefs();
      nextPrefs.sidebarCollapsed = willCollapse;
      writePrefs(nextPrefs);
      if (willCollapse) {
        document.documentElement.style.setProperty('--sidebar-width', '74px');
      } else {
        applyDimensions();
      }
      syncCollapseIcon();
      triggerResponsiveSync();
    });
  }

  // -------------------------------------------------------------------------
  // 1. Sidebar Right-Border Pointer Drag Handler
  // -------------------------------------------------------------------------
  sidebarHandle.addEventListener('pointerdown', (e) => {
    if (window.innerWidth <= 768) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;

    e.preventDefault();
    const startX = e.clientX;
    const startWidth = sidebar.getBoundingClientRect().width;

    document.body.classList.add('is-resizing-layout');
    sidebarHandle.classList.add('is-dragging');

    const onPointerMove = (moveEvent) => {
      const delta = moveEvent.clientX - startX;
      const maxAllowed = Math.max(
        MIN_SIDEBAR_WIDTH,
        Math.min(MAX_SIDEBAR_WIDTH, window.innerWidth - 420)
      );
      state.sidebarWidth = Math.round(Math.min(maxAllowed, Math.max(MIN_SIDEBAR_WIDTH, startWidth + delta)));
      applyDimensions();
      triggerResponsiveSync();
    };

    const cleanup = () => {
      document.body.classList.remove('is-resizing-layout');
      sidebarHandle.classList.remove('is-dragging');
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerup', cleanup);
      window.removeEventListener('pointercancel', cleanup);
      writePrefs(state);
      triggerResponsiveSync();
    };

    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', cleanup);
    window.addEventListener('pointercancel', cleanup);
  });

  sidebarHandle.addEventListener('dblclick', () => {
    if (window.innerWidth <= 768) return;
    state.sidebarWidth = DEFAULT_SIDEBAR_WIDTH;
    writePrefs(state);
    applyDimensions();
    triggerResponsiveSync();
  });

  sidebarHandle.addEventListener('keydown', (e) => {
    if (window.innerWidth <= 768) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      const step = e.key === 'ArrowRight' ? 16 : -16;
      const maxAllowed = Math.max(
        MIN_SIDEBAR_WIDTH,
        Math.min(MAX_SIDEBAR_WIDTH, window.innerWidth - 420)
      );
      state.sidebarWidth = Math.round(Math.min(maxAllowed, Math.max(MIN_SIDEBAR_WIDTH, state.sidebarWidth + step)));
      writePrefs(state);
      applyDimensions();
      triggerResponsiveSync();
    } else if (e.key === 'Home' || e.key === 'Enter') {
      e.preventDefault();
      state.sidebarWidth = DEFAULT_SIDEBAR_WIDTH;
      writePrefs(state);
      applyDimensions();
      triggerResponsiveSync();
    }
  });

  // -------------------------------------------------------------------------
  // 2. Optional Main Content Width Resizer (Right Edge of Content Frame)
  // -------------------------------------------------------------------------
  if (contentHandle && contentFrame) {
    contentHandle.addEventListener('pointerdown', (e) => {
      if (window.innerWidth <= 1024) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;

      e.preventDefault();
      const startX = e.clientX;
      const startFrameWidth = contentFrame.getBoundingClientRect().width;
      const maxAvailable = getAvailableContentWidth();

      document.body.classList.add('is-resizing-layout');
      contentHandle.classList.add('is-dragging');

      const onPointerMove = (moveEvent) => {
        // Frame is centered horizontally, so moving right edge by dx changes total width by 2 * dx
        const dx = moveEvent.clientX - startX;
        const proposedWidth = startFrameWidth + dx * 2;
        const currentMax = getAvailableContentWidth();
        const safeMax = Math.max(MIN_CONTENT_WIDTH, Math.min(maxAvailable, currentMax));

        if (proposedWidth >= safeMax - 20) {
          state.contentWidth = '100%';
        } else {
          state.contentWidth = Math.round(Math.max(MIN_CONTENT_WIDTH, Math.min(safeMax, proposedWidth)));
        }
        applyDimensions();
        triggerResponsiveSync();
      };

      const cleanup = () => {
        document.body.classList.remove('is-resizing-layout');
        contentHandle.classList.remove('is-dragging');
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerup', cleanup);
        window.removeEventListener('pointercancel', cleanup);
        writePrefs(state);
        triggerResponsiveSync();
      };

      window.addEventListener('pointermove', onPointerMove);
      window.addEventListener('pointerup', cleanup);
      window.addEventListener('pointercancel', cleanup);
    });

    contentHandle.addEventListener('dblclick', () => {
      if (window.innerWidth <= 1024) return;
      state.contentWidth = '100%';
      writePrefs(state);
      applyDimensions();
      triggerResponsiveSync();
    });

    contentHandle.addEventListener('keydown', (e) => {
      if (window.innerWidth <= 1024) return;
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const avail = getAvailableContentWidth();
        const curr = typeof state.contentWidth === 'number' ? state.contentWidth : avail;
        const step = e.key === 'ArrowRight' ? 32 : -32;
        const nextVal = curr + step;
        state.contentWidth = nextVal >= avail - 20 ? '100%' : Math.max(MIN_CONTENT_WIDTH, nextVal);
        writePrefs(state);
        applyDimensions();
        triggerResponsiveSync();
      } else if (e.key === 'Home' || e.key === 'Enter') {
        e.preventDefault();
        state.contentWidth = '100%';
        writePrefs(state);
        applyDimensions();
        triggerResponsiveSync();
      }
    });
  }

  // -------------------------------------------------------------------------
  // 3. Reset Layout Button & Viewport Resize Synchronization
  // -------------------------------------------------------------------------
  if (resetBtn) {
    resetBtn.addEventListener('click', resetLayout);
  }

  window.addEventListener('resize', () => {
    if (window.innerWidth > 768) {
      applyDimensions();
    }
  });
}

// ============================================================================
// Global Typography Scale Controller (80% – 200%)
// ============================================================================
function getFontTier(pct) {
  if (pct < 95) return 'compact';
  if (pct < 125) return 'standard';
  if (pct < 155) return 'large';
  if (pct < 180) return 'xlarge';
  return 'huge';
}

function rescaleFontObject(fontObj, scale) {
  if (!fontObj || typeof fontObj !== 'object') return;
  const chartScale = Math.min(1.65, scale);
  if (typeof fontObj.size === 'number') {
    if (typeof fontObj.__gmBaseSize !== 'number') {
      fontObj.__gmBaseSize = fontObj.size;
    }
    fontObj.size = Math.round(fontObj.__gmBaseSize * chartScale * 10) / 10;
  }
}

export function rescaleAllChartFonts(scale) {
  if (!window.Chart) return;
  const chartScale = Math.min(1.65, scale);
  if (window.Chart.defaults && window.Chart.defaults.font) {
    window.Chart.defaults.font.size = Math.round(12 * chartScale * 10) / 10;
  }
  const instances = Object.values(window.Chart.instances || {});
  instances.forEach((chart) => {
    try {
      const opts = chart.options || {};
      if (opts.plugins) {
        if (opts.plugins.legend && opts.plugins.legend.labels) {
          rescaleFontObject(opts.plugins.legend.labels.font, scale);
        }
        if (opts.plugins.tooltip) {
          rescaleFontObject(opts.plugins.tooltip.titleFont, scale);
          rescaleFontObject(opts.plugins.tooltip.bodyFont, scale);
          rescaleFontObject(opts.plugins.tooltip.footerFont, scale);
        }
        if (opts.plugins.title) {
          rescaleFontObject(opts.plugins.title.font, scale);
        }
      }
      if (opts.scales) {
        Object.values(opts.scales).forEach((axis) => {
          if (!axis) return;
          if (axis.ticks) rescaleFontObject(axis.ticks.font, scale);
          if (axis.title) rescaleFontObject(axis.title.font, scale);
        });
      }
      chart.update('none');
    } catch {
      // Ignore individual chart teardown edge cases
    }
  });
}

let fontSaveTimer = null;

export function applyGlobalFontScale(percent, options = {}) {
  const numeric = Number(percent);
  const clamped = Math.min(200, Math.max(80, Math.round(Number.isFinite(numeric) ? numeric : 100)));
  const scale = clamped / 100;
  const rootEl = document.documentElement;

  rootEl.style.setProperty('--font-scale', scale.toFixed(4));
  rootEl.setAttribute('data-font-size-percent', String(clamped));
  rootEl.setAttribute('data-font-tier', getFontTier(clamped));
  window.__gmFontPercent = clamped;
  window.__gmFontScale = scale;

  const userId = rootEl.getAttribute('data-user-id') || 'guest';
  if (options.persistLocal !== false && userId !== 'guest') {
    try {
      localStorage.setItem(`grademate_font_size_u_${userId}`, String(clamped));
    } catch {
      // Ignore storage quota errors
    }
  }

  rescaleAllChartFonts(scale);

  window.dispatchEvent(
    new CustomEvent('grademate:fontscale', {
      detail: { percent: clamped, scale },
    })
  );

  if (options.persistServer && userId !== 'guest') {
    const saveNow = async () => {
      try {
        const res = await apiFetch('/settings/api/font-size', {
          method: 'POST',
          body: JSON.stringify({ font_size_percent: clamped }),
        });
        const data = await res.json().catch(() => ({}));
        if (typeof options.onSaved === 'function') {
          options.onSaved(Boolean(res.ok && data.success), data);
        }
      } catch {
        if (typeof options.onSaved === 'function') {
          options.onSaved(false, {});
        }
      }
    };

    if (fontSaveTimer) clearTimeout(fontSaveTimer);
    if (options.immediate) {
      saveNow();
    } else {
      fontSaveTimer = setTimeout(saveNow, 180);
    }
  }

  return clamped;
}

export function initGlobalFontScale() {
  window.applyGrademateFontScale = applyGlobalFontScale;
  const rootEl = document.documentElement;
  const pct = parseInt(rootEl.getAttribute('data-font-size-percent') || window.__gmFontPercent || '100', 10);
  const clamped = Math.min(200, Math.max(80, Number.isFinite(pct) ? pct : 100));
  applyGlobalFontScale(clamped, { persistLocal: true, persistServer: false });

  // After all page DOMContentLoaded handlers finish registering Chart.js charts, scale them cleanly
  setTimeout(() => {
    rescaleAllChartFonts(window.__gmFontScale || 1);
  }, 50);
}

// ============================================================================
// Mobile "More" Bottom Sheet, Offline Detector & Installable PWA Controller
// ============================================================================
export function initMobileMoreSheet() {
  const moreBtn = document.getElementById('mobileMoreBtn');
  const sheet = document.getElementById('mobileMoreSheet');
  const backdrop = document.getElementById('mobileMoreBackdrop');
  const closeBtn = document.getElementById('mobileMoreCloseBtn');

  if (!moreBtn || !sheet) return;

  const setOpen = (open) => {
    sheet.classList.toggle('is-open', open);
    sheet.setAttribute('aria-hidden', open ? 'false' : 'true');
    moreBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (backdrop) backdrop.classList.toggle('is-open', open);
  };

  moreBtn.addEventListener('click', () => {
    setOpen(!sheet.classList.contains('is-open'));
  });
  if (closeBtn) closeBtn.addEventListener('click', () => setOpen(false));
  if (backdrop) backdrop.addEventListener('click', () => setOpen(false));

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sheet.classList.contains('is-open')) {
      setOpen(false);
    }
  });
}

export function initPwaAndNetwork() {
  // 1. Register Root-Scoped Service Worker
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {
        // Ignore registration errors in restricted or insecure contexts
      });
    });
  }

  // 2. Network Disconnection Indicator
  const banner = document.getElementById('networkStatusBanner');
  const bannerText = document.getElementById('networkStatusText');
  if (banner && bannerText) {
    const updateNetStatus = (online) => {
      if (!online) {
        banner.classList.remove('is-online');
        bannerText.textContent = 'You are offline. Reconnect to sync changes.';
        banner.hidden = false;
      } else if (!banner.hidden) {
        banner.classList.add('is-online');
        bannerText.textContent = 'Back online — syncing with server.';
        setTimeout(() => {
          banner.hidden = true;
        }, 3000);
      }
    };
    if (!navigator.onLine) updateNetStatus(false);
    window.addEventListener('offline', () => updateNetStatus(false));
    window.addEventListener('online', () => updateNetStatus(true));
  }

  // 3. PWA Install Prompt Handling (Android / Desktop Chrome / iOS Guide)
  const installBtns = [
    document.getElementById('pwaInstallBtn'),
    document.getElementById('mobileInstallAppBtn'),
    document.getElementById('landingInstallBtn'),
  ].filter(Boolean);
  const iosGuide = document.getElementById('iosInstallGuide');

  const isStandalone =
    window.matchMedia('(display-mode: standalone)').matches ||
    window.navigator.standalone === true;
  const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);

  let deferredPrompt = null;

  if (!isStandalone && isIos) {
    installBtns.forEach((btn) => {
      btn.hidden = false;
    });
  }

  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    if (!isStandalone) {
      installBtns.forEach((btn) => {
        btn.hidden = false;
      });
    }
  });

  installBtns.forEach((btn) => {
    btn.addEventListener('click', async () => {
      if (deferredPrompt) {
        deferredPrompt.prompt();
        const choice = await deferredPrompt.userChoice.catch(() => null);
        if (choice && choice.outcome === 'accepted') {
          installBtns.forEach((b) => {
            b.hidden = true;
          });
        }
        deferredPrompt = null;
      } else if (isIos && iosGuide) {
        iosGuide.hidden = !iosGuide.hidden;
      }
    });
  });

  window.addEventListener('appinstalled', () => {
    deferredPrompt = null;
    installBtns.forEach((btn) => {
      btn.hidden = true;
    });
  });
}

// ============================================================================
// Click-to-Enlarge Global GradeMate Logo Preview Modal
// ============================================================================
export function initLogoPreviewModal() {
  const overlay = document.getElementById('logoPreviewOverlay');
  const previewImg = document.getElementById('logoPreviewImg');
  const triggers = document.querySelectorAll('.js-logo-preview-trigger');

  if (!overlay || !previewImg || triggers.length === 0) return;

  let lastTrigger = null;

  const openPreview = (triggerEl) => {
    const imgInside = triggerEl.querySelector('img');
    if (imgInside && imgInside.getAttribute('src')) {
      previewImg.setAttribute('src', imgInside.getAttribute('src'));
    }
    lastTrigger = triggerEl;
    overlay.classList.add('is-open');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  };

  const closePreview = () => {
    if (!overlay.classList.contains('is-open')) return;
    overlay.classList.remove('is-open');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    if (lastTrigger && typeof lastTrigger.focus === 'function') {
      lastTrigger.focus();
    }
  };

  triggers.forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (overlay.classList.contains('is-open')) {
        closePreview();
      } else {
        openPreview(btn);
      }
    });
  });

  // Second click on enlarged logo or clicking anywhere outside closes preview cleanly
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay || e.target === previewImg || !e.target.closest('.logo-preview-hint')) {
      closePreview();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && overlay.classList.contains('is-open')) {
      closePreview();
    }
  });
}

// Initialize on DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
  initToastDismissal();
  initMobileSidebar();
  initResizableLayout();
  initGlobalFontScale();
  initMobileMoreSheet();
  initPwaAndNetwork();
  initLogoPreviewModal();
});
