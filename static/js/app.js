/**
 * CRAD AI Agricultural Advisory System
 * Main JavaScript Application
 */

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

/**
 * Main application initialization
 */
function initializeApp() {
    // Initialize Feather icons
    if (typeof feather !== 'undefined') {
        feather.replace();
    }

    // Initialize tooltips
    initializeTooltips();
    
    // Initialize form validation
    initializeFormValidation();
    
    // Initialize real-time features
    initializeRealTimeFeatures();
    
    // Initialize page-specific functionality
    initializePageSpecificFeatures();
}

/**
 * Initialize Bootstrap tooltips
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize form validation
 */
function initializeFormValidation() {
    // Custom validation for farm form
    const farmForm = document.querySelector('form[action*="new_farm"]');
    if (farmForm) {
        farmForm.addEventListener('submit', function(event) {
            if (!validateFarmForm()) {
                event.preventDefault();
                event.stopPropagation();
            }
        });
    }

    // Soil sample form validation
    const soilForm = document.querySelector('form[action*="add_soil_sample"]');
    if (soilForm) {
        soilForm.addEventListener('submit', function(event) {
            if (!validateSoilForm()) {
                event.preventDefault();
                event.stopPropagation();
            }
        });
    }

    // Real-time validation feedback
    const inputs = document.querySelectorAll('input[type="number"]');
    inputs.forEach(input => {
        input.addEventListener('input', function() {
            validateNumberInput(this);
        });
    });
}

/**
 * Validate farm form
 */
function validateFarmForm() {
    let isValid = true;
    const errors = [];

    // Farm name validation
    const nameInput = document.querySelector('input[name="name"]');
    if (nameInput && nameInput.value.trim().length < 2) {
        errors.push('Farm name must be at least 2 characters long');
        showFieldError(nameInput, 'Farm name is too short');
        isValid = false;
    }

    // Area validation
    const areaInput = document.querySelector('input[name="area_ha"]');
    if (areaInput && areaInput.value) {
        const area = parseFloat(areaInput.value);
        if (area <= 0 || area > 10000) {
            errors.push('Farm area must be between 0.1 and 10,000 hectares');
            showFieldError(areaInput, 'Invalid area range');
            isValid = false;
        }
    }

    // Altitude validation
    const altitudeInput = document.querySelector('input[name="altitude_m"]');
    if (altitudeInput && altitudeInput.value) {
        const altitude = parseFloat(altitudeInput.value);
        if (altitude < 0 || altitude > 6000) {
            errors.push('Altitude must be between 0 and 6,000 meters');
            showFieldError(altitudeInput, 'Invalid altitude range');
            isValid = false;
        }
    }

    // Slope validation
    const slopeInput = document.querySelector('input[name="slope_pct"]');
    if (slopeInput && slopeInput.value) {
        const slope = parseFloat(slopeInput.value);
        if (slope < 0 || slope > 100) {
            errors.push('Slope must be between 0% and 100%');
            showFieldError(slopeInput, 'Invalid slope percentage');
            isValid = false;
        }
    }

    if (errors.length > 0) {
        showErrorAlert('Please correct the following errors:\n' + errors.join('\n'));
    }

    return isValid;
}

/**
 * Validate soil form
 */
function validateSoilForm() {
    let isValid = true;
    const errors = [];

    // pH validation
    const phInput = document.querySelector('input[name="ph"]');
    if (phInput && phInput.value) {
        const ph = parseFloat(phInput.value);
        if (ph < 0 || ph > 14) {
            errors.push('pH must be between 0 and 14');
            showFieldError(phInput, 'Invalid pH range');
            isValid = false;
        }
    }

    // Nutrient validation (NPK)
    const nutrients = ['n_ppm', 'p_ppm', 'k_ppm'];
    nutrients.forEach(nutrient => {
        const input = document.querySelector(`input[name="${nutrient}"]`);
        if (input && input.value) {
            const value = parseFloat(input.value);
            if (value < 0 || value > 10000) {
                errors.push(`${nutrient.toUpperCase()} must be between 0 and 10,000 ppm`);
                showFieldError(input, 'Invalid nutrient range');
                isValid = false;
            }
        }
    });

    // Percentage validation
    const percentages = ['om_pct', 'moisture_pct'];
    percentages.forEach(pct => {
        const input = document.querySelector(`input[name="${pct}"]`);
        if (input && input.value) {
            const value = parseFloat(input.value);
            if (value < 0 || value > 100) {
                errors.push(`${pct} must be between 0% and 100%`);
                showFieldError(input, 'Invalid percentage range');
                isValid = false;
            }
        }
    });

    if (errors.length > 0) {
        showErrorAlert('Please correct the following errors:\n' + errors.join('\n'));
    }

    return isValid;
}

