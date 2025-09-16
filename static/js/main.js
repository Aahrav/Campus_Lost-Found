// Main JavaScript functionality for Campus Lost & Found

// Theme management
class ThemeManager {
    constructor() {
        this.theme = localStorage.getItem('theme') || 'light';
        this.init();
    }

    init() {
        this.setTheme(this.theme);
        this.bindEvents();
    }

    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('theme', theme);
        this.theme = theme;
        this.updateThemeIcon();
    }

    toggleTheme() {
        const newTheme = this.theme === 'light' ? 'dark' : 'light';
        this.setTheme(newTheme);
    }

    updateThemeIcon() {
        const themeIcon = document.querySelector('.theme-icon');
        if (themeIcon) {
            themeIcon.textContent = this.theme === 'light' ? '🌙' : '☀️';
        }
    }

    bindEvents() {
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => this.toggleTheme());
        }
    }
}

// Navigation management
class NavigationManager {
    constructor() {
        this.init();
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        // Mobile navigation toggle
        const navToggle = document.getElementById('nav-toggle');
        const navMenu = document.getElementById('nav-menu');
        
        if (navToggle && navMenu) {
            navToggle.addEventListener('click', () => {
                navMenu.classList.toggle('active');
            });
        }

        // Dropdown menus
        const dropdownToggles = document.querySelectorAll('.dropdown-toggle');
        dropdownToggles.forEach(toggle => {
            toggle.addEventListener('click', (e) => {
                e.preventDefault();
                const dropdown = toggle.nextElementSibling;
                if (dropdown) {
                    dropdown.classList.toggle('show');
                }
            });
        });

        // Close dropdowns when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.nav-dropdown')) {
                document.querySelectorAll('.dropdown-menu').forEach(menu => {
                    menu.classList.remove('show');
                });
            }
        });
    }
}

// Alert/Message management
class AlertManager {
    constructor() {
        this.init();
    }

    init() {
        this.bindEvents();
        this.autoHideAlerts();
    }

    bindEvents() {
        const alertCloses = document.querySelectorAll('.alert-close');
        alertCloses.forEach(close => {
            close.addEventListener('click', () => {
                this.hideAlert(close.closest('.alert'));
            });
        });
    }

    hideAlert(alert) {
        if (alert) {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }
    }

    autoHideAlerts() {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => {
            if (!alert.classList.contains('alert-error')) {
                setTimeout(() => {
                    this.hideAlert(alert);
                }, 5000);
            }
        });
    }

    showAlert(message, type = 'info') {
        const alertsContainer = document.querySelector('.messages') || document.body;
        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.innerHTML = `
            ${message}
            <button class="alert-close">&times;</button>
        `;
        
        alertsContainer.appendChild(alert);
        
        // Bind close event
        const closeBtn = alert.querySelector('.alert-close');
        closeBtn.addEventListener('click', () => this.hideAlert(alert));
        
        // Auto-hide after 5 seconds
        if (type !== 'error') {
            setTimeout(() => this.hideAlert(alert), 5000);
        }
    }
}

// API utilities
class APIClient {
    constructor() {
        this.baseURL = '/api';
        this.csrfToken = this.getCSRFToken();
    }

    getCSRFToken() {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [name, value] = cookie.trim().split('=');
            if (name === 'csrftoken') {
                return value;
            }
        }
        return null;
    }

    async request(url, options = {}) {
        const config = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.csrfToken,
                ...options.headers
            },
            ...options
        };

        try {
            const response = await fetch(`${this.baseURL}${url}`, config);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }

    async get(url) {
        return this.request(url, { method: 'GET' });
    }

    async post(url, data) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    async postFormData(url, formData) {
        return this.request(url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': this.csrfToken
            },
            body: formData
        });
    }
}

// Notification management
class NotificationManager {
    constructor() {
        this.apiClient = new APIClient();
        this.alertManager = new AlertManager();
        this.init();
    }

    init() {
        this.updateNotificationCount();
        this.bindEvents();
        
        // Poll for new notifications every 30 seconds
        setInterval(() => {
            this.updateNotificationCount();
        }, 30000);
    }

