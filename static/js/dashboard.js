/**
 * DocVerify - Admin Dashboard JavaScript
 * Handles table filtering, search, and stat animations
 */

document.addEventListener('DOMContentLoaded', () => {
    initTableSearch();
    initStatusFilter();
    initStatCounters();
});


/* ─── Table Search ────────────────────────────────────── */
function initTableSearch() {
    const searchInput = document.getElementById('searchInput');
    const table = document.getElementById('applicationsTable');
    if (!searchInput || !table) return;

    searchInput.addEventListener('input', () => {
        const query = searchInput.value.toLowerCase();
        const rows = table.querySelectorAll('tbody .table-row');

        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? '' : 'none';
        });
    });
}


/* ─── Status Filter ───────────────────────────────────── */
function initStatusFilter() {
    const filterSelect = document.getElementById('statusFilter');
    const table = document.getElementById('applicationsTable');
    if (!filterSelect || !table) return;

    filterSelect.addEventListener('change', () => {
        const value = filterSelect.value.toLowerCase();
        const rows = table.querySelectorAll('tbody .table-row');

        rows.forEach(row => {
            if (!value) {
                row.style.display = '';
                return;
            }
            const status = (row.dataset.status || '').toLowerCase();
            row.style.display = status.includes(value.toLowerCase()) ? '' : 'none';
        });
    });
}


/* ─── Animated Stat Counters ──────────────────────────── */
function initStatCounters() {
    const counters = document.querySelectorAll('.stat-number[data-target]');

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    counters.forEach(counter => observer.observe(counter));
}

function animateCounter(el) {
    const target = parseInt(el.dataset.target, 10) || 0;
    const duration = 1000;
    const start = performance.now();

    function update(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        // Ease out
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(target * eased);

        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            el.textContent = target;
        }
    }

    requestAnimationFrame(update);
}
