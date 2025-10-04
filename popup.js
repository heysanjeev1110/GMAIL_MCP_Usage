// popup.js

// 🚨 CHANGE REQUIRED: Define the API Key constant
const API_KEY = "your_strong_default_secret_key_12345"; 
// NOTE: This must match the default/env variable in talk2mcp-2.py

// Function to check for a valid email format (preserved from previous context)
const isValidRecipientList = (recipientList) => {
    const list = recipientList.trim();
    if (list === "") return true;
    const emails = list.split(';').map(email => email.trim()).filter(email => email !== "");
    const SINGLE_EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emails.every(email => SINGLE_EMAIL_REGEX.test(email));
};

document.getElementById('emailForm').addEventListener('submit', function(event) {
    event.preventDefault();
    
    const recipient = document.getElementById('recipient').value.trim();
    const subject = document.getElementById('subject').value;
    const content = document.getElementById('content').value;
    const statusMessage = document.getElementById('status-message');
    const sendButton = document.getElementById('sendButton');

    // 1. Check if recipient list is invalid 
    if (!isValidRecipientList(recipient)) {
        statusMessage.textContent = 'Please enter valid email addresses separated by semicolons (e.g., a@b.com; c@d.org).';
        statusMessage.className = 'error';
        return;
    }
    
    statusMessage.textContent = 'Sending...';
    statusMessage.className = '';
    sendButton.disabled = true;

    let endpoint = '/send_email_mcp';

    // 2. Determine which endpoint to call: Default logic if content is empty.
    if (!content.trim()) {
        endpoint = '/send_default_email_mcp';
    }

    let data = {
        recipient_id: recipient,
        subject: subject,
        message: content 
    };

    fetch(`http://127.0.0.1:8000${endpoint}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            // ⭐️ CRITICAL CHANGE: Add the Authorization header
            'Authorization': `Bearer ${API_KEY}` 
        },
        body: JSON.stringify(data),
    })
    .then(response => {
        if (!response.ok) {
            // Throw an error to be caught in the .catch block
            return response.json().then(err => { 
                // Display the specific error detail from FastAPI (e.g., "Invalid API Key.")
                throw new Error(err.detail || `HTTP error! status: ${response.status}`); 
            });
        }
        return response.json();
    })
    .then(data => {
        statusMessage.textContent = `Success: ${data.message}`;
        statusMessage.className = 'success';
        console.log('Server response:', data);
    })
    .catch((error) => {
        statusMessage.textContent = `Failed to send email: ${error.message}`;
        statusMessage.className = 'error';
        console.error('Fetch error:', error);
    })
    .finally(() => {
        sendButton.disabled = false;
    });
});