    bindEvents() {
        // Mark notifications as read when clicked
        document.addEventListener('click', (e) => {
            if (e.target.closest('.notification-item')) {
                this.markAsRead(e.target.closest('.notification-item'));
            }
        });
    }

    async updateNotificationCount() {
        try {
            const response = await this.apiClient.get('/notifications/count/');
            const count = response.count || 0;
            
            const badge = document.getElementById('notification-count');
            if (badge) {
                badge.textContent = count;
                badge.style.display = count > 0 ? 'inline' : 'none';
            }
        } catch (error) {
            console.error('Failed to update notification count:', error);
        }
    }

    async markAsRead(notificationElement) {
        const notificationId = notificationElement.dataset.notificationId;
        if (!notificationId) return;

        try {
            await this.apiClient.post('/notifications/read/', {
                notification_id: notificationId
            });
            
            notificationElement.classList.add('read');
            this.updateNotificationCount();
        } catch (error) {
            console.error('Failed to mark notification as read:', error);
        }
    }
}

// Image upload and preview
class ImageUploadManager {
    constructor(container) {
        this.container = container;
        this.maxFiles = 6;
        this.maxSize = 4 * 1024 * 1024; // 4MB
        this.allowedTypes = ['image/jpeg', 'image/jpg', 'image/png'];
        this.files = [];
        this.init();
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        const fileInput = this.container.querySelector('input[type="file"]');
        const dropZone = this.container.querySelector('.drop-zone');
        
        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                this.handleFiles(e.target.files);
            });
        }

        if (dropZone) {
            dropZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropZone.classList.add('dragover');
            });

            dropZone.addEventListener('dragleave', () => {
                dropZone.classList.remove('dragover');
            });

            dropZone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropZone.classList.remove('dragover');
                this.handleFiles(e.dataTransfer.files);
            });
        }
    }

    handleFiles(fileList) {
        const files = Array.from(fileList);
        
        for (const file of files) {
            if (this.files.length >= this.maxFiles) {
                this.showError(`Maximum ${this.maxFiles} files allowed`);
                break;
            }

            if (!this.allowedTypes.includes(file.type)) {
                this.showError(`File type ${file.type} not allowed`);
                continue;
            }

            if (file.size > this.maxSize) {
                this.showError(`File ${file.name} is too large (max 4MB)`);
                continue;
            }

            this.addFile(file);
        }
    }

    addFile(file) {
        this.files.push(file);
        this.createPreview(file);
    }

    createPreview(file) {
        const preview = document.createElement('div');
        preview.className = 'image-preview';
        
        const img = document.createElement('img');
        img.src = URL.createObjectURL(file);
        img.alt = file.name;
        
        const removeBtn = document.createElement('button');
        removeBtn.className = 'remove-image';
        removeBtn.innerHTML = '&times;';
        removeBtn.addEventListener('click', () => {
            this.removeFile(file, preview);
        });
        
        preview.appendChild(img);
        preview.appendChild(removeBtn);
        
        const previewContainer = this.container.querySelector('.image-previews');
        if (previewContainer) {
            previewContainer.appendChild(preview);
        }
    }

    removeFile(file, preview) {
        const index = this.files.indexOf(file);
        if (index > -1) {
            this.files.splice(index, 1);
        }
        preview.remove();
        URL.revokeObjectURL(preview.querySelector('img').src);
    }

    showError(message) {
        const alertManager = new AlertManager();
        alertManager.showAlert(message, 'error');
    }

    getFiles() {
        return this.files;
    }
}

