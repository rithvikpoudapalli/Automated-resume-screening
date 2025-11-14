document.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('get-started-btn');

    btn.addEventListener('click', () => {
        // Redirect user to the upload page where they can upload resumes
        window.location.href = '/upload';  // or '/index' depending on your route naming
    });
});
