// DOM Elements
const form = document.querySelector(".resume-form");
const resumeUpload = document.querySelector("#resumes");
const jobTitle = document.querySelector("#job_title");
const jobSkills = document.querySelector("#job_skills");
const experience = document.querySelector("#experience");
const submitButton = document.querySelector(".submit");
const resetButton = document.querySelector(".reset");
const radioButtons = document.querySelectorAll('input[name="export_format"]');

// Store selected files
let selectedFiles = new DataTransfer();

document.addEventListener('DOMContentLoaded', function() {
    // File validation
    resumeUpload.addEventListener('change', function(e) {
        const newFiles = Array.from(e.target.files);
        const maxMB = 5 * 1024 * 1024;
        const allowedExtensions = ['.pdf', '.docx'];
        
        // Check total number of files
        if (selectedFiles.files.length + newFiles.length > 20) {
            alert('Maximum 20 files allowed');
            e.target.value = '';
            return;
        }

        // Validate each new file
        for (let file of newFiles) {
            if (file.size > maxMB) {
                alert(`File "${file.name}" is too large. Each file must be less than 5MB.`);
                e.target.value = '';
                return;
            }
            
            // Check file extension
            const fileExtension = '.' + file.name.split('.').pop().toLowerCase();
            if (!allowedExtensions.includes(fileExtension)) {
                alert(`File "${file.name}" is not in the correct format. Only PDF and Word documents are allowed.`);
                e.target.value = '';
                return;
            }
            
            // Add valid file to selectedFiles
            selectedFiles.items.add(file);
        }

        // Update the file input with all selected files
        resumeUpload.files = selectedFiles.files;
        
        // Show success message
        alert(`Successfully selected ${selectedFiles.files.length} resume(s) for shortlisting.`);
    });

    // Experience validation
    experience.addEventListener('input', function() {
        const value = parseInt(this.value);
        if (value < 0) {
            alert('Experience cannot be negative');
            this.value = 0;
        } else if (value > 40) {
            alert('Experience should not exceed 40 years');
            this.value = 40;
        }
    });

    // Form submission
    form.addEventListener('submit', function(e) {
        // Basic validation
        if (!jobTitle.value.trim()) {
            e.preventDefault();
            alert('Please enter a job title');
            return;
        }

        if (!jobSkills.value.trim()) {
            e.preventDefault();
            alert('Please enter required skills');
            return;
        }

        if (selectedFiles.files.length === 0) {
            e.preventDefault();
            alert('Please select at least one resume file');
            return;
        }

        const exportFormatSelected = Array.from(radioButtons).some(radio => radio.checked);
        if (!exportFormatSelected) {
            e.preventDefault();
            alert('Please select an export format (Excel or PDF)');
            return;
        }

        // If all validations pass, show loading state
        submitButton.disabled = true;
        submitButton.textContent = 'Processing...';
    });

    // Reset button
    resetButton.addEventListener('click', function() {
        form.reset();
        selectedFiles = new DataTransfer();
        resumeUpload.files = selectedFiles.files;
        submitButton.disabled = false;
        submitButton.textContent = 'Process Resumes';
        // Clear any flash messages
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => alert.remove());
    });
});

// Radio Button Validation
function isRadioSelected() {
    return Array.from(radioButtons).some(radio => radio.checked);
}

// Submit Validation
submitButton.addEventListener('click', function (e) {
    e.preventDefault();
    if (resumeUpload.files.length === 0 || !jobTitle.value.trim() || !experience.value.trim() || !isRadioSelected()) {
        alert("Please fill all required fields.");
        return;
    }
    form.submit();
});

// Reset
resetButton.addEventListener('click', function () {
    form.reset();
});

