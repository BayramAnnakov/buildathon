"""
Enhanced UI Components for Inbox Triage Assistant
Includes skeleton loaders, glassmorphism effects, and animations
"""

import streamlit as st
import time
from typing import Optional

def show_skeleton_loader(num_cards: int = 3):
    """Display skeleton loading cards with animation"""
    skeleton_css = """
    <style>
    @keyframes shimmer {
        0% { background-position: -1000px 0; }
        100% { background-position: 1000px 0; }
    }
    
    .skeleton-container {
        margin: 1rem 0;
    }
    
    .skeleton-card {
        background: linear-gradient(135deg, #f0f0f0 0%, #f8f8f8 100%);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        animation: fadeIn 0.5s ease-out;
    }
    
    .skeleton-line {
        height: 16px;
        background: linear-gradient(90deg, #e0e0e0 0px, #f0f0f0 40px, #e0e0e0 80px);
        background-size: 1000px 100%;
        animation: shimmer 2s infinite linear;
        border-radius: 4px;
        margin-bottom: 12px;
    }
    
    .skeleton-line.short {
        width: 60%;
    }
    
    .skeleton-line.medium {
        width: 80%;
    }
    
    .skeleton-circle {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        background: linear-gradient(90deg, #e0e0e0 0px, #f0f0f0 40px, #e0e0e0 80px);
        background-size: 1000px 100%;
        animation: shimmer 2s infinite linear;
        display: inline-block;
        margin-right: 1rem;
    }
    </style>
    """
    
    skeleton_html = skeleton_css + '<div class="skeleton-container">'
    
    for i in range(num_cards):
        skeleton_html += f"""
        <div class="skeleton-card">
            <div style="display: flex; align-items: center; margin-bottom: 1rem;">
                <div class="skeleton-circle"></div>
                <div style="flex: 1;">
                    <div class="skeleton-line short"></div>
                    <div class="skeleton-line medium"></div>
                </div>
            </div>
            <div class="skeleton-line"></div>
            <div class="skeleton-line"></div>
            <div class="skeleton-line short"></div>
        </div>
        """
    
    skeleton_html += '</div>'
    return skeleton_html

def glassmorphism_card(title: str, content: str, emoji: str = "📧", priority: str = "medium"):
    """Create a glassmorphism-styled card"""
    
    priority_colors = {
        'high': 'rgba(255, 59, 48, 0.8)',
        'medium': 'rgba(255, 149, 0, 0.8)',
        'low': 'rgba(52, 199, 89, 0.8)'
    }
    
    border_color = priority_colors.get(priority, 'rgba(255, 255, 255, 0.2)')
    
    return f"""
    <div style="
        background: rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 2px solid {border_color};
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
        transition: all 0.3s ease;
    ">
        <h3 style="margin: 0 0 1rem 0; display: flex; align-items: center;">
            <span style="font-size: 1.5rem; margin-right: 0.5rem;">{emoji}</span>
            {title}
        </h3>
        <p style="margin: 0; opacity: 0.9;">{content}</p>
    </div>
    """

def success_animation():
    """Display success animation with confetti effect"""
    return """
    <style>
    @keyframes confetti-fall {
        0% { transform: translateY(-100vh) rotate(0deg); opacity: 1; }
        100% { transform: translateY(100vh) rotate(720deg); opacity: 0; }
    }
    
    .confetti {
        position: fixed;
        width: 10px;
        height: 10px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        animation: confetti-fall 3s linear;
        z-index: 9999;
    }
    
    .success-message {
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        color: white;
        padding: 2rem;
        border-radius: 16px;
        text-align: center;
        font-size: 1.5rem;
        font-weight: bold;
        animation: slideInUp 0.5s ease-out;
        box-shadow: 0 10px 40px rgba(76, 175, 80, 0.3);
    }
    
    @keyframes slideInUp {
        from {
            opacity: 0;
            transform: translateY(30px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    </style>
    
    <div class="success-message">
        🎉 Processing Complete! Your inbox is organized.
    </div>
    
    <script>
    // Create confetti
    for (let i = 0; i < 50; i++) {
        setTimeout(() => {
            const confetti = document.createElement('div');
            confetti.className = 'confetti';
            confetti.style.left = Math.random() * 100 + '%';
            confetti.style.background = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8'][Math.floor(Math.random() * 5)];
            document.body.appendChild(confetti);
            setTimeout(() => confetti.remove(), 3000);
        }, i * 50);
    }
    </script>
    """

def create_progress_indicator(current: int, total: int, message: str = "Processing..."):
    """Create an enhanced progress indicator with message"""
    percentage = (current / total) * 100 if total > 0 else 0
    
    return f"""
    <div style="
        background: rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    ">
        <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
            <span style="font-weight: bold;">{message}</span>
            <span style="opacity: 0.8;">{current}/{total} ({percentage:.1f}%)</span>
        </div>
        <div style="
            background: rgba(255, 255, 255, 0.2);
            border-radius: 8px;
            height: 8px;
            overflow: hidden;
        ">
            <div style="
                background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
                height: 100%;
                width: {percentage}%;
                transition: width 0.3s ease;
                box-shadow: 0 0 10px rgba(102, 126, 234, 0.5);
            "></div>
        </div>
    </div>
    """

