/**
 * Lightweight in-app toast notification system.
 * Replaces all browser alert() calls with non-blocking, auto-dismissing messages.
 *
 * Usage:
 *   showToast('Something went wrong.', 'error')
 *   showToast('Saved successfully!', 'success')
 *   showToast('Slow connection detected.', 'warning')
 *   showToast('Loading data…', 'info')
 *
 * Types: 'error' | 'success' | 'warning' | 'info'
 * Multiple toasts stack vertically. Each auto-dismisses after 8 s.
 */
(function () {
  'use strict';

  var DURATION = 8000; // ms before auto-dismiss
  var container = null;

  var STYLES = {
    error:   { bg: '#fff1f0', border: '#ff4d4f', icon: '✕', iconBg: '#ff4d4f', text: '#5c0011' },
    success: { bg: '#f6ffed', border: '#52c41a', icon: '✓', iconBg: '#52c41a', text: '#135200' },
    warning: { bg: '#fffbe6', border: '#faad14', icon: '!', iconBg: '#faad14', text: '#613400' },
    info:    { bg: '#e6f4ff', border: '#1677ff', icon: 'i', iconBg: '#1677ff', text: '#003eb3' },
  };

  function getContainer() {
    if (container) return container;
    container = document.createElement('div');
    container.id = 'toast-container';
    container.setAttribute('aria-live', 'assertive');
    container.setAttribute('aria-atomic', 'false');
    container.style.cssText = [
      'position:fixed', 'bottom:24px', 'left:50%', 'transform:translateX(-50%)',
      'z-index:999999', 'display:flex', 'flex-direction:column-reverse', 'align-items:center',
      'gap:10px', 'width:100%', 'max-width:460px', 'pointer-events:none',
      'padding:0 16px', 'box-sizing:border-box',
    ].join(';');

    // Inject animation keyframes once
    if (!document.getElementById('toast-keyframes')) {
      var style = document.createElement('style');
      style.id = 'toast-keyframes';
      style.textContent = [
        '@keyframes toastIn{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}',
        '@keyframes toastOut{from{opacity:1;transform:translateY(0)}to{opacity:0;transform:translateY(14px)}}',
      ].join('');
      document.head.appendChild(style);
    }

    document.body.appendChild(container);
    return container;
  }

  function showToast(message, type) {
    type = type && STYLES[type] ? type : 'info';
    var s = STYLES[type];

    var toast = document.createElement('div');
    toast.setAttribute('role', 'alert');
    toast.style.cssText = [
      'display:flex', 'align-items:flex-start', 'gap:10px',
      'width:100%', 'padding:13px 14px', 'border-radius:10px',
      'box-shadow:0 4px 20px rgba(0,0,0,0.13)',
      'font-family:inherit', 'font-size:13.5px', 'line-height:1.5',
      'pointer-events:auto', 'cursor:default',
      'background:' + s.bg,
      'border:1.5px solid ' + s.border,
      'color:' + s.text,
      'animation:toastIn .22s ease forwards',
    ].join(';');

    // Icon badge
    var icon = document.createElement('span');
    icon.textContent = s.icon;
    icon.style.cssText = [
      'flex-shrink:0', 'width:20px', 'height:20px', 'border-radius:50%',
      'display:flex', 'align-items:center', 'justify-content:center',
      'font-size:11px', 'font-weight:700', 'margin-top:1px',
      'background:' + s.iconBg, 'color:#fff',
    ].join(';');

    // Message body
    var body = document.createElement('span');
    body.style.cssText = 'flex:1;word-break:break-word';
    body.innerHTML = message;

    // Close button
    var close = document.createElement('button');
    close.innerHTML = '&times;';
    close.setAttribute('aria-label', 'Dismiss');
    close.style.cssText = [
      'background:none', 'border:none', 'cursor:pointer', 'padding:0',
      'font-size:17px', 'line-height:1', 'color:' + s.text,
      'opacity:0.55', 'flex-shrink:0', 'align-self:flex-start',
      'margin-top:-1px',
    ].join(';');

    var dismissed = false;
    function dismiss() {
      if (dismissed) return;
      dismissed = true;
      toast.style.animation = 'toastOut .2s ease forwards';
      setTimeout(function () { if (toast.parentNode) toast.parentNode.removeChild(toast); }, 220);
    }

    close.addEventListener('click', dismiss);
    toast.addEventListener('click', function (e) {
      if (e.target !== close) dismiss();
    });

    toast.appendChild(icon);
    toast.appendChild(body);
    toast.appendChild(close);

    var c = getContainer();
    c.appendChild(toast);

    setTimeout(dismiss, DURATION);
  }

  // Replace window.alert with the toast so any missed alert() also gets caught
  window._nativeAlert = window.alert;
  window.alert = function (msg) { showToast(String(msg), 'error'); };

  // Expose globally
  window.showToast = showToast;
})();
