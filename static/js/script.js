document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('urlInput');
    const summarizeBtn = document.getElementById('summarizeBtn');

    summarizeBtn.addEventListener('click', getSummary);

    urlInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            getSummary();
        }
    });
});

function addMessage(content, type) {
    const chatMessages = document.getElementById('chatMessages');
    const messageElement = document.createElement('article');
    messageElement.className = `message ${type}-message`;
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    if (type === 'user') {
        messageElement.innerHTML = `
            ${content}
            <div class="timestamp">${timestamp}</div>
        `;
    } else {
        messageElement.innerHTML = `
            ${content.split('\n').map(point => {
                return point.startsWith('• ') 
                    ? `<div class="bullet-point">${point.substring(2)}</div>`
                    : `<div class="bullet-point">${point}</div>`;
            }).join('')}
            <div class="timestamp">${timestamp}</div>
        `;
    }
    
    chatMessages.appendChild(messageElement);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function getSummary() {
    const urlInput = document.getElementById('urlInput');
    const loadingDiv = document.getElementById('loading');
    const errorDiv = document.getElementById('error');
    const summarizeBtn = document.getElementById('summarizeBtn');
    const url = urlInput.value.trim();

    // Reset display
    errorDiv.style.display = 'none';
    errorDiv.textContent = '';

    // Validate URL
    if (!url) {
        errorDiv.textContent = 'Please enter a URL';
        errorDiv.style.display = 'block';
        return;
    }

    try {
        new URL(url);
    } catch (e) {
        errorDiv.textContent = 'Please enter a valid URL';
        errorDiv.style.display = 'block';
        return;
    }

    // Add user message
    addMessage(url, 'user');

    // Show loading and disable button
    loadingDiv.style.display = 'block';
    summarizeBtn.disabled = true;
    urlInput.disabled = true;
    
    // Set up progress simulation
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    let progress = 0;
    const progressSteps = [
        { percent: 10, text: "Fetching webpage..." },
        { percent: 30, text: "Extracting content..." },
        { percent: 50, text: "Processing text..." },
        { percent: 70, text: "Generating summary..." },
        { percent: 90, text: "Formatting results..." }
    ];
    
    // Progress simulation interval
    const progressInterval = setInterval(() => {
        const nextStep = progressSteps.find(step => progress < step.percent);
        if (nextStep) {
            progress = nextStep.percent;
            progressBar.style.width = `${progress}%`;
            progressText.textContent = nextStep.text;
        }
    }, 1000);

    try {
        const response = await fetch('/summarize', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url: url })
        });

        const data = await response.json();

        if (response.ok) {
            addMessage(data.summary, 'bot');
        } else {
            throw new Error(data.error || 'Failed to generate summary');
        }
    } catch (error) {
        errorDiv.textContent = error.message;
        errorDiv.style.display = 'block';
    } finally {
        // Complete the progress bar animation
        progressBar.style.width = '100%';
        progressText.textContent = 'Complete!';
        
        // Clear the progress interval
        clearInterval(progressInterval);
        
        // Hide loading after a short delay to show completion
        setTimeout(() => {
            loadingDiv.style.display = 'none';
            summarizeBtn.disabled = false;
            urlInput.disabled = false;
            urlInput.value = '';
        }, 500);
    }
} 