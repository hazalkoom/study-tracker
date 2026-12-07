/* Cultivar core DOM, formatting, XSS-safe escaping, and rAF throttling utilities. */
function $(sel) { return document.querySelector(sel); }
function $$(sel) { return document.querySelectorAll(sel); }

function el(tag, attrs = {}, children = []) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined) continue;
    if (k === 'class') e.className = v;
    else if (k === 'html') e.innerHTML = v;
    else if (k === 'text') e.textContent = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (typeof v === 'boolean') e[k] = v;
    else if (k === 'value' && tag === 'textarea') e.value = v;
    else e.setAttribute(k, v);
  }
  for (const c of [].concat(children)) {
    if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  }
  return e;
}

function fmt(n, d = 1) { return Number(n).toFixed(d); }
function fmtHours(mins) { return fmt(mins / 60, 1); }

const _ESC_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
function esc(s) {
  if (s === null || s === undefined) return '';
  return String(s).replace(/[&<>"']/g, ch => _ESC_MAP[ch]);
}
const escapeHtml = esc;

function rafThrottle(fn) {
  let rafId = null;
  return (...args) => {
    if (rafId !== null) return;
    rafId = requestAnimationFrame(() => {
      rafId = null;
      fn(...args);
    });
  };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { $, $$, el, fmt, fmtHours, esc, escapeHtml, rafThrottle };
}
