// Show a black page in the current window for Data Input
function openBlackPageHere(event) {
    event.preventDefault();
    document.body.innerHTML = '<div style="background:#000;min-height:100vh;width:100vw;position:fixed;top:0;left:0;z-index:9999;"></div>';
    document.body.style.background = '#000';
}

// Load dashboard statistics
async function loadDashboardStats() {
    try {
        const response = await fetch('/api/dashboard');
        const data = await response.json();
        
        if (data.success) {
            const stats = data.statistics;
            
            // Update stat cards
            document.getElementById('totalCases').textContent = stats.total_cases.toLocaleString();
            document.getElementById('strokeCases').textContent = stats.stroke_cases.toLocaleString();
            document.getElementById('noStrokeCases').textContent = stats.no_stroke_cases.toLocaleString();
            document.getElementById('strokeRateDesc').textContent = `Positive Cases (${stats.stroke_rate}%)`;
            document.getElementById('ageRange').textContent = `${stats.min_age}-${stats.max_age}`;
            document.getElementById('avgAgeDisplay').textContent = `Average: ${stats.avg_age} years`;
            
            // Update statistical insights
            document.getElementById('avgAge').textContent = stats.avg_age;
            document.getElementById('avgBmi').textContent = stats.avg_bmi;
            document.getElementById('avgGlucose').textContent = stats.avg_glucose;
            document.getElementById('hypertensionRate').textContent = stats.hypertension_rate;
            document.getElementById('heartDiseaseRate').textContent = stats.heart_disease_rate;
        } else {
            console.error('Failed to load dashboard stats:', data.error);
        }
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
    }
}

// Switch pages: show only the selected section
function openPage(pageId) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    var section = document.getElementById(pageId);
    if (section) {
        section.classList.add('active');
        // Scroll to top smoothly when switching pages
        window.scrollTo({ top: 0, behavior: 'smooth' });
        
        // Load dashboard stats when dashboard page is opened
        if (pageId === 'dashboard') {
            loadDashboardStats();
        }
    }

    // Underline navbar item and keep it after hover
    document.querySelectorAll('.navbar li a').forEach(a => a.classList.remove('underline'));
    // Find the nav item for the current page
    let navMap = {
        home: 0,
        datainput: 1,
        prediction: 2,
        dashboard: 3,
        resources: 4,
        about: 5
    };
    let idx = navMap[pageId];
    if (typeof idx !== 'undefined') {
        let navLinks = document.querySelectorAll('.navbar li a');
        if (navLinks[idx]) navLinks[idx].classList.add('underline');
    }
}

// On page load, underline the Home nav item and attach form handler
window.addEventListener('DOMContentLoaded', function() {
    let navLinks = document.querySelectorAll('.navbar li a');
    if (navLinks[0]) navLinks[0].classList.add('underline');
    
    // Attach form submission handler
    const predictForm = document.getElementById('predictForm');
    if (predictForm) {
        predictForm.addEventListener('submit', handleFormSubmit);
    }
    
    // Load dashboard stats when dashboard page is opened
    const dashboardSection = document.getElementById('dashboard');
    if (dashboardSection) {
        // Use MutationObserver to detect when dashboard becomes active
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.type === 'attributes' && mutation.attributeName === 'class') {
                    if (dashboardSection.classList.contains('active')) {
                        loadDashboardStats();
                    }
                }
            });
        });
        observer.observe(dashboardSection, { attributes: true });
        
        // Also load immediately if dashboard is already active
        if (dashboardSection.classList.contains('active')) {
            loadDashboardStats();
        }
    }
});

// Handle form submission and display prediction result
async function handleFormSubmit(event) {
    event.preventDefault();
    
    // Validate form
    const form = event.target;
    if (!form.checkValidity()) {
        form.reportValidity();
        return false;
    }
    
    const formData = new FormData(form);
    const submitBtn = document.getElementById('submitBtn');
    
    // Show loading state
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Predicting...';
    }
    
    try {
        // Convert FormData to object
        const data = {};
        formData.forEach((value, key) => {
            data[key] = value;
        });
        
        // Call Flask API
        const response = await fetch('/api/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        // Reset button state
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Predict Risk';
        }
        
        if (result.success) {
            // Update prediction section
            const resultBadge = document.getElementById('resultBadge');
            const resultTitle = document.getElementById('resultTitle');
            const resultDescription = document.getElementById('resultDescription');
            
            if (resultBadge && resultTitle && resultDescription) {
                const isLikely = result.result === 'Likely';
                
                if (isLikely) {
                    resultBadge.className = 'result-badge high';
                    resultTitle.textContent = 'Likely';
                    resultDescription.innerHTML = 'This profile is predicted <strong>likely</strong> to have a stroke. Consider professional medical evaluation.';
                } else {
                    resultBadge.className = 'result-badge low';
                    resultTitle.textContent = 'Not Likely';
                    resultDescription.innerHTML = 'This profile is predicted <strong>not likely</strong> to have a stroke. Maintain healthy lifestyle and regular checkups.';
                }
                
                // Navigate to prediction page with a small delay for smooth transition
                setTimeout(() => {
                    openPage('prediction');
                }, 100);
            } else {
                console.error('Prediction elements not found');
                alert('Error: Could not display prediction result. Please try again.');
            }
        } else {
            alert('Error: ' + (result.error || 'Failed to get prediction. Please try again.'));
        }
    } catch (error) {
        console.error('Error:', error);
        
        // Reset button state
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Predict Risk';
        }
        
        alert('Error: Could not connect to the server. Please make sure the backend is running.');
    }
    
    return false;
}

// Stroke prediction logic (legacy function - kept for compatibility)
function predictStroke() {
    let age = parseInt(document.getElementById("age").value);
    let glucose = parseFloat(document.getElementById("glucose").value);
    let bmi = parseFloat(document.getElementById("bmi").value);
    let smoking = document.getElementById("smoking").value;
    let exercise = parseFloat(document.getElementById("exercise").value);

    let risk = 0;

    if (age > 50) risk += 25;
    if (glucose > 150) risk += 25;
    if (bmi > 30) risk += 20;
    if (smoking === "smokes") risk += 20;
    if (exercise < 2) risk += 10;

    let result = "";

    if (risk >= 60) {
        result = "⚠ High Stroke Risk — Consult a doctor immediately!";
    }
    else if (risk >= 30) {
        result = "⚡ Moderate Risk — Improve lifestyle habits.";
    }
    else {
        result = "✅ Low Risk — Keep maintaining a healthy lifestyle!";
    }

    document.getElementById("resultText").innerHTML = result;
    openPage("prediction");
}
