document.addEventListener('DOMContentLoaded', () => {
    const chatMessages = document.getElementById('chatMessages');
    const urlInput = document.getElementById('urlInput');
    const summarizeBtn = document.getElementById('summarizeBtn');
    const quickRepliesContainer = document.getElementById('quickReplies');

    function addMessage(content, type, isBot) {
        const messageWrapper = document.createElement('div');
        messageWrapper.className = `message ${isBot ? 'bot-message' : 'user-message'}`;

        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';

        if (isBot) {
            if (type === 'typing') {
                messageContent.innerHTML = `
                    <div class="typing-indicator">
                        <span></span><span></span><span></span>
                    </div>`;
            } else {
                messageContent.innerHTML = `
                    ${content.split('\n').map(point => `<div>${point}</div>`).join('')}
                    <span class="timestamp">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                `;
            }
        } else {
            messageContent.innerHTML = `
                ${content}
                <span class="timestamp">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            `;
        }

        messageWrapper.appendChild(messageContent);
        chatMessages.appendChild(messageWrapper);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return messageWrapper;
    }

    function showTypingIndicator() {
        return addMessage('', 'typing', true);
    }

    function removeTypingIndicator(indicator) {
        if (indicator) {
            chatMessages.removeChild(indicator);
        }
    }

    function showQuickReplies(replies) {
        quickRepliesContainer.innerHTML = '';
        replies.forEach(reply => {
            const button = document.createElement('button');
            button.className = 'quick-reply';
            button.textContent = reply.title;
            button.onclick = () => {
                urlInput.value = reply.payload;
                getSummary();
                quickRepliesContainer.innerHTML = '';
            };
            quickRepliesContainer.appendChild(button);
        });
    }

    async function getSummary() {
        const url = urlInput.value.trim();
        if (!url) return;

        addMessage(url, 'text', false);
        urlInput.value = '';
        quickRepliesContainer.innerHTML = '';

        const typingIndicator = showTypingIndicator();

        try {
            const response = await fetch('/summarize', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url })
            });

            removeTypingIndicator(typingIndicator);

            if (response.ok) {
                const data = await response.json();
                addMessage(data.summary, 'text', true);
            } else {
                const errorData = await response.json();
                addMessage(`Error: ${errorData.error || 'Failed to get summary'}`, 'text', true);
            }
        } catch (error) {
            removeTypingIndicator(typingIndicator);
            addMessage(`Error: ${error.message}`, 'text', true);
        }
    }

    summarizeBtn.addEventListener('click', getSummary);
    urlInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            getSummary();
        }
    });

    // Initial bot message
    setTimeout(() => {
        addMessage("Hello! I can help you summarize any web page. Paste a URL to get started.", 'text', true);
        showQuickReplies([
            { title: 'Summarize Wikipedia', payload: 'https://en.wikipedia.org/wiki/Main_Page' },
            { title: 'Latest Tech News', payload: 'https://techcrunch.com/' }
        ]);
    }, 500);
}); 