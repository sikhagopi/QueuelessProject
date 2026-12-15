// QueueLess - Global Client JavaScript
document.addEventListener('DOMContentLoaded', () => {
    console.log('QueueLess client initialized.');

    // Initialize SocketIO client if the library is loaded
    if (typeof io !== 'undefined') {
        const socket = io();

        socket.on('connect', () => {
            console.log('[SocketIO] Connected to server with ID:', socket.id);
        });

        socket.on('disconnect', () => {
            console.log('[SocketIO] Disconnected from server.');
        });
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });
});
