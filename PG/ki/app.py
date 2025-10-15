"""
Main Streamlit application for TalentScout Hiring Assistant.
Run with: streamlit run src/app.py
"""

import streamlit as st
import os
import sys
from datetime import datetime

# Add parent directory to path to import from src
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from chatbot import HiringAssistant
from data_handler import DataHandler

# Page configuration - MUST be first Streamlit command
st.set_page_config(
    page_title="TalentScout AI - Hiring Assistant",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful UI
st.markdown("""
<style>
    /* Main app background with gradient */
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Chat message styling */
    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 18px 24px;
        border-radius: 20px 20px 5px 20px;
        margin: 12px 0;
        margin-left: auto;
        max-width: 75%;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        font-size: 16px;
        line-height: 1.6;
        animation: slideInRight 0.3s ease;
    }
    
    .assistant-message {
        background: white;
        color: #2d3748;
        padding: 18px 24px;
        border-radius: 20px 20px 20px 5px;
        margin: 12px 0;
        margin-right: auto;
        max-width: 75%;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        border-left: 4px solid #667eea;
        font-size: 16px;
        line-height: 1.6;
        animation: slideInLeft 0.3s ease;
    }
    
    @keyframes slideInRight {
        from {
            opacity: 0;
            transform: translateX(30px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    @keyframes slideInLeft {
        from {
            opacity: 0;
            transform: translateX(-30px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    /* Header styling */
    .main-header {
        background: white;
        padding: 30px;
        border-radius: 20px;
        text-align: center;
        margin-bottom: 30px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
        animation: fadeIn 0.5s ease;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .main-header h1 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 0;
        font-size: 3em;
        font-weight: 900;
        letter-spacing: -1px;
    }
    
    .main-header p {
        color: #718096;
        margin: 15px 0 0 0;
        font-size: 1.2em;
        font-weight: 500;
    }
    
    /* Input box styling */
    .stTextInput > div > div > input {
        border-radius: 25px;
        border: 3px solid #667eea;
        padding: 18px 24px;
        font-size: 16px;
        background: white;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #764ba2;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 25px;
        padding: 16px 40px;
        font-weight: 700;
        font-size: 16px;
        border: none;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        transition: all 0.3s ease;
        width: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 25px rgba(102, 126, 234, 0.6);
    }
    
    .stButton > button:active {
        transform: translateY(0);
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.98);
        backdrop-filter: blur(10px);
    }
    
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        padding: 10px;
    }
    
    /* Progress indicators */
    .progress-item {
        background: #f7fafc;
        padding: 12px 16px;
        border-radius: 10px;
        margin: 8px 0;
        border-left: 4px solid #48bb78;
        font-size: 14px;
        animation: fadeIn 0.3s ease;
    }
    
    .progress-item-pending {
        background: #f7fafc;
        padding: 12px 16px;
        border-radius: 10px;
        margin: 8px 0;
        border-left: 4px solid #cbd5e0;
        color: #a0aec0;
        font-size: 14px;
    }
    
    /* Info boxes */
    .info-box {
        background: rgba(255, 255, 255, 0.95);
        padding: 20px;
        border-radius: 15px;
        margin: 20px 0;
        border-left: 5px solid #667eea;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
    }
    
    /* Chat container */
    .chat-container {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 20px;
        padding: 25px;
        margin: 20px 0;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(10px);
        min-height: 500px;
        max-height: 600px;
        overflow-y: auto;
    }
    
    /* Scrollbar styling */
    .chat-container::-webkit-scrollbar {
        width: 8px;
    }
    
    .chat-container::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 10px;
    }
    
    .chat-container::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
    }
    
    /* Typing indicator */
    .typing-indicator {
        display: flex;
        gap: 6px;
        padding: 15px;
        align-items: center;
    }
    
    .typing-dot {
        width: 10px;
        height: 10px;
        background: #667eea;
        border-radius: 50%;
        animation: typing 1.4s infinite ease-in-out;
    }
    
    .typing-dot:nth-child(2) {
        animation-delay: 0.2s;
    }
    
    .typing-dot:nth-child(3) {
        animation-delay: 0.4s;
    }
    
    @keyframes typing {
        0%, 60%, 100% {
            transform: translateY(0);
        }
        30% {
            transform: translateY(-15px);
        }
    }
    
    /* Mobile responsiveness */
    @media (max-width: 768px) {
        .main-header h1 {
            font-size: 2em;
        }
        
        .user-message, .assistant-message {
            max-width: 90%;
            font-size: 14px;
            padding: 14px 18px;
        }
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize all session state variables"""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = HiringAssistant()
    if 'conversation_started' not in st.session_state:
        st.session_state.conversation_started = False
    if 'data_handler' not in st.session_state:
        st.session_state.data_handler = DataHandler()
    if 'conversation_ended' not in st.session_state:
        st.session_state.conversation_ended = False


def display_message(message, role):
    """Display a chat message with appropriate styling"""
    if role == "user":
        st.markdown(f'''
        <div style="display: flex; justify-content: flex-end;">
            <div class="user-message">
                <strong>👤 You</strong><br/>
                {message}
            </div>
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f'''
        <div style="display: flex; justify-content: flex-start;">
            <div class="assistant-message">
                <strong>🤖 TalentScout AI</strong><br/>
                {message}
            </div>
        </div>
        ''', unsafe_allow_html=True)


def display_progress_sidebar():
    """Display interview progress in sidebar"""
    st.sidebar.markdown("### 📊 Interview Progress")
    
    if st.session_state.chatbot.candidate_data:
        data = st.session_state.chatbot.candidate_data
        stages = ['name', 'email', 'phone', 'experience', 'position', 'location', 'techstack']
        
        st.sidebar.markdown("#### Collected Information")
        
        for stage in stages:
            if stage in data:
                label = stage.replace('_', ' ').title()
                st.sidebar.markdown(f'<div class="progress-item">✅ {label}</div>', unsafe_allow_html=True)
            else:
                label = stage.replace('_', ' ').title()
                st.sidebar.markdown(f'<div class="progress-item-pending">⏳ {label}</div>', unsafe_allow_html=True)
        
        # Technical questions progress
        if 'questions' in data:
            answered = len(data.get('answers', []))
            total = len(data['questions'])
            st.sidebar.markdown("#### 💡 Technical Assessment")
            st.sidebar.progress(answered / total if total > 0 else 0)
            st.sidebar.markdown(f"**Questions Answered:** {answered} / {total}")
    
    st.sidebar.markdown("---")
    
    # Tips section
    st.sidebar.markdown("### 💡 Tips")
    st.sidebar.info("💬 Type **'bye'** or **'exit'** to end the conversation")
    st.sidebar.info("🔄 Use the button below to start fresh")
    
    # Reset button
    if st.sidebar.button("🔄 Start New Interview", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chatbot = HiringAssistant()
        st.session_state.conversation_started = False
        st.session_state.conversation_ended = False
        st.rerun()


def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🎯 TalentScout AI</h1>
        <p>Your Intelligent Hiring Assistant</p>
        <p style="font-size: 0.9em; color: #a0aec0; margin-top: 10px;">
            Powered by Advanced AI • Secure • Confidential
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Start conversation if not already started
    if not st.session_state.conversation_started:
        welcome_message = st.session_state.chatbot.start_conversation()
        st.session_state.messages.append({"role": "assistant", "content": welcome_message})
        st.session_state.conversation_started = True
    
    # Chat container
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    
    # Display chat history
    for message in st.session_state.messages:
        display_message(message["content"], message["role"])
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Input area
    if not st.session_state.conversation_ended:
        st.markdown("<br>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([5, 1])
        
        with col1:
            user_input = st.text_input(
                "Your message:",
                key="user_input",
                placeholder="Type your message here...",
                label_visibility="collapsed"
            )
        
        with col2:
            send_button = st.button("Send 📤", use_container_width=True)
        
        # Process user input
        if (send_button or user_input) and user_input and user_input.strip():
            # Add user message
            st.session_state.messages.append({"role": "user", "content": user_input})
            
            # Check for exit keywords
            exit_keywords = ['bye', 'exit', 'quit', 'goodbye', 'end', 'stop']
            if any(keyword in user_input.lower() for keyword in exit_keywords):
                farewell = st.session_state.chatbot.end_conversation()
                st.session_state.messages.append({"role": "assistant", "content": farewell})
                
                # Save candidate data
                if st.session_state.chatbot.candidate_data:
                    filename = st.session_state.data_handler.save_candidate(
                        st.session_state.chatbot.candidate_data
                    )
                    st.sidebar.success(f"✅ Interview saved: {filename}")
                
                st.session_state.conversation_ended = True
            else:
                # Get bot response
                try:
                    response = st.session_state.chatbot.process_message(user_input)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    
                    # Save data if interview is complete
                    if st.session_state.chatbot.current_stage == 'complete':
                        filename = st.session_state.data_handler.save_candidate(
                            st.session_state.chatbot.candidate_data
                        )
                        st.sidebar.success(f"✅ Interview saved: {filename}")
                
                except Exception as e:
                    error_message = "I apologize, but I encountered an error. Please try again or rephrase your message."
                    st.session_state.messages.append({"role": "assistant", "content": error_message})
                    st.error(f"Error: {str(e)}")
            
            # Clear input and rerun
            st.rerun()
    
    else:
        st.info("💬 Conversation ended. Click 'Start New Interview' in the sidebar to begin again.")
    
    # Display sidebar progress
    display_progress_sidebar()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: white; padding: 20px;">
        <p style="margin: 0; font-size: 14px;">
            🔒 All information is confidential and GDPR compliant<br/>
            Built with ❤️ using Streamlit & OpenAI
        </p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()