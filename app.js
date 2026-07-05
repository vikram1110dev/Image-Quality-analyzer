document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const resultsPanel = document.getElementById('resultsPanel');
    const loaderOverlay = document.getElementById('loaderOverlay');
    const previewImage = document.getElementById('previewImage');
    const dimensionsBadge = document.getElementById('dimensionsBadge');
    
    // Results elements
    const overallScore = document.getElementById('overallScore');
    const qualityLabel = document.getElementById('qualityLabel');
    const scoreRing = document.getElementById('scoreRing');
    
    const sharpnessVal = document.getElementById('sharpnessVal');
    const sharpnessBar = document.getElementById('sharpnessBar');
    
    const brightnessVal = document.getElementById('brightnessVal');
    const brightnessBar = document.getElementById('brightnessBar');
    
    const contrastVal = document.getElementById('contrastVal');
    const contrastBar = document.getElementById('contrastBar');
    
    const noiseVal = document.getElementById('noiseVal');
    const noiseBar = document.getElementById('noiseBar');
    
    const feedbackList = document.getElementById('feedbackList');
    const resetBtn = document.getElementById('resetBtn');

    // Drag and Drop event handlers
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });

    function highlight(e) {
        e.preventDefault();
        dropZone.classList.add('dragover');
    }

    function unhighlight(e) {
        e.preventDefault();
        dropZone.classList.remove('dragover');
    }

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });

    dropZone.addEventListener('click', (e) => {
        if (e.target !== fileInput && e.target.tagName !== 'LABEL') {
            fileInput.click();
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (fileInput.files.length > 0) {
            handleFile(fileInput.files[0]);
        }
    });

    // Reset button
    resetBtn.addEventListener('click', () => {
        resultsPanel.classList.add('hidden');
        dropZone.classList.remove('hidden');
        fileInput.value = '';
        previewImage.src = '';
    });

    function handleFile(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please upload an image file (PNG, JPG, etc.).');
            return;
        }

        // Show local preview immediately
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImage.src = e.target.result;
        };
        reader.readAsDataURL(file);

        // Upload and Analyze
        uploadImage(file);
    }

    function uploadImage(file) {
        // Show loader
        loaderOverlay.classList.remove('hidden');
        
        const formData = new FormData();
        formData.append('file', file);

        fetch('/analyze', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => { throw new Error(err.detail || 'Upload failed') });
            }
            return response.json();
        })
        .then(data => {
            loaderOverlay.classList.add('hidden');
            dropZone.classList.add('hidden');
            resultsPanel.classList.remove('hidden');
            
            displayResults(data);
        })
        .catch(error => {
            loaderOverlay.classList.add('hidden');
            console.error('Error:', error);
            alert(`Analysis failed: ${error.message}`);
        });
    }

    function displayResults(data) {
        // Dimensions
        dimensionsBadge.textContent = data.dimensions;
        
        // Animated Score Ring (Circumference is 440)
        const score = data.score;
        animateNumber(overallScore, 0, score, 1000);
        
        const offset = 440 - (440 * score) / 100;
        scoreRing.style.strokeDashoffset = offset;
        
        // Quality Badge
        qualityLabel.textContent = data.label;
        qualityLabel.className = `badge ${data.color}`;

        // Detailed Metrics Animation
        animateMetric(sharpnessVal, sharpnessBar, data.metrics.sharpness);
        animateMetric(brightnessVal, brightnessBar, data.metrics.brightness);
        animateMetric(contrastVal, contrastBar, data.metrics.contrast);
        animateMetric(noiseVal, noiseBar, data.metrics.noise);

        // Feedback List
        feedbackList.innerHTML = '';
        data.comments.forEach(comment => {
            const item = document.createElement('div');
            item.className = `feedback-item ${comment.status}`;
            
            let icon = '✨';
            if (comment.status === 'good') icon = '✓';
            else if (comment.status === 'fair') icon = '⚠';
            else if (comment.status === 'poor') icon = '✗';

            item.innerHTML = `
                <span class="feedback-icon">${icon}</span>
                <div class="feedback-text">${comment.text}</div>
            `;
            feedbackList.appendChild(item);
        });
    }

    function animateMetric(valElement, barElement, value) {
        animateNumber(valElement, 0, value, 1000, '%');
        barElement.style.width = `${value}%`;
    }

    function animateNumber(element, start, end, duration, suffix = '') {
        let startTime = null;

        function step(timestamp) {
            if (!startTime) startTime = timestamp;
            const progress = Math.min((timestamp - startTime) / duration, 1);
            const current = progress * (end - start) + start;
            element.textContent = current.toFixed(1) + suffix;
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                element.textContent = end.toFixed(1) + suffix;
            }
        }
        window.requestAnimationFrame(step);
    }
});
