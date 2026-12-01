document.addEventListener('DOMContentLoaded', async () => {
    // ─── DOM References ─────────────────────────────────────────────
    const timeEl        = document.getElementById('live-time');
    const dateEl        = document.getElementById('live-date');
    const video         = document.getElementById('webcam');
    const statusEl      = document.getElementById('camera-status');
    const scanOverlay   = document.getElementById('scanning-overlay');
    const btnMark       = document.getElementById('btn-mark-attendance');
    const helperText    = document.querySelector('.helper-text');

    // Toast
    const toast         = document.getElementById('toast');
    const toastIcon     = document.getElementById('toast-icon');
    const toastTitle    = document.getElementById('toast-title');
    const toastMsg      = document.getElementById('toast-msg');
    const badgeStatus   = document.getElementById('badge-status');
    const badgeConf     = document.getElementById('badge-conf');
    const badgeLate     = document.getElementById('badge-late');

    let stream      = null;
    let autoMode    = false;
    let isProcessing = false;
    let toastTimer  = null;

    // ─── Live Clock ──────────────────────────────────────────────────
    function updateClock() {
        const now = new Date();
        timeEl.textContent = now.toLocaleTimeString('en-IN', { hour12: false });
        dateEl.textContent = now.toLocaleDateString('en-IN', {
            weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
        });
    }
    updateClock();
    setInterval(updateClock, 1000);

    // ─── Sync Theme Live from Settings ───────────────────────────────
    async function syncTheme() {
        try {
            const res = await fetch('/api/settings');
            const data = await res.json();
            if (data.success && data.data && data.data.theme) {
                document.documentElement.setAttribute('data-theme', data.data.theme);
            }
        } catch (e) {}
    }

    // ─── Init: Fetch server settings ─────────────────────────────────
    async function init() {
        try {
            const res  = await fetch('/api/settings');
            const data = await res.json();
            if (data.success && data.data) {
                if (data.data.theme) {
                    document.documentElement.setAttribute('data-theme', data.data.theme);
                }
                autoMode = (data.data.camera_mode === 'auto');
                if (data.data.server_status === 'offline') {
                    statusEl.textContent = 'Server is currently offline. Check-ins are disabled.';
                    statusEl.style.color = 'var(--danger)';
                    return;
                }
            }
        } catch (e) {
            console.warn('Could not fetch settings, defaulting to manual mode.', e);
        }

        // Keep theme synced if changed in Admin Settings
        setInterval(syncTheme, 5000);
        window.addEventListener('focus', syncTheme);

        if (autoMode) {
            btnMark.classList.add('hidden');
            helperText.classList.add('hidden');
            await startCamera();
            setInterval(captureAndSend, 3500);
        } else {
            statusEl.textContent = 'Camera ready. Press ENTER or click to scan.';
            btnMark.classList.remove('hidden');
            helperText.classList.remove('hidden');
            btnMark.addEventListener('click', manualCapture);
            document.addEventListener('keydown', e => {
                if (e.key === 'Enter') manualCapture();
            });
        }
    }

    // ─── Camera Start ─────────────────────────────────────────────────
    async function startCamera() {
        if (stream) return;
        try {
            stream = await navigator.mediaDevices.getUserMedia({
                video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' }
            });
            video.srcObject = stream;
            await new Promise(resolve => video.addEventListener('loadedmetadata', resolve, { once: true }));
            statusEl.textContent = autoMode ? 'Auto Scanning Active...' : 'Camera Ready. Press to scan.';
        } catch (err) {
            if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
                statusEl.textContent = 'Camera access denied. Please allow camera permissions in your browser settings.';
            } else if (err.name === 'NotFoundError') {
                statusEl.textContent = 'No camera found. Please connect a webcam.';
            } else {
                statusEl.textContent = 'Camera error: ' + err.message;
            }
            statusEl.style.color = 'var(--danger)';
        }
    }

    // ─── Manual Capture ───────────────────────────────────────────────
    async function manualCapture() {
        if (isProcessing) return;
        btnMark.disabled    = true;
        btnMark.textContent = 'Processing...';

        if (!stream) {
            await startCamera();
            setTimeout(captureAndSend, 900);
        } else {
            captureAndSend();
        }
    }

    // ─── Capture & Send ───────────────────────────────────────────────
    async function captureAndSend() {
        if (!stream || isProcessing) return;
        isProcessing = true;

        scanOverlay.classList.remove('hidden');
        scanOverlay.classList.add('active');
        statusEl.textContent = 'Analyzing face...';

        const canvas = document.createElement('canvas');
        canvas.width  = video.videoWidth;
        canvas.height = video.videoHeight;
        canvas.getContext('2d').drawImage(video, 0, 0);
        const dataURI = canvas.toDataURL('image/jpeg', 0.85);

        try {
            const res    = await fetch('/api/mark', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: dataURI })
            });

            if (!res.ok && res.status === 0) {
                showToast('error', '✕', 'Network Error', 'Could not reach the server. Check your network connection and try again.');
                isProcessing = false;
                scanOverlay.classList.remove('active');
                scanOverlay.classList.add('hidden');
                return;
            }

            const result = await res.json();

            if (res.status === 200 && result.success) {
                const d = result.data;
                showToast('success', '✓', 'Attendance Marked!',
                    `${d.name} confirmed on ${d.date} at ${d.time}`,
                    d.status, d.confidence, d.late_duration);
            } else if (res.status === 200 && !result.success) {
                // Duplicate attendance
                showToast('warning', '!', 'Already Checked In', result.message || 'Attendance already recorded for today.');
            } else if (res.status === 401) {
                showToast('error', '✕', 'Not Recognised', 'Face not found in the system. Please register first.');
            } else if (res.status === 403) {
                showToast('error', '✕', 'Security Alert', result.message || 'Liveness check failed. Please use your real face.');
            } else if (res.status === 422) {
                const msg = result.message || '';
                if (msg.toLowerCase().includes('no face')) {
                    showToast('error', '✕', 'No Face Detected', 'Position your face clearly in the frame and ensure adequate lighting.');
                } else if (msg.toLowerCase().includes('multiple')) {
                    showToast('error', '✕', 'Multiple Faces', 'Only one person should be in frame at a time.');
                } else {
                    showToast('error', '✕', 'Detection Failed', msg);
                }
            } else {
                showToast('error', '✕', 'Authentication Failed', result.message || 'Could not verify identity. Please try again.');
            }
        } catch (err) {
            showToast('error', '✕', 'Connection Error', 'Could not reach the server. Please check your network.');
        } finally {
            scanOverlay.classList.remove('active');
            scanOverlay.classList.add('hidden');

            if (autoMode) {
                statusEl.textContent = 'Auto Scanning Active...';
                setTimeout(() => { isProcessing = false; }, 4500);
            } else {
                statusEl.textContent = 'Camera stopped. Press to scan again.';
                btnMark.disabled    = false;
                btnMark.innerHTML   = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg> Mark Attendance`;
                if (stream) {
                    stream.getTracks().forEach(t => t.stop());
                    stream = null;
                }
                isProcessing = false;
            }
        }
    }

    // ─── Toast Notification ───────────────────────────────────────────
    function showToast(type, icon, title, msg, statusBadge, confBadge, lateBadge) {
        if (toastTimer) clearTimeout(toastTimer);

        toast.className = `toast show ${type}`;
        toastIcon.textContent  = icon;
        toastTitle.textContent = title;
        toastMsg.textContent   = msg;

        if (statusBadge) {
            badgeStatus.textContent = statusBadge;
            badgeStatus.className   = `kiosk-badge ${statusBadge === 'Late' ? 'late' : 'present'}`;
        }
        badgeStatus.style.display = statusBadge ? 'inline-block' : 'none';

        if (confBadge) { badgeConf.textContent = confBadge + ' Match'; }
        badgeConf.style.display = confBadge ? 'inline-block' : 'none';

        if (lateBadge) { badgeLate.textContent = lateBadge + ' late'; badgeLate.style.display = 'inline-block'; }
        else             { badgeLate.style.display = 'none'; }

        toastTimer = setTimeout(() => { toast.classList.remove('show'); }, 4500);
    }

    init();
});
