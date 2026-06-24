/* =============================================================
   MAISON BANCAIRE — Editorial banking JS
   Restrained interactions: serif counter, hairline reveal,
   slow ripple, toast surface, sidebar slide.
   ============================================================= */

(function () {
    'use strict';

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    document.addEventListener('DOMContentLoaded', function () {

        /* ---------- 1. Sidebar (mobile slide-in) ---------- */
        const mobileToggle  = document.getElementById('mobileSidebarToggle');
        const sidebar       = document.querySelector('.sidebar');
        const sidebarToggle = document.getElementById('sidebarToggle');

        function closeSidebar() {
            if (!sidebar) return;
            sidebar.classList.remove('open');
            const overlay = document.querySelector('.sidebar-overlay');
            if (overlay) overlay.remove();
        }
        function openSidebar() {
            if (!sidebar) return;
            sidebar.classList.add('open');
            if (!document.querySelector('.sidebar-overlay')) {
                const overlay = document.createElement('div');
                overlay.className = 'sidebar-overlay';
                document.body.appendChild(overlay);
                overlay.addEventListener('click', closeSidebar);
            }
        }
        if (mobileToggle) {
            mobileToggle.addEventListener('click', function () {
                if (sidebar && sidebar.classList.contains('open')) closeSidebar();
                else openSidebar();
            });
        }
        if (sidebarToggle) sidebarToggle.addEventListener('click', closeSidebar);

        /* ---------- 2. Slow, restrained button ripple ---------- */
        document.addEventListener('click', function (e) {
            const btn = e.target.closest('.btn');
            if (!btn || btn.disabled || prefersReducedMotion) return;
            const rect = btn.getBoundingClientRect();
            const ripple = document.createElement('span');
            ripple.className = 'ripple';
            // Smaller than typical — 1.4× the longest side
            const size = Math.max(rect.width, rect.height) * 0.8;
            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = (e.clientX - rect.left - size / 2) + 'px';
            ripple.style.top  = (e.clientY - rect.top  - size / 2) + 'px';
            btn.appendChild(ripple);
            setTimeout(function () { ripple.remove(); }, 760);
        });

        /* ---------- 3. Serif KPI counter — eases in ~1s ---------- */
        function easeOutQuart(t) { return 1 - Math.pow(1 - t, 4); }

        function animateCounter(el) {
            if (el.dataset.counted === '1') return;
            const raw = el.textContent.trim();
            // Capture: optional leading currency/sign, the numeric run, optional trailing suffix
            const match = raw.match(/^(\D*)([\-\d\.,\s  ]+)(.*)$/);
            if (!match) return;
            const prefix = match[1] || '';
            const numStr = match[2].replace(/[\s  ]/g, '');
            const suffix = match[3] || '';
            // Detect French decimal (comma) vs international
            let normalized = numStr;
            if (numStr.indexOf(',') > -1 && numStr.lastIndexOf(',') > numStr.lastIndexOf('.')) {
                normalized = numStr.replace(/\./g, '').replace(',', '.');
            } else {
                normalized = numStr.replace(/,/g, '');
            }
            const target = parseFloat(normalized);
            if (isNaN(target)) return;
            const isInt = !/[.,]/.test(numStr);
            const decimals = isInt ? 0 : 2;
            el.dataset.counted = '1';

            if (prefersReducedMotion) { el.textContent = raw; return; }

            const duration = 1000;
            const start = performance.now();
            function frame(now) {
                const p = Math.min((now - start) / duration, 1);
                const v = target * easeOutQuart(p);
                let formatted;
                if (decimals === 0) {
                    formatted = Math.round(v).toLocaleString('fr-FR');
                } else {
                    formatted = v.toLocaleString('fr-FR', {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2
                    });
                }
                el.textContent = prefix + formatted + suffix;
                if (p < 1) requestAnimationFrame(frame);
                else el.textContent = raw;
            }
            requestAnimationFrame(frame);
        }

        const counterSelectors = [
            '.metric__value',
            '.figure[data-count]',
            '.counter',
            '[data-counter]'
        ].join(',');
        const counters = document.querySelectorAll(counterSelectors);

        if ('IntersectionObserver' in window && counters.length) {
            const counterObserver = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        animateCounter(entry.target);
                        counterObserver.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.35 });
            counters.forEach(function (el) { counterObserver.observe(el); });
        }

        /* ---------- 4. Scroll reveal — gentle fade + slight up ---------- */
        const revealTargets = document.querySelectorAll(
            '.surface, .metric, .card, [data-reveal]'
        );
        if ('IntersectionObserver' in window && revealTargets.length && !prefersReducedMotion) {
            const revealObserver = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry, i) {
                    if (entry.isIntersecting) {
                        const delay = (i % 5) * 60;
                        setTimeout(function () {
                            entry.target.classList.add('in');
                        }, delay);
                        revealObserver.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
            revealTargets.forEach(function (el) {
                el.classList.add('reveal');
                revealObserver.observe(el);
            });
        }

        /* ---------- 5. Auto-dismiss alerts after 8s ---------- */
        document.querySelectorAll('.alert-dismissible').forEach(function (alert) {
            setTimeout(function () {
                try {
                    if (window.bootstrap && bootstrap.Alert) {
                        bootstrap.Alert.getOrCreateInstance(alert).close();
                    } else {
                        alert.style.transition = 'opacity .4s ease, transform .4s ease';
                        alert.style.opacity = '0';
                        alert.style.transform = 'translateY(-8px)';
                        setTimeout(function () { alert.remove(); }, 420);
                    }
                } catch (e) { /* ignore */ }
            }, 8000);
        });

        /* ---------- 6. Confirm-on-submit forms ---------- */
        document.querySelectorAll('form[data-confirm]').forEach(function (form) {
            form.addEventListener('submit', function (e) {
                if (!confirm(this.getAttribute('data-confirm'))) e.preventDefault();
            });
        });

        /* ---------- 7. Form submit loading state ---------- */
        document.querySelectorAll('form').forEach(function (form) {
            form.addEventListener('submit', function () {
                const btn = form.querySelector('button[type="submit"]:not([data-no-loading])');
                if (btn && !btn.disabled) {
                    const original = btn.innerHTML;
                    btn.dataset.original = original;
                    btn.disabled = true;
                    btn.innerHTML =
                        '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>' +
                        '<span style="margin-left:8px;">Chargement…</span>';
                    setTimeout(function () {
                        if (btn.disabled) {
                            btn.disabled = false;
                            btn.innerHTML = original;
                        }
                    }, 8000);
                }
            });
        });

        /* ---------- 8. Currency input formatter on blur ---------- */
        document.querySelectorAll('input[type="number"]').forEach(function (input) {
            input.addEventListener('blur', function () {
                if (this.value && !isNaN(parseFloat(this.value))) {
                    if (this.step && this.step.indexOf('.') > -1) {
                        this.value = parseFloat(this.value).toFixed(2);
                    }
                }
            });
        });

        /* ---------- 9. Clickable rows ---------- */
        document.querySelectorAll('tr[data-href]').forEach(function (row) {
            row.style.cursor = 'pointer';
            row.addEventListener('click', function (e) {
                if (e.target.closest('a, button, input, label, .btn, .dropdown')) return;
                window.location = this.getAttribute('data-href');
            });
        });

        /* ---------- 10. Smooth scroll for in-page anchors ---------- */
        document.querySelectorAll('a[href^="#"]:not([data-bs-toggle])').forEach(function (link) {
            link.addEventListener('click', function (e) {
                const hash = this.getAttribute('href');
                if (hash.length > 1) {
                    const target = document.querySelector(hash);
                    if (target) {
                        e.preventDefault();
                        target.scrollIntoView({
                            behavior: prefersReducedMotion ? 'auto' : 'smooth',
                            block: 'start'
                        });
                    }
                }
            });
        });

        /* ---------- 11. Sidebar nav stagger (very subtle) ---------- */
        if (!prefersReducedMotion) {
            document.querySelectorAll('.sidebar-nav .nav-link').forEach(function (link, i) {
                link.style.animation = 'fadeUp .4s cubic-bezier(.4,0,.2,1) ' + (i * 18) + 'ms both';
            });
        }

    });

    /* ---------- 12. Toast helper — window.toast(msg, type, opts) ---------- */
    function ensureToastContainer() {
        let c = document.getElementById('toast-container');
        if (!c) {
            c = document.createElement('div');
            c.id = 'toast-container';
            document.body.appendChild(c);
        }
        return c;
    }
    window.toast = function (message, type, opts) {
        opts = opts || {};
        const container = ensureToastContainer();
        const el = document.createElement('div');
        el.className = 'toast-pop surface--elevated ' + (type || '');
        const icon =
            type === 'success' ? 'check-circle' :
            type === 'danger'  ? 'x-octagon'    :
            type === 'warning' ? 'exclamation-triangle' :
                                 'info-circle';
        el.innerHTML =
            '<i class="bi bi-' + icon + '" aria-hidden="true" style="font-size:16px;opacity:.85;"></i>' +
            '<span>' + String(message).replace(/[<>&]/g, function (c) {
                return { '<': '&lt;', '>': '&gt;', '&': '&amp;' }[c];
            }) + '</span>';
        container.appendChild(el);
        const duration = opts.duration || 5000;
        setTimeout(function () {
            el.style.animation = 'toastOut .35s cubic-bezier(.4,0,.2,1) both';
            setTimeout(function () { el.remove(); }, 360);
        }, duration);
        return el;
    };

    /* ---------- 13. Number formatter helper (kept for legacy callers) ---------- */
    window.formatNumber = function (num) {
        return Number(num).toLocaleString('fr-FR');
    };

})();