// Privacy blur tool
class BlurTool {
    constructor(canvas, image) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.image = image;
        this.isDrawing = false;
        this.blurAreas = [];
        this.init();
    }

    init() {
        this.setupCanvas();
        this.bindEvents();
    }

    setupCanvas() {
        this.canvas.width = this.image.naturalWidth;
        this.canvas.height = this.image.naturalHeight;
        this.drawImage();
    }

    drawImage() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.ctx.drawImage(this.image, 0, 0);
        
        // Apply blur to marked areas
        this.blurAreas.forEach(area => {
            this.applyBlur(area);
        });
    }

    bindEvents() {
        this.canvas.addEventListener('mousedown', (e) => {
            this.isDrawing = true;
            this.startArea(e);
        });

        this.canvas.addEventListener('mousemove', (e) => {
            if (this.isDrawing) {
                this.updateArea(e);
            }
        });

        this.canvas.addEventListener('mouseup', () => {
            this.isDrawing = false;
            this.finishArea();
        });
    }

    startArea(e) {
        const rect = this.canvas.getBoundingClientRect();
        const scaleX = this.canvas.width / rect.width;
        const scaleY = this.canvas.height / rect.height;
        
        this.currentArea = {
            startX: (e.clientX - rect.left) * scaleX,
            startY: (e.clientY - rect.top) * scaleY,
            endX: (e.clientX - rect.left) * scaleX,
            endY: (e.clientY - rect.top) * scaleY
        };
    }

    updateArea(e) {
        const rect = this.canvas.getBoundingClientRect();
        const scaleX = this.canvas.width / rect.width;
        const scaleY = this.canvas.height / rect.height;
        
        this.currentArea.endX = (e.clientX - rect.left) * scaleX;
        this.currentArea.endY = (e.clientY - rect.top) * scaleY;
        
        this.drawImage();
        this.drawSelection();
    }

    drawSelection() {
        this.ctx.strokeStyle = '#ff0000';
        this.ctx.lineWidth = 2;
        this.ctx.strokeRect(
            this.currentArea.startX,
            this.currentArea.startY,
            this.currentArea.endX - this.currentArea.startX,
            this.currentArea.endY - this.currentArea.startY
        );
    }

    finishArea() {
        if (this.currentArea) {
            this.blurAreas.push({ ...this.currentArea });
            this.drawImage();
        }
    }

    applyBlur(area) {
        const imageData = this.ctx.getImageData(
            area.startX,
            area.startY,
            area.endX - area.startX,
            area.endY - area.startY
        );
        
        // Simple box blur
        const blurredData = this.boxBlur(imageData, 10);
        
        this.ctx.putImageData(
            blurredData,
            area.startX,
            area.startY
        );
    }

    boxBlur(imageData, radius) {
        const data = imageData.data;
        const width = imageData.width;
        const height = imageData.height;
        
        for (let y = 0; y < height; y++) {
            for (let x = 0; x < width; x++) {
                let r = 0, g = 0, b = 0, count = 0;
                
                for (let dy = -radius; dy <= radius; dy++) {
                    for (let dx = -radius; dx <= radius; dx++) {
                        const ny = y + dy;
                        const nx = x + dx;
                        
                        if (ny >= 0 && ny < height && nx >= 0 && nx < width) {
                            const idx = (ny * width + nx) * 4;
                            r += data[idx];
                            g += data[idx + 1];
                            b += data[idx + 2];
                            count++;
                        }
                    }
                }
                
                const idx = (y * width + x) * 4;
                data[idx] = r / count;
                data[idx + 1] = g / count;
                data[idx + 2] = b / count;
            }
        }
        
        return imageData;
    }

    getBlurredImage() {
        return this.canvas.toDataURL('image/png');
    }
}

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Initialize core managers
    new ThemeManager();
    new NavigationManager();
    new AlertManager();
    
    // Initialize notification manager if user is authenticated
    if (document.querySelector('.notification-badge')) {
        new NotificationManager();
    }
    
    // Initialize image upload managers
    document.querySelectorAll('.image-upload-container').forEach(container => {
        new ImageUploadManager(container);
    });
    
    // Initialize blur tools
    document.querySelectorAll('.blur-tool').forEach(tool => {
        const canvas = tool.querySelector('canvas');
        const image = tool.querySelector('img');
        if (canvas && image) {
            new BlurTool(canvas, image);
        }
    });
});

// Export classes for use in other scripts
window.CampusLnF = {
    ThemeManager,
    NavigationManager,
    AlertManager,
    APIClient,
    NotificationManager,
    ImageUploadManager,
    BlurTool
};
