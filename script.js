document.addEventListener('DOMContentLoaded', () => {
  // DOM Elements
  const themeToggle = document.getElementById('theme-toggle');
  const chatForm = document.getElementById('chat-form');
  const messageInput = document.getElementById('message-input');
  const chatMessages = document.getElementById('chat-messages');
  const clearChatBtn = document.getElementById('clear-chat');
  const suggestionsBox = document.getElementById('suggestions-box');
  const faqList = document.getElementById('faq-list');
  const categoryTabs = document.getElementById('category-tabs');

  let allFAQs = []; // Stored local copy of database

  // 1. Theme Configuration & Toggle
  const savedTheme = localStorage.getItem('aura-theme') || 'dark';
  if (savedTheme === 'light') {
    document.body.classList.remove('dark-theme');
    document.body.classList.add('light-theme');
  } else {
    document.body.classList.add('dark-theme');
    document.body.classList.remove('light-theme');
  }

  themeToggle.addEventListener('click', () => {
    if (document.body.classList.contains('dark-theme')) {
      document.body.classList.remove('dark-theme');
      document.body.classList.add('light-theme');
      localStorage.setItem('aura-theme', 'light');
    } else {
      document.body.classList.remove('light-theme');
      document.body.classList.add('dark-theme');
      localStorage.setItem('aura-theme', 'dark');
    }
  });

  // Helper: Get human-friendly timestamp
  function getTimestamp() {
    const now = new Date();
    let hours = now.getHours();
    let minutes = now.getMinutes();
    const ampm = hours >= 12 ? 'PM' : 'AM';
    hours = hours % 12;
    hours = hours ? hours : 12; // the hour '0' should be '12'
    minutes = minutes < 10 ? '0' + minutes : minutes;
    return `${hours}:${minutes} ${ampm}`;
  }

  // 2. Chat Helpers
  function appendMessage(sender, text, isSuggestions = false, suggestions = []) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', `${sender}-message`, 'fade-in');

    const avatarHTML = sender === 'bot' 
      ? `<div class="msg-avatar"><i data-lucide="bot"></i></div>`
      : `<div class="msg-avatar"><i data-lucide="user"></i></div>`;

    const contentHTML = `
      <div class="msg-bubble">
        <p>${text}</p>
        <div class="time-stamp">${getTimestamp()}</div>
      </div>
    `;

    messageDiv.innerHTML = avatarHTML + contentHTML;
    chatMessages.appendChild(messageDiv);
    
    // Initialize icons for new elements
    if (window.lucide) {
      window.lucide.createIcons();
    }
    
    // Auto Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // Handle suggestion chips update
    if (isSuggestions && suggestions.length > 0) {
      renderSuggestionChips(suggestions);
    } else {
      // Clear suggestion chips if response matched perfectly
      if (sender === 'bot') {
        suggestionsBox.innerHTML = '';
      }
    }
  }

  // Create typing indicator HTML
  function showTypingIndicator() {
    const indicatorDiv = document.createElement('div');
    indicatorDiv.classList.add('message', 'bot-message', 'fade-in');
    indicatorDiv.id = 'typing-indicator';

    indicatorDiv.innerHTML = `
      <div class="msg-avatar"><i data-lucide="bot"></i></div>
      <div class="msg-bubble">
        <div class="typing-dots">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>
    `;
    chatMessages.appendChild(indicatorDiv);
    if (window.lucide) {
      window.lucide.createIcons();
    }
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
      indicator.remove();
    }
  }

  // Render clickable suggestion chips above message input
  function renderSuggestionChips(suggestions) {
    suggestionsBox.innerHTML = '';
    suggestions.forEach(item => {
      const chip = document.createElement('button');
      chip.classList.add('suggest-chip');
      chip.innerText = item.question;
      chip.addEventListener('click', () => {
        handleUserQuery(item.question);
      });
      suggestionsBox.appendChild(chip);
    });
  }

  // Submit query handling
  async function handleUserQuery(queryText) {
    if (!queryText.trim()) return;

    // Render User bubble
    appendMessage('user', queryText);
    messageInput.value = '';

    // Show Typing Indicator
    showTypingIndicator();

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message: queryText })
      });

      if (!response.ok) {
        throw new Error('Server error');
      }

      const data = await response.json();
      
      // Delay response slightly for natural feel (500ms)
      setTimeout(() => {
        removeTypingIndicator();
        const hasSuggestions = data.suggestions && data.suggestions.length > 0;
        appendMessage('bot', data.answer, hasSuggestions, data.suggestions);
      }, 500);

    } catch (error) {
      setTimeout(() => {
        removeTypingIndicator();
        appendMessage('bot', 'Sorry, I encountered an issue connecting to the engine. Please try again later.');
      }, 500);
      console.error('API Error:', error);
    }
  }

  // Form submit listener
  chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const query = messageInput.value.trim();
    handleUserQuery(query);
  });

  // Clear Chat history
  clearChatBtn.addEventListener('click', () => {
    chatMessages.innerHTML = `
      <div class="message bot-message fade-in">
        <div class="msg-avatar">
          <i data-lucide="bot"></i>
        </div>
        <div class="msg-bubble">
          <p>Conversation cleared. How can I help you today?</p>
          <div class="time-stamp">Just now</div>
        </div>
      </div>
    `;
    suggestionsBox.innerHTML = '';
    if (window.lucide) {
      window.lucide.createIcons();
    }
  });

  // 3. Knowledge Base FAQ rendering & accordion
  async function loadFAQDatabase() {
    try {
      const response = await fetch('/api/faqs');
      if (!response.ok) throw new Error('Failed to load FAQs');
      allFAQs = await response.json();
      renderFAQList(allFAQs);
      
      // Load initial suggestions based on the database
      const initialSuggestions = allFAQs.slice(0, 3);
      renderSuggestionChips(initialSuggestions);
    } catch (err) {
      console.error('Error fetching FAQs:', err);
      faqList.innerHTML = `<p class="error-text">Failed to load FAQs. Please refresh.</p>`;
    }
  }

  function renderFAQList(faqs) {
    faqList.innerHTML = '';
    if (faqs.length === 0) {
      faqList.innerHTML = `<p class="empty-text">No FAQs found matching this category.</p>`;
      return;
    }

    faqs.forEach(faq => {
      const card = document.createElement('div');
      card.classList.add('faq-card');
      card.setAttribute('data-id', faq.id);

      const catLower = faq.category.toLowerCase();

      card.innerHTML = `
        <button class="faq-question-btn">
          <span>${faq.question}</span>
          <i data-lucide="chevron-down"></i>
        </button>
        <div class="faq-answer-pane">
          <div class="faq-answer-content">
            <p>${faq.answer}</p>
            <span class="cat-badge ${catLower}">${faq.category}</span>
            <div style="margin-top: 10px; display: flex; justify-content: flex-end;">
              <button class="suggest-chip ask-btn" style="padding: 4px 10px; font-size: 0.75rem;">Ask Chatbot &rarr;</button>
            </div>
          </div>
        </div>
      `;

      // Accordion action
      const btn = card.querySelector('.faq-question-btn');
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const isOpen = card.classList.contains('open');
        
        // Collapse all other open FAQ cards
        document.querySelectorAll('.faq-card.open').forEach(openCard => {
          if (openCard !== card) {
            openCard.classList.remove('open');
          }
        });

        // Toggle current card
        card.classList.toggle('open');
      });

      // Quick ask chatbot action
      const askBtn = card.querySelector('.ask-btn');
      askBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        handleUserQuery(faq.question);
      });

      faqList.appendChild(card);
    });

    if (window.lucide) {
      window.lucide.createIcons();
    }
  }

  // 4. Filtering FAQs by Category tab
  categoryTabs.addEventListener('click', (e) => {
    const tab = e.target.closest('.cat-tab');
    if (!tab) return;

    // Toggle active state
    document.querySelectorAll('.cat-tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');

    const selectedCategory = tab.getAttribute('data-category');
    if (selectedCategory === 'all') {
      renderFAQList(allFAQs);
    } else {
      const filtered = allFAQs.filter(faq => faq.category === selectedCategory);
      renderFAQList(filtered);
    }
  });

  // Initial Load
  loadFAQDatabase();
});