/**
 * Validate number input in real-time
 */
function validateNumberInput(input) {
    const value = parseFloat(input.value);
    const min = parseFloat(input.getAttribute('min'));
    const max = parseFloat(input.getAttribute('max'));

    // Remove previous validation classes
    input.classList.remove('is-valid', 'is-invalid');

    if (input.value === '') {
        return; // Empty is okay for optional fields
    }

    if (isNaN(value)) {
        input.classList.add('is-invalid');
        return;
    }

    if ((min !== null && value < min) || (max !== null && value > max)) {
        input.classList.add('is-invalid');
        return;
    }

    input.classList.add('is-valid');
}

/**
 * Show field-specific error
 */
function showFieldError(field, message) {
    field.classList.add('is-invalid');
    
    // Remove existing feedback
    const existingFeedback = field.parentNode.querySelector('.invalid-feedback');
    if (existingFeedback) {
        existingFeedback.remove();
    }

    // Add new feedback
    const feedback = document.createElement('div');
    feedback.className = 'invalid-feedback';
    feedback.textContent = message;
    field.parentNode.appendChild(feedback);
}

/**
 * Show error alert
 */
function showErrorAlert(message) {
    // Create alert if it doesn't exist
    let alertContainer = document.querySelector('.alert-container');
    if (!alertContainer) {
        alertContainer = document.createElement('div');
        alertContainer.className = 'alert-container container mt-3';
        document.querySelector('main').insertBefore(alertContainer, document.querySelector('main').firstChild);
    }

    const alert = document.createElement('div');
    alert.className = 'alert alert-danger alert-dismissible fade show';
    alert.innerHTML = `
        ${message.replace(/\n/g, '<br>')}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    alertContainer.appendChild(alert);

    // Auto-remove after 10 seconds
    setTimeout(() => {
        if (alert.parentNode) {
            alert.remove();
        }
    }, 10000);
}

/**
 * Show success alert
 */
function showSuccessAlert(message) {
    let alertContainer = document.querySelector('.alert-container');
    if (!alertContainer) {
        alertContainer = document.createElement('div');
        alertContainer.className = 'alert-container container mt-3';
        document.querySelector('main').insertBefore(alertContainer, document.querySelector('main').firstChild);
    }

    const alert = document.createElement('div');
    alert.className = 'alert alert-success alert-dismissible fade show';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    alertContainer.appendChild(alert);

    setTimeout(() => {
        if (alert.parentNode) {
            alert.remove();
        }
    }, 5000);
}

/**
 * Initialize real-time features
 */
function initializeRealTimeFeatures() {
    // Auto-save form data to localStorage
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        const inputs = form.querySelectorAll('input, select, textarea');
        inputs.forEach(input => {
            // Load saved data
            const savedValue = localStorage.getItem(`crad_${input.name}`);
            if (savedValue && !input.value) {
                input.value = savedValue;
            }

            // Save data on change
            input.addEventListener('change', function() {
                localStorage.setItem(`crad_${this.name}`, this.value);
            });
        });

        // Clear saved data on successful submit
        form.addEventListener('submit', function() {
            const inputs = this.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                localStorage.removeItem(`crad_${input.name}`);
            });
        });
    });

    // Update relative timestamps
    updateTimestamps();
    setInterval(updateTimestamps, 60000); // Update every minute
}

/**
 * Update relative timestamps
 */
function updateTimestamps() {
    const timestamps = document.querySelectorAll('[data-timestamp]');
    timestamps.forEach(element => {
        const timestamp = new Date(element.getAttribute('data-timestamp'));
        element.textContent = getRelativeTime(timestamp);
    });
}

/**
 * Get relative time string
 */
function getRelativeTime(date) {
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 1) return 'Just now';
    if (minutes < 60) return `${minutes} minute${minutes > 1 ? 's' : ''} ago`;
    if (hours < 24) return `${hours} hour${hours > 1 ? 's' : ''} ago`;
    if (days < 30) return `${days} day${days > 1 ? 's' : ''} ago`;
    return date.toLocaleDateString();
}

/**
 * Initialize page-specific features
 */
function initializePageSpecificFeatures() {
    const currentPage = getCurrentPage();

    switch (currentPage) {
        case 'dashboard':
            initializeDashboard();
            break;
        case 'farms':
            initializeFarms();
            break;
        case 'farm_detail':
            initializeFarmDetail();
            break;
        case 'chat':
            initializeChat();
            break;
        case 'recommendations':
            initializeRecommendations();
            break;
    }
}

/**
 * Get current page identifier
 */
function getCurrentPage() {
    const path = window.location.pathname;
    
    if (path.includes('/dashboard')) return 'dashboard';
    if (path.includes('/farms') && path.split('/').length > 3) return 'farm_detail';
    if (path.includes('/farms')) return 'farms';
    if (path.includes('/chat')) return 'chat';
    if (path.includes('/recommendations')) return 'recommendations';
    
    return 'index';
}

/**
 * Initialize dashboard features
 */
function initializeDashboard() {
    // Animate stat cards on load
    const statCards = document.querySelectorAll('.dashboard-stat-card');
    statCards.forEach((card, index) => {
        setTimeout(() => {
            card.classList.add('fade-in');
        }, index * 100);
    });

    // Add click tracking for quick actions
    const quickActions = document.querySelectorAll('.btn[href*="new_farm"], .btn[href*="chat"]');
    quickActions.forEach(action => {
        action.addEventListener('click', function() {
            trackEvent('dashboard_quick_action', this.textContent.trim());
        });
    });
}

/**
 * Initialize farms page features
 */
function initializeFarms() {
    // Add farm search functionality
    const searchInput = document.querySelector('#farmSearch');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            filterFarms(this.value);
        });
    }

    // Initialize farm card interactions
    const farmCards = document.querySelectorAll('.card');
    farmCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
}

/**
 * Filter farms based on search term
 */
function filterFarms(searchTerm) {
    const farmCards = document.querySelectorAll('.farm-card');
    const term = searchTerm.toLowerCase();

    farmCards.forEach(card => {
        const farmName = card.querySelector('.card-title').textContent.toLowerCase();
        const visible = farmName.includes(term);
        card.style.display = visible ? 'block' : 'none';
    });
}

/**
 * Initialize farm detail features
 */
function initializeFarmDetail() {
    // Soil sample chart initialization
    const chartCanvas = document.querySelector('#soilTrendChart');
    if (chartCanvas) {
        initializeSoilChart(chartCanvas);
    }

    // Modal form handling
    const soilModal = document.querySelector('#addSoilModal');
    if (soilModal) {
        soilModal.addEventListener('show.bs.modal', function() {
            // Focus on first input when modal opens
            setTimeout(() => {
                const firstInput = this.querySelector('input:not([type="hidden"])');
                if (firstInput) firstInput.focus();
            }, 150);
        });
    }
}

/**
 * Initialize soil trend chart
 */
function initializeSoilChart(canvas) {
    // This would integrate with Chart.js in a real implementation
    const ctx = canvas.getContext('2d');
    
    // Simple placeholder chart
    ctx.fillStyle = '#e5e7eb';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = '#374151';
    ctx.font = '14px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Soil Trend Chart', canvas.width / 2, canvas.height / 2);
    ctx.fillText('(Chart.js integration needed)', canvas.width / 2, canvas.height / 2 + 20);
}

/**
 * Initialize chat features
 */
function initializeChat() {
    const chatForm = document.querySelector('#chatForm');
    const messageInput = document.querySelector('#messageInput');
    const chatMessages = document.querySelector('#chatMessages');

    if (!chatForm) return;

    // Expand textarea as user types
    if (messageInput) {
        messageInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });

        // Send message on Enter (but not Shift+Enter)
        messageInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                chatForm.dispatchEvent(new Event('submit'));
            }
        });
    }

    // Auto-scroll chat to bottom
    if (chatMessages) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

/**
 * Initialize recommendations page
 */
function initializeRecommendations() {
    // Add filtering functionality
    const filterButtons = document.querySelectorAll('.dropdown-item[href*="type="]');
    filterButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            filterRecommendations(this.href.split('type=')[1]);
        });
    });

    // Initialize recommendation modals
    const recCards = document.querySelectorAll('.card[data-rec-id]');
    recCards.forEach(card => {
        card.addEventListener('click', function() {
            const recId = this.getAttribute('data-rec-id');
            showRecommendationDetails(recId);
        });
    });
}

/**
 * Filter recommendations by type
 */
function filterRecommendations(type) {
    const recCards = document.querySelectorAll('.recommendation-card');
    
    recCards.forEach(card => {
        const cardType = card.getAttribute('data-type');
        const visible = !type || cardType === type;
        card.style.display = visible ? 'block' : 'none';
    });

    // Update filter button text
    const filterButton = document.querySelector('.dropdown-toggle');
    if (filterButton) {
        const typeNames = {
            'crop': 'Crop Recommendations',
            'fertilizer': 'Fertilizer Advice',
            'irrigation': 'Irrigation Plans',
            'pest': 'Pest Management'
        };
        filterButton.innerHTML = `<i data-feather="filter" class="me-2"></i>${typeNames[type] || 'All Types'}`;
        feather.replace();
    }
}

/**
 * Show recommendation details in modal
 */
function showRecommendationDetails(recId) {
    const modal = new bootstrap.Modal(document.getElementById('recommendationModal'));
    const modalBody = document.querySelector('#recommendationModal .modal-body');
    
    modalBody.innerHTML = '<div class="text-center p-4"><i data-feather="loader" class="spinner"></i> Loading...</div>';
    modal.show();
    feather.replace();

    // Simulate loading recommendation details
    setTimeout(() => {
        modalBody.innerHTML = `
            <div class="recommendation-details">
                <h6>Detailed Recommendation #${recId}</h6>
                <p>This would contain the full recommendation details, including:</p>
                <ul>
                    <li>Complete analysis results</li>
                    <li>Step-by-step implementation guide</li>
                    <li>Risk factors and mitigation strategies</li>
                    <li>Expected outcomes and monitoring tips</li>
                </ul>
                <div class="alert alert-info mt-3">
                    <strong>Note:</strong> This is a placeholder. In the full implementation, 
                    this would load actual recommendation data from the API.
                </div>
            </div>
        `;
    }, 1000);
}

/**
 * Track events for analytics (placeholder)
 */
function trackEvent(event, data) {
    console.log('Event tracked:', event, data);
    // In production, this would send to analytics service
}

/**
 * Utility function to format numbers
 */
function formatNumber(num, decimals = 1) {
    if (num === null || num === undefined) return 'N/A';
    return parseFloat(num).toFixed(decimals);
}

/**
 * Utility function to format dates
 */
function formatDate(date, options = {}) {
    if (!date) return 'N/A';
    const d = new Date(date);
    return d.toLocaleDateString('en-RW', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        ...options
    });
}

/**
 * Utility function to get season from date
 */
function getCurrentSeason(date = new Date()) {
    const month = date.getMonth() + 1; // JavaScript months are 0-indexed
    
    // Season A: September (9) to January (1)
    // Season B: February (2) to July (7)
    if (month >= 9 || month === 1) {
        return 'A';
    } else if (month >= 2 && month <= 7) {
        return 'B';
    } else {
        return 'A'; // Default to Season A for August
    }
}

/**
 * Utility function to get season description
 */
function getSeasonDescription(season) {
    const descriptions = {
        'A': 'Season A (Sept-Jan) - Main rainy season',
        'B': 'Season B (Feb-July) - Short rains & dry season'
    };
    return descriptions[season] || 'Unknown season';
}

/**
 * Initialize service worker for offline functionality (future enhancement)
 */
function initializeServiceWorker() {
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('Service Worker registered:', registration);
            })
            .catch(error => {
                console.log('Service Worker registration failed:', error);
            });
    }
}

/**
 * Handle network status changes
 */
function handleNetworkChanges() {
    window.addEventListener('online', function() {
        showSuccessAlert('Connection restored');
    });

    window.addEventListener('offline', function() {
        showErrorAlert('No internet connection. Some features may be limited.');
    });
}

// Initialize network handling
handleNetworkChanges();

// Export functions for global use
window.CRADApp = {
    showSuccessAlert,
    showErrorAlert,
    formatNumber,
    formatDate,
    getCurrentSeason,
    getSeasonDescription,
    trackEvent
};