def create_onboarding_wizard():
    """Create an onboarding wizard for new users"""
    if 'onboarding_step' not in st.session_state:
        st.session_state.onboarding_step = 1
    
    steps = [
        {
            'title': '🔐 Connect Your Gmail',
            'description': 'Securely connect your Gmail account using OAuth2',
            'action': 'Connect Gmail'
        },
        {
            'title': '⚙️ Choose Settings',
            'description': 'Select how many emails to process and cluster settings',
            'action': 'Configure'
        },
        {
            'title': '🚀 Start Processing',
            'description': 'Begin AI-powered email clustering',
            'action': 'Process'
        }
    ]
    
    current_step = st.session_state.onboarding_step
    
    # Step indicator
    st.markdown(f"""
    <div style="display: flex; justify-content: space-between; margin-bottom: 2rem;">
        {' '.join([f'''
        <div style="
            flex: 1;
            text-align: center;
            padding: 1rem;
            background: {'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' if i+1 <= current_step else 'rgba(255, 255, 255, 0.1)'};
            color: {'white' if i+1 <= current_step else '#666'};
            border-radius: 8px;
            margin: 0 0.25rem;
            font-weight: bold;
        ">
            Step {i+1}
        </div>
        ''' for i in range(len(steps))])}
    </div>
    """, unsafe_allow_html=True)
    
    # Current step content
    if current_step <= len(steps):
        step = steps[current_step - 1]
        st.markdown(glassmorphism_card(
            step['title'],
            step['description'],
            priority='high' if current_step == 1 else 'medium'
        ), unsafe_allow_html=True)
        
        return step['action']
    
    return None

def mobile_responsive_css():
    """CSS for mobile responsiveness"""
    return """
    <style>
    /* Mobile devices */
    @media only screen and (max-width: 768px) {
        .stSidebar {
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            top: auto;
            height: auto;
            transform: translateY(calc(100% - 60px));
            transition: transform 0.3s ease;
            z-index: 999;
            background: linear-gradient(180deg, rgba(255,255,255,0.95) 0%, rgba(255,255,255,1) 100%);
            box-shadow: 0 -4px 20px rgba(0,0,0,0.1);
        }
        
        .stSidebar.expanded {
            transform: translateY(0);
        }
        
        .main-container {
            padding-bottom: 80px;
        }
        
        .cluster-card {
            margin: 0.5rem;
            padding: 1rem;
        }
        
        /* Touch-friendly buttons */
        .stButton > button {
            min-height: 44px;
            min-width: 44px;
            font-size: 16px;
        }
        
        /* Larger touch targets */
        input, select, textarea {
            min-height: 44px;
            font-size: 16px;
        }
    }
    
    /* Tablet devices */
    @media only screen and (min-width: 768px) and (max-width: 1024px) {
        .stSidebar {
            width: 250px;
        }
        
        .main-container {
            margin-left: 250px;
        }
    }
    
    /* Desktop */
    @media only screen and (min-width: 1024px) {
        .stSidebar {
            width: 300px;
        }
        
        .main-container {
            margin-left: 300px;
            max-width: 1400px;
            margin-right: auto;
        }
    }
    </style>
    """

def keyboard_shortcuts_js():
    """JavaScript for keyboard shortcuts"""
    return """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        let currentCluster = 0;
        const clusters = document.querySelectorAll('[data-cluster]');
        
        document.addEventListener('keydown', function(e) {
            // Don't trigger if user is typing in input
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
                return;
            }
            
            switch(e.key.toLowerCase()) {
                case 'j':
                    // Next cluster
                    e.preventDefault();
                    currentCluster = Math.min(currentCluster + 1, clusters.length - 1);
                    if (clusters[currentCluster]) {
                        clusters[currentCluster].scrollIntoView({ behavior: 'smooth' });
                        clusters[currentCluster].focus();
                    }
                    break;
                    
                case 'k':
                    // Previous cluster
                    e.preventDefault();
                    currentCluster = Math.max(currentCluster - 1, 0);
                    if (clusters[currentCluster]) {
                        clusters[currentCluster].scrollIntoView({ behavior: 'smooth' });
                        clusters[currentCluster].focus();
                    }
                    break;
                    
                case 'a':
                    // Archive current cluster
                    e.preventDefault();
                    const archiveBtn = clusters[currentCluster]?.querySelector('.archive-button');
                    if (archiveBtn) {
                        archiveBtn.click();
                    }
                    break;
                    
                case '?':
                    // Show help
                    e.preventDefault();
                    alert('Keyboard Shortcuts:\\n' +
                          'j - Next cluster\\n' +
                          'k - Previous cluster\\n' +
                          'a - Archive current cluster\\n' +
                          'r - Refresh (Ctrl+R)\\n' +
                          '? - Show this help');
                    break;
            }
        });
        
        // Add focus indicators
        clusters.forEach((cluster, index) => {
            cluster.setAttribute('tabindex', '0');
            cluster.setAttribute('data-cluster', index);
            cluster.setAttribute('aria-label', `Email cluster ${index + 1}`);
            
            cluster.addEventListener('focus', function() {
                currentCluster = index;
                this.style.outline = '3px solid #667eea';
                this.style.outlineOffset = '2px';
            });
            
            cluster.addEventListener('blur', function() {
                this.style.outline = 'none';
            });
        });
    });
    </script>
    """

def create_aria_labels():
    """Add ARIA labels for accessibility"""
    return """
    <div class="sr-only" aria-live="polite" aria-atomic="true">
        <span id="status-message"></span>
    </div>
    
    <script>
    function announceStatus(message) {
        document.getElementById('status-message').textContent = message;
    }
    </script>
    """