document.addEventListener('contextmenu', event => event.preventDefault());

document.addEventListener('keydown', function(event) {
    // Disable F12
    if (event.key === 'F12' || event.keyCode === 123) {
        event.preventDefault();
        return false;
    }
    // Disable Ctrl+Shift+I
    if (event.ctrlKey && event.shiftKey && event.key === 'I') {
        event.preventDefault();
        return false;
    }
    // Disable Ctrl+Shift+J
    if (event.ctrlKey && event.shiftKey && event.key === 'J') {
        event.preventDefault();
        return false;
    }
    // Disable Ctrl+U (view source)
    if (event.ctrlKey && event.key === 'U') {
        event.preventDefault();
        return false;
    }
});
