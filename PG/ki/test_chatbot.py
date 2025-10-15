"""
Unit tests for the TalentScout Hiring Assistant chatbot.
Run with: pytest tests/test_chatbot.py -v
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

from chatbot import HiringAssistant


class TestHiringAssistant:
    """Test suite for HiringAssistant class"""
    
    @pytest.fixture
    def chatbot(self):
        """Create a chatbot instance for testing"""
        return HiringAssistant(model="mixtral-8x7b-32768")
    
    def test_initialization(self, chatbot):
        """Test chatbot initializes correctly"""
        assert chatbot.current_stage == 'greeting'
        assert chatbot.candidate_data == {}
        assert len(chatbot.conversation_history) > 0
        assert chatbot.model == "gpt-3.5-turbo"
    
    def test_start_conversation(self, chatbot):
        """Test conversation starts with greeting"""
        greeting = chatbot.start_conversation()
        
        assert isinstance(greeting, str)
        assert len(greeting) > 0
        assert "TalentScout" in greeting or "Hiring Assistant" in greeting
        assert len(chatbot.conversation_history) >= 2  # System + greeting
    
    def test_email_validation_valid(self, chatbot):
        """Test email validation accepts valid emails"""
        chatbot.current_stage = 'email'
        
        assert chatbot._validate_input("test@example.com") == True
        assert chatbot._validate_input("user.name@company.co.uk") == True
        assert chatbot._validate_input("john.doe+tag@domain.com") == True
    
    def test_email_validation_invalid(self, chatbot):
        """Test email validation rejects invalid emails"""
        chatbot.current_stage = 'email'
        
        assert chatbot._validate_input("notanemail") == False
        assert chatbot._validate_input("missing@domain") == False
        assert chatbot._validate_input("@nodomain.com") == False
        assert chatbot._validate_input("spaces in@email.com") == False
    
    def test_phone_validation(self, chatbot):
        """Test phone number validation"""
        chatbot.current_stage = 'phone'
        
        # Should accept any input with digits
        assert chatbot._validate_input("1234567890") == True
        assert chatbot._validate_input("+1-555-0123") == True
        assert chatbot._validate_input("(555) 123-4567") == True
        
        # Should reject inputs without digits
        assert chatbot._validate_input("no numbers here") == False
    
    def test_name_validation(self, chatbot):
        """Test name validation"""
        chatbot.current_stage = 'name'
        
        assert chatbot._validate_input("John Doe") == True
        assert chatbot._validate_input("J") == False  # Too short
        assert chatbot._validate_input("") == False  # Empty
        assert chatbot._validate_input("   ") == False  # Whitespace only
    
    def test_experience_validation(self, chatbot):
        """Test experience validation"""
        chatbot.current_stage = 'experience'
        
        assert chatbot._validate_input("5") == True
        assert chatbot._validate_input("5 years") == True
        assert chatbot._validate_input("fresher") == True
        assert chatbot._validate_input("fresh graduate") == True
        assert chatbot._validate_input("0") == True
    
    def test_stage_progression(self, chatbot):
        """Test conversation moves through stages correctly"""
        chatbot.start_conversation()
        
        # Start at greeting
        assert chatbot.current_stage == 'greeting'
        
        # Move through stages
        chatbot.process_message("Hello")
        assert chatbot.current_stage == 'name'
        
        chatbot.process_message("John Doe")
        assert chatbot.current_stage == 'email'
        assert 'name' in chatbot.candidate_data
        assert chatbot.candidate_data['name'] == "John Doe"
    
    def test_candidate_data_collection(self, chatbot):
        """Test that candidate data is collected properly"""
        chatbot.start_conversation()
        chatbot.current_stage = 'name'
        
        # Collect name
        chatbot.process_message("Jane Smith")
        assert chatbot.candidate_data['name'] == "Jane Smith"
        
        # Collect email
        chatbot.process_message("jane@example.com")
        assert chatbot.candidate_data['email'] == "jane@example.com"
        
        # Collect phone
        chatbot.process_message("+1-555-9876")
        assert chatbot.candidate_data['phone'] == "+1-555-9876"
    
    def test_default_questions_generation(self, chatbot):
        """Test that default questions are generated for common tech stacks"""
        # Python questions
        python_questions = chatbot._get_default_questions("Python, Django")
        assert len(python_questions) > 0
        assert any("python" in q.lower() for q in python_questions)
        
        # JavaScript questions
        js_questions = chatbot._get_default_questions("JavaScript, React, Node.js")
        assert len(js_questions) > 0
        assert any("javascript" in q.lower() or "react" in q.lower() for q in js_questions)
        
        # Generic questions for unknown tech
        generic_questions = chatbot._get_default_questions("SomeUnknownTech")
        assert len(generic_questions) > 0
    
    def test_question_parsing(self, chatbot):
        """Test question parsing from LLM responses"""
        sample_response = """
        1. What is Python's GIL?
        2. Explain Django's ORM
        3. How does React's virtual DOM work?
        """
        
        questions = chatbot._parse_questions(sample_response, "Python, Django, React")
        
        assert len(questions) >= 3
        assert all(isinstance(q, str) for q in questions)
        assert all(len(q) > 10 for q in questions)  # Questions should be substantial
    
    def test_conversation_summary(self, chatbot):
        """Test getting conversation summary"""
        chatbot.start_conversation()
        chatbot.candidate_data = {
            'name': 'Test User',
            'email': 'test@example.com'
        }
        
        summary = chatbot.get_conversation_summary()
        
        assert 'candidate_data' in summary
        assert 'current_stage' in summary
        assert 'total_messages' in summary
        assert summary['candidate_data']['name'] == 'Test User'
    
    def test_end_conversation(self, chatbot):
        """Test conversation ending"""
        farewell = chatbot.end_conversation()
        
        assert isinstance(farewell, str)
        assert len(farewell) > 0
        # Should contain some farewell language
        assert any(word in farewell.lower() for word in ['thank', 'bye', 'contact'])


class TestDataHandler:
    """Test suite for DataHandler class"""
    
    @pytest.fixture
    def data_handler(self, tmp_path):
        """Create a data handler with temporary directory"""
        from utils.data_handler import DataHandler
        return DataHandler(data_dir=str(tmp_path))
    
    def test_initialization(self, data_handler, tmp_path):
        """Test data handler initializes correctly"""
        assert data_handler.data_dir == str(tmp_path)
        assert os.path.exists(data_handler.data_dir)
    
    def test_save_candidate(self, data_handler):
        """Test saving candidate data"""
        test_data = {
            'name': 'John Doe',
            'email': 'john@example.com',
            'phone': '+1-555-0123',
            'experience': '5 years',
            'techstack': 'Python, Django'
        }
        
        filename = data_handler.save_candidate(test_data)
        
        assert filename is not None
        assert filename.endswith('.json')
        assert os.path.exists(os.path.join(data_handler.data_dir, filename))
    
    def test_load_candidate(self, data_handler):
        """Test loading candidate data"""
        # First save some data
        test_data = {
            'name': 'Jane Smith',
            'email': 'jane@example.com'
        }
        filename = data_handler.save_candidate(test_data)
        
        # Then load it back
        loaded_data = data_handler.load_candidate(filename)
        
        assert loaded_data is not None
        assert loaded_data['name'] == 'Jane Smith'
        assert loaded_data['email'] == 'jane@example.com'
        assert 'timestamp' in loaded_data
        assert 'interview_id' in loaded_data
    
    def test_list_candidates(self, data_handler):
        """Test listing all candidates"""
        # Save multiple candidates
        for i in range(3):
            data_handler.save_candidate({
                'name': f'Person {i}',
                'email': f'person{i}@example.com'
            })
        
        candidates = data_handler.list_all_candidates()
        
        assert len(candidates) == 3
        assert all(f.endswith('.json') for f in candidates)
    
    def test_anonymize_data(self, data_handler):
        """Test data anonymization"""
        original_data = {
            'name': 'John Doe',
            'email': 'john.doe@example.com',
            'phone': '+1-555-0123456'
        }
        
        anonymized = data_handler.anonymize_candidate_data(original_data)
        
        # Name should be partially masked
        assert anonymized['name'] != original_data['name']
        assert 'Doe' in anonymized['name'] or 'D' in anonymized['name']
        
        # Email should be masked
        assert '***' in anonymized['email']
        assert '@example.com' in anonymized['email']
        
        # Phone should be masked
        assert '***' in anonymized['phone']
    
    def test_candidate_summary(self, data_handler):
        """Test getting candidate summary"""
        # Save a candidate
        data_handler.save_candidate({'name': 'Test User'})
        
        summary = data_handler.get_candidate_summary()
        
        assert 'total_candidates' in summary
        assert summary['total_candidates'] >= 1
        assert 'data_directory' in summary


class TestPrompts:
    """Test suite for prompt templates"""
    
    def test_system_prompt_exists(self):
        """Test that system prompt is defined"""
        from prompts.system_prompts import SYSTEM_PROMPT
        
        assert isinstance(SYSTEM_PROMPT, str)
        assert len(SYSTEM_PROMPT) > 100
        assert "TalentScout" in SYSTEM_PROMPT or "Hiring" in SYSTEM_PROMPT
    
    def test_validation_prompts_exist(self):
        """Test that validation prompts are defined"""
        from prompts.system_prompts import VALIDATION_PROMPTS
        
        assert isinstance(VALIDATION_PROMPTS, dict)
        assert 'email' in VALIDATION_PROMPTS
        assert 'phone' in VALIDATION_PROMPTS
    
    def test_farewell_prompt_exists(self):
        """Test that farewell prompt is defined"""
        from prompts.system_prompts import FAREWELL_PROMPT
        
        assert isinstance(FAREWELL_PROMPT, str)
        assert len(FAREWELL_PROMPT) > 50


# Integration Tests
class TestIntegration:
    """Integration tests for full conversation flow"""
    
    @pytest.fixture
    def chatbot(self):
        """Create chatbot for integration testing"""
        return HiringAssistant(model="gpt-3.5-turbo")
    
    def test_full_conversation_flow(self, chatbot):
        """Test a complete conversation from start to finish"""
        # Start
        greeting = chatbot.start_conversation()
        assert len(greeting) > 0
        
        # Provide name
        response = chatbot.process_message("John Doe")
        assert 'email' in response.lower() or chatbot.current_stage == 'email'
        
        # Provide email
        response = chatbot.process_message("john@example.com")
        assert 'phone' in response.lower() or chatbot.current_stage == 'phone'
        
        # Provide phone
        response = chatbot.process_message("+1-555-0123")
        assert 'experience' in response.lower() or chatbot.current_stage == 'experience'
        
        # Check data collected so far
        assert chatbot.candidate_data['name'] == "John Doe"
        assert chatbot.candidate_data['email'] == "john@example.com"
        assert chatbot.candidate_data['phone'] == "+1-555-0123"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])