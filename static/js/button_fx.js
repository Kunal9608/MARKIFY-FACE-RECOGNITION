/* Button Loading State Sync */
(function () {
    // Brief loading feedback for navigation links (<a class="btn">)
    document.addEventListener('click', (e) => {
        const linkBtn = e.target.closest('a.btn[href]');
        if (!linkBtn) return;
        const href = linkBtn.getAttribute('href');
        if (href && !href.startsWith('#') && !href.startsWith('javascript:')) {
            linkBtn.classList.add('is-loading');
        }
    });

    // Sync .is-loading automatically whenever any .btn is disabled during async calls
    function syncDisabledState(btn) {
        if (btn.disabled && !btn.querySelector('svg[style*="spin"]')) {
            btn.classList.add('is-loading');
        } else {
            btn.classList.remove('is-loading');
        }
    }

    const observer = new MutationObserver((mutations) => {
        for (const m of mutations) {
            if (m.type === 'attributes' && m.attributeName === 'disabled' && m.target.classList?.contains('btn')) {
                syncDisabledState(m.target);
            }
        }
    });

    document.addEventListener('DOMContentLoaded', () => {
        observer.observe(document.body, {
            attributes: true,
            attributeFilter: ['disabled'],
            subtree: true
        });
    });
})();
