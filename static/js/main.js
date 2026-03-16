/**
 * DocVerify - Main JavaScript
 * Handles form interactions, file uploads, progress, and animations
 */

document.addEventListener('DOMContentLoaded', () => {
    initFormProgress();
    initFileUploads();
    initFormSubmit();
    initScrollAnimations();
});


/* ─── Form Progress Tracking ──────────────────────────── */
function initFormProgress() {
    const form = document.getElementById('applicationForm');
    if (!form) return;

    const sections = [
        { id: 'section-personal', step: 'personal' },
        { id: 'section-academic-10th', step: 'academic-10th' },
        { id: 'section-academic-12th', step: 'academic-12th' },
        { id: 'section-other', step: 'other' },
        { id: 'section-documents', step: 'documents' },
    ];

    const progressFill = document.getElementById('progressFill');
    const stepElements = document.querySelectorAll('.progress-step');

    function updateProgress() {
        let filledSections = 0;

        sections.forEach((section, index) => {
            const el = document.getElementById(section.id);
            if (!el) return;

            const inputs = el.querySelectorAll('input[required], textarea[required], select[required]');
            let allFilled = true;

            inputs.forEach(input => {
                if (input.type === 'file') {
                    if (!input.files || input.files.length === 0) allFilled = false;
                } else if (!input.value.trim()) {
                    allFilled = false;
                }
            });

            if (allFilled && inputs.length > 0) {
                filledSections++;
                stepElements[index]?.classList.add('completed');
                stepElements[index]?.classList.remove('active');
            } else {
                stepElements[index]?.classList.remove('completed');
            }
        });

        // Find first incomplete section
        let activeFound = false;
        sections.forEach((section, index) => {
            if (!activeFound && !stepElements[index]?.classList.contains('completed')) {
                stepElements[index]?.classList.add('active');
                activeFound = true;
            } else if (!stepElements[index]?.classList.contains('completed')) {
                stepElements[index]?.classList.remove('active');
            }
        });

        const pct = (filledSections / sections.length) * 100;
        if (progressFill) {
            progressFill.style.width = pct + '%';
        }
    }

    form.addEventListener('input', updateProgress);
    form.addEventListener('change', updateProgress);
    updateProgress();
}


/* ─── File Upload Handling ────────────────────────────── */
function initFileUploads() {
    const uploadBoxes = document.querySelectorAll('.upload-box');

    uploadBoxes.forEach(box => {
        const input = box.querySelector('input[type="file"]');
        const statusEl = box.querySelector('.upload-status');
        const iconEl = box.querySelector('.upload-icon');

        if (!input) return;

        input.addEventListener('change', () => {
            if (input.files && input.files.length > 0) {
                const file = input.files[0];
                const sizeMB = (file.size / (1024 * 1024)).toFixed(1);
                box.classList.add('uploaded');
                if (statusEl) statusEl.textContent = `${file.name} (${sizeMB} MB)`;
                if (iconEl) iconEl.textContent = '✓';
            } else {
                box.classList.remove('uploaded');
                if (statusEl) statusEl.textContent = 'Click or drag to upload';
                if (iconEl) iconEl.textContent = box.dataset.originalIcon || '📄';
            }
        });

        // Store original icon
        if (iconEl) box.dataset.originalIcon = iconEl.textContent;

        // Drag & drop visual feedback
        box.addEventListener('dragover', (e) => {
            e.preventDefault();
            box.style.borderColor = 'var(--accent)';
            box.style.background = 'rgba(59, 130, 246, 0.05)';
        });

        box.addEventListener('dragleave', () => {
            if (!box.classList.contains('uploaded')) {
                box.style.borderColor = '';
                box.style.background = '';
            }
        });

        box.addEventListener('drop', () => {
            box.style.borderColor = '';
            box.style.background = '';
        });
    });
}


/* ─── Form Submission ─────────────────────────────────── */
function initFormSubmit() {
    const form = document.getElementById('applicationForm');
    const submitBtn = document.getElementById('submitBtn');
    if (!form || !submitBtn) return;

    form.addEventListener('submit', () => {
        const btnText = submitBtn.querySelector('.btn-text');
        const btnLoader = submitBtn.querySelector('.btn-loader');

        if (btnText) btnText.style.display = 'none';
        if (btnLoader) btnLoader.style.display = 'inline-flex';
        submitBtn.disabled = true;
        submitBtn.style.opacity = '0.7';
    });
}


/* ─── Scroll Animations ───────────────────────────────── */
function initScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.feature-card, .tech-item, .stat-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(el);
    });
}

// CSS class for animation trigger
document.head.insertAdjacentHTML('beforeend', `
    <style>
        .animate-in {
            opacity: 1 !important;
            transform: translateY(0) !important;
        }
    </style>
`);
