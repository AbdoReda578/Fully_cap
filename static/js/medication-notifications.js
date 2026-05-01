class MedicationNotifier {
    constructor() {
        this.checkInterval = null;
        this.audioContext = null;
        this.queue = [];
        this.currentReminder = null;
        this.seenReminderKeys = new Map();
        this.snoozeTimers = new Map();
        this.responseTimer = null;
        this.pollInFlight = false;
        this.isInitialized = false;
        this.snoozeMinutes = 5;
        this.noResponseMinutes = 5;
        this.init();
    }

    init() {
        this.initAudio();
        this.createNotificationModal();
        this.startChecking();
        this.isInitialized = true;
        console.log('Medication Notifier initialized (queue mode)');
    }

    initAudio() {
        try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (error) {
            console.warn('Audio context not supported:', error);
        }
    }

    createNotificationModal() {
        if (document.getElementById('medication-notification-modal')) {
            return;
        }

        const modalHtml = `
            <div id="medication-notification-modal" class="med-notification-overlay" style="display:none;">
                <div class="med-notification-modal">
                    <div class="med-notification-header">
                        <i class="fas fa-pills med-notification-icon"></i>
                        <h2>Medication Reminder</h2>
                        <span class="med-queue-badge" id="med-queue-badge">0 in queue</span>
                    </div>
                    <div class="med-notification-content">
                        <div id="med-notification-details"></div>
                        <div id="med-queue-preview" class="med-queue-preview"></div>
                    </div>
                    <div class="med-notification-actions">
                        <button id="med-notification-taken" class="med-btn med-btn-primary">
                            <i class="fas fa-check"></i> Taken
                        </button>
                        <button id="med-notification-snooze" class="med-btn med-btn-secondary">
                            <i class="fas fa-clock"></i> Snooze 5 min
                        </button>
                        <button id="med-notification-dismiss" class="med-btn med-btn-outline">
                            <i class="fas fa-times"></i> Dismiss
                        </button>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHtml);
        this.addNotificationStyles();

        document.getElementById('med-notification-taken').addEventListener('click', () => {
            this.handleTaken();
        });
        document.getElementById('med-notification-snooze').addEventListener('click', () => {
            this.handleSnooze();
        });
        document.getElementById('med-notification-dismiss').addEventListener('click', () => {
            this.handleDismiss();
        });
    }

    addNotificationStyles() {
        if (document.getElementById('med-notification-styles')) {
            return;
        }

        const styles = `
            <style id="med-notification-styles">
                .med-notification-overlay {
                    position: fixed;
                    inset: 0;
                    background: rgba(0, 0, 0, 0.78);
                    backdrop-filter: blur(8px);
                    z-index: 10000;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }
                .med-notification-modal {
                    background: linear-gradient(135deg, #fff 0%, #f8fafc 100%);
                    border-radius: 20px;
                    padding: 1.6rem;
                    max-width: 560px;
                    width: 92%;
                    box-shadow: 0 25px 50px rgba(0, 0, 0, 0.3);
                    border: 1px solid rgba(255, 255, 255, 0.3);
                }
                .med-notification-header {
                    text-align: center;
                    margin-bottom: 1rem;
                }
                .med-notification-icon {
                    font-size: 2.6rem;
                    color: #4facfe;
                    margin-bottom: 0.5rem;
                }
                .med-notification-header h2 {
                    color: #1f2937;
                    margin: 0;
                    font-size: 1.5rem;
                }
                .med-queue-badge {
                    margin-top: 0.5rem;
                    display: inline-flex;
                    padding: 0.22rem 0.62rem;
                    border-radius: 999px;
                    font-size: 0.78rem;
                    font-weight: 700;
                    color: #1e3a8a;
                    background: rgba(79, 172, 254, 0.18);
                }
                .med-notification-content {
                    background: rgba(79, 172, 254, 0.1);
                    border-radius: 12px;
                    padding: 0.9rem;
                    margin-bottom: 1rem;
                    border: 1px solid rgba(79, 172, 254, 0.2);
                }
                .med-reminder-item {
                    display: grid;
                    grid-template-columns: 44px 1fr;
                    gap: 0.7rem;
                    align-items: start;
                    padding: 0.85rem;
                    border-radius: 10px;
                    background: #fff;
                    border: 1px solid #e5e7eb;
                }
                .med-reminder-item i {
                    margin-top: 0.1rem;
                    color: #2563eb;
                    font-size: 1.3rem;
                }
                .med-reminder-item h3 {
                    margin: 0 0 0.28rem;
                    color: #111827;
                    font-size: 1.05rem;
                }
                .med-reminder-item p {
                    margin: 0.15rem 0;
                    color: #475569;
                    font-size: 0.92rem;
                }
                .med-queue-preview {
                    margin-top: 0.7rem;
                    border-top: 1px dashed #bfdbfe;
                    padding-top: 0.55rem;
                    color: #334155;
                    font-size: 0.88rem;
                }
                .med-notification-actions {
                    display: flex;
                    gap: 0.6rem;
                    justify-content: center;
                    flex-wrap: wrap;
                }
                .med-btn {
                    padding: 0.72rem 1.08rem;
                    border: none;
                    border-radius: 10px;
                    font-weight: 600;
                    cursor: pointer;
                    display: inline-flex;
                    align-items: center;
                    gap: 0.4rem;
                    transition: all 0.2s ease;
                }
                .med-btn:hover { transform: translateY(-1px); }
                .med-btn-primary {
                    background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                    color: #fff;
                }
                .med-btn-secondary {
                    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                    color: #fff;
                }
                .med-btn-outline {
                    background: transparent;
                    border: 1px solid #cbd5e1;
                    color: #475569;
                }
                .med-toast {
                    position: fixed;
                    right: 16px;
                    top: 16px;
                    z-index: 10001;
                    color: #fff;
                    border-radius: 10px;
                    padding: 0.78rem 1rem;
                    box-shadow: 0 12px 26px rgba(0,0,0,0.2);
                    font-size: 0.9rem;
                    font-weight: 600;
                }
                .med-toast.success { background: linear-gradient(135deg, #16a34a 0%, #15803d 100%); }
                .med-toast.warning { background: linear-gradient(135deg, #d97706 0%, #b45309 100%); }
                .med-toast.error { background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); }
            </style>
        `;
        document.head.insertAdjacentHTML('beforeend', styles);
    }

    startChecking() {
        this.checkReminders();
        this.checkInterval = setInterval(() => {
            this.checkReminders();
        }, 20000);
    }

    async checkReminders() {
        if (this.pollInFlight) {
            return;
        }
        this.pollInFlight = true;
        try {
            const response = await fetch('/api/check-reminders', { credentials: 'same-origin' });
            if (!response.ok) {
                return;
            }
            const data = await response.json();
            const reminders = Array.isArray(data.reminders) ? data.reminders : [];
            reminders.forEach((reminder) => this.enqueueReminder(reminder));
            this.cleanupSeenReminderKeys();
        } catch (error) {
            console.error('Error checking reminders:', error);
        } finally {
            this.pollInFlight = false;
        }
    }

    normalizeReminder(reminder) {
        return {
            id: reminder.id || '',
            med_name: reminder.med_name || 'Medication',
            dose: reminder.dose || 'N/A',
            time: reminder.time || '--:--',
            for_user: reminder.for_user || '',
            notification_type: reminder.notification_type || 'self',
            dedupe_key: reminder.dedupe_key || '',
        };
    }

    reminderKey(reminder) {
        if (reminder.dedupe_key) {
            return reminder.dedupe_key;
        }
        if (reminder.id) {
            return `${reminder.id}:${reminder.time}`;
        }
        return `${reminder.med_name}:${reminder.time}:${reminder.for_user}`;
    }

    enqueueReminder(rawReminder, force = false) {
        const reminder = this.normalizeReminder(rawReminder);
        const key = this.reminderKey(reminder);
        if (!force && this.seenReminderKeys.has(key)) {
            return;
        }
        this.seenReminderKeys.set(key, Date.now());
        this.queue.push(reminder);
        if (!this.currentReminder) {
            this.showNextReminder();
        } else {
            this.renderQueuePreview();
        }
    }

    showNextReminder() {
        if (this.currentReminder || this.queue.length === 0) {
            return;
        }
        this.currentReminder = this.queue.shift();
        this.renderCurrentReminder();
        this.renderQueuePreview();
        this.showModal();
        this.playBeepSound();
        this.startNoResponseTimer();
    }

    renderCurrentReminder() {
        const details = document.getElementById('med-notification-details');
        const reminder = this.currentReminder;
        if (!details || !reminder) {
            return;
        }
        details.innerHTML = `
            <div class="med-reminder-item">
                <i class="fas fa-pills"></i>
                <div>
                    <h3>${this.escape(reminder.med_name)}</h3>
                    <p><strong>Dose:</strong> ${this.escape(reminder.dose)}</p>
                    <p><strong>Time:</strong> ${this.escape(reminder.time)}</p>
                    <p><strong>For:</strong> ${this.escape(reminder.for_user || '-')}</p>
                </div>
            </div>
        `;
    }

    renderQueuePreview() {
        const queueBadge = document.getElementById('med-queue-badge');
        const preview = document.getElementById('med-queue-preview');
        if (!queueBadge || !preview) {
            return;
        }

        const count = this.queue.length;
        queueBadge.textContent = count > 0 ? `${count} waiting` : 'No pending reminders';

        if (count === 0) {
            preview.innerHTML = '';
            return;
        }

        const top = this.queue.slice(0, 3).map((item) => {
            return `<div>- ${this.escape(item.med_name)} at ${this.escape(item.time)}</div>`;
        }).join('');
        preview.innerHTML = `<div><strong>Due queue:</strong></div>${top}`;
    }

    startNoResponseTimer() {
        this.clearResponseTimer();
        this.responseTimer = setTimeout(() => {
            this.handleNoResponse();
        }, this.noResponseMinutes * 60 * 1000);
    }

    clearResponseTimer() {
        if (this.responseTimer) {
            clearTimeout(this.responseTimer);
            this.responseTimer = null;
        }
    }

    async handleTaken() {
        await this.completeCurrentReminder('taken', {}, 'Medication marked as taken.');
    }

    async handleDismiss() {
        await this.completeCurrentReminder('dismiss', {}, 'Reminder dismissed.');
    }

    async handleSnooze() {
        if (!this.currentReminder) {
            return;
        }
        const reminder = this.currentReminder;
        await this.postAction(reminder, 'snooze', { minutes: this.snoozeMinutes });
        this.showToast(`Snoozed for ${this.snoozeMinutes} minutes.`, 'warning');

        const snoozeKey = `${reminder.id || reminder.med_name}:${Date.now()}`;
        const timerId = setTimeout(() => {
            this.enqueueReminder({
                ...reminder,
                dedupe_key: `${snoozeKey}:wakeup`,
            }, true);
            this.snoozeTimers.delete(snoozeKey);
        }, this.snoozeMinutes * 60 * 1000);
        this.snoozeTimers.set(snoozeKey, timerId);

        this.finishCurrentReminder();
    }

    async handleNoResponse() {
        if (!this.currentReminder) {
            return;
        }
        const reminder = this.currentReminder;
        await this.postAction(reminder, 'no_response', { delay_minutes: this.noResponseMinutes });
        this.showToast('No response recorded. Family alert may be triggered.', 'warning');
        this.finishCurrentReminder();
    }

    async completeCurrentReminder(action, metadata, successMessage) {
        if (!this.currentReminder) {
            return;
        }
        const reminder = this.currentReminder;
        await this.postAction(reminder, action, metadata);
        this.showToast(successMessage, 'success');
        this.finishCurrentReminder();
    }

    async postAction(reminder, action, metadata) {
        if (!reminder || !reminder.id) {
            return;
        }
        try {
            const response = await fetch(`/api/reminders/${encodeURIComponent(reminder.id)}/action`, {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    action,
                    metadata,
                    occurred_at: new Date().toISOString(),
                }),
            });

            if (!response.ok) {
                return;
            }
            const payload = await response.json();
            if (payload && payload.escalation && payload.escalation.ok) {
                this.showToast('Family escalation sent.', 'warning');
            }
        } catch (error) {
            console.error('Failed to post reminder action:', error);
        }
    }

    finishCurrentReminder() {
        this.clearResponseTimer();
        this.currentReminder = null;
        if (this.queue.length === 0) {
            this.hideModal();
            this.renderQueuePreview();
            return;
        }
        this.showNextReminder();
    }

    showModal() {
        const modal = document.getElementById('medication-notification-modal');
        if (modal) {
            modal.style.display = 'flex';
        }
    }

    hideModal() {
        const modal = document.getElementById('medication-notification-modal');
        if (modal) {
            modal.style.display = 'none';
        }
    }

    showToast(message, kind = 'success') {
        const toast = document.createElement('div');
        toast.className = `med-toast ${kind}`;
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => {
            toast.remove();
        }, 2800);
    }

    cleanupSeenReminderKeys() {
        const now = Date.now();
        for (const [key, timestamp] of this.seenReminderKeys.entries()) {
            if (now - timestamp > 10 * 60 * 1000) {
                this.seenReminderKeys.delete(key);
            }
        }
    }

    playBeepSound() {
        if (!this.audioContext) {
            return;
        }
        try {
            [0, 220, 440].forEach((delayMs) => {
                setTimeout(() => this.createBeep(780, 0.15), delayMs);
            });
        } catch (error) {
            console.warn('Could not play beep:', error);
        }
    }

    createBeep(frequency, duration) {
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);
        oscillator.frequency.value = frequency;
        oscillator.type = 'sine';
        gainNode.gain.setValueAtTime(0.25, this.audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + duration);
        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + duration);
    }

    escape(value) {
        return String(value || '')
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#039;');
    }

    destroy() {
        if (this.checkInterval) {
            clearInterval(this.checkInterval);
            this.checkInterval = null;
        }
        this.clearResponseTimer();
        for (const timerId of this.snoozeTimers.values()) {
            clearTimeout(timerId);
        }
        this.snoozeTimers.clear();
        this.queue = [];
        this.currentReminder = null;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname || '';
    const shouldRun = document.body.classList.contains('logged-in')
        && (path.includes('/dashboard') || path.includes('/add_reminder') || path.includes('/family'));
    if (shouldRun) {
        window.medicationNotifier = new MedicationNotifier();
    }
});

window.addEventListener('beforeunload', () => {
    if (window.medicationNotifier) {
        window.medicationNotifier.destroy();
    }
});
