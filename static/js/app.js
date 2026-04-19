/* ============================================================
   Creative Writing Assistant – Web UI JavaScript
   ============================================================ */

document.addEventListener('DOMContentLoaded', () => {
    /* ── Auto-show author info on select change ─────────── */
    const authorSelect = document.getElementById('author');
    if (authorSelect) {
        authorSelect.addEventListener('change', () => {
            const form = authorSelect.closest('form');
            if (form && form.id !== 'novel-form') {
                form.submit();
            }
        });
    }

    /* ── Textarea character count ────────────────────────── */
    document.querySelectorAll('textarea').forEach((ta) => {
        const counter = document.createElement('div');
        counter.className = 'char-count';
        counter.style.cssText = 'font-size:0.8rem;color:var(--text-muted);text-align:right;margin-top:0.25rem;';
        ta.parentNode.insertBefore(counter, ta.nextSibling);

        const update = () => {
            const words = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0;
            const chars = ta.value.length;
            counter.textContent = `${words} 단어 · ${chars}자`;
        };
        update();
        ta.addEventListener('input', update);
    });

    /* ── Confirm on settings reset ───────────────────────── */
    document.querySelectorAll('[data-confirm]').forEach((btn) => {
        btn.addEventListener('click', (e) => {
            if (!confirm(btn.dataset.confirm)) {
                e.preventDefault();
            }
        });
    });

    /* ── Smooth scroll to results after POST ─────────────── */
    const results = document.querySelector('.results, .result-section');
    if (results && window.location.search === '') {
        results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
});
