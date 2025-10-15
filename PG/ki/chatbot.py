"""
Core chatbot logic for the TalentScout Hiring Assistant.
Handles conversation flow, state management, and LLM interactions.
"""

import os
import re
from typing import Dict, List, Optional
import google.generativeai as genai
from dotenv import load_dotenv
from system_prompts import (
    SYSTEM_PROMPT,
    QUESTION_GENERATION_PROMPT,
    FAREWELL_PROMPT,
    VALIDATION_PROMPTS,
    OFF_TOPIC_REDIRECT,
    CLARIFICATION_PROMPT
)

# Load environment variables
load_dotenv()


class HiringAssistant:
    """Main chatbot class for handling candidate interviews"""
    
    def __init__(self, model: str = "gemini-2.5-pro"):
        """
        Initialize the hiring assistant.
        
        Args:
            model: OpenAI model to use (gpt-3.5-turbo or gpt-4)
        """
        # Configure Gemini; key sourced from env GEMINI_API_KEY
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        self.client = genai.GenerativeModel(model)
        self.model = model
        self.conversation_history = []
        self.candidate_data = {}
        self.current_stage = 'greeting'
        
        # Define conversation stages
        self.stages = [
            'greeting', 'name', 'email', 'phone',
            'experience', 'position', 'location',
            'techstack', 'questions', 'complete'
        ]
        
        # Stage-specific prompts
        self.stage_prompts = {
            'name': "Great! What's your full name?",
            'email': "Thanks! What's your email address?",
            'phone': "And your phone number? (You can include country code)",
            'experience': "How many years of professional experience do you have? (If you're a fresher, just say 0 or 'fresher')",
            'position': "What position or role are you interested in?",
            'location': "Where are you currently located? (City, State/Country)",
            'techstack': """Now let's talk about your technical skills! 

What's your tech stack? Please list:
- Programming languages (e.g., Python, JavaScript, Java)
- Frameworks (e.g., React, Django, Spring)
- Databases (e.g., MySQL, MongoDB, PostgreSQL)
- Tools (e.g., Docker, Git, AWS)

You can list them separated by commas."""
        }
        
        # Initialize system prompt
        self.conversation_history.append({
            "role": "system",
            "content": SYSTEM_PROMPT
        })
        # Track completed fields to avoid repetition
        self.completed_fields = set()
    
    def start_conversation(self) -> str:
        """
        Start the conversation with a greeting.
        
        Returns:
            Welcome message
        """
        greeting = """Hello! 👋 I'm TalentScout's AI Hiring Assistant.

I'm here to help us get to know you better and understand your technical expertise. This initial screening will take about 10-15 minutes.

Here's what we'll cover:
- Your background and experience  
- Your technical skills  
- A few technical questions based on your expertise

Everything you share is confidential and will only be used for recruitment purposes.

Ready to begin? Please tell me your full name. 😊"""
        
        self.conversation_history.append({
            "role": "assistant",
            "content": greeting
        })
        
        return greeting
    
    def process_message(self, user_message: str) -> str:
        """
        Process user message and generate response.
        
        Args:
            user_message: Message from the user
            
        Returns:
            Assistant's response
        """
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Route to appropriate handler based on stage
        if self.current_stage == 'greeting':
            response = self._handle_greeting(user_message)
        elif self.current_stage in ['name', 'email', 'phone', 'experience', 'position', 'location']:
            response = self._handle_info_collection(user_message)
        elif self.current_stage == 'techstack':
            response = self._handle_techstack(user_message)
        elif self.current_stage == 'questions':
            response = self._handle_technical_questions(user_message)
        elif self.current_stage == 'complete':
            response = self._handle_completion(user_message)
        else:
            # Politely redirect off-topic inputs back to the process
            next_q = self._next_uncollected_field_prompt()
            response = OFF_TOPIC_REDIRECT.format(next_question=next_q) if next_q else "Let's proceed."
        
        # Add response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": response
        })
        
        return response
    
    def _handle_greeting(self, message: str) -> str:
        """Handle initial greeting"""
        self.current_stage = 'name'
        return self.stage_prompts['name']
    
    def _handle_info_collection(self, message: str) -> str:
        """Handle collection of basic information"""
        # Validate input based on current stage
        if not self._validate_input(message):
            # Ask for clarification or redirect politely
            if self.current_stage in VALIDATION_PROMPTS:
                return VALIDATION_PROMPTS[self.current_stage]
            return CLARIFICATION_PROMPT.format(field_name=self.current_stage)
        
        # Store the data
        self.candidate_data[self.current_stage] = message.strip()
        self.completed_fields.add(self.current_stage)
        
        # Move to next stage
        current_index = self.stages.index(self.current_stage)
        next_stage = self.stages[current_index + 1]
        self.current_stage = next_stage
        
        # Return next question
        if next_stage in self.stage_prompts:
            # Personalize using prior data when possible
            if next_stage == 'email' and 'name' in self.candidate_data:
                return f"Thanks, {self.candidate_data['name']}. {self.stage_prompts[next_stage]}"
            return self.stage_prompts[next_stage]
        
        return "Thank you!"
    
    def _validate_input(self, message: str) -> bool:
        """Validate user input based on current stage"""
        if self.current_stage == 'email':
            # Simple email validation
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            return bool(re.match(email_pattern, message.strip()))
        
        elif self.current_stage == 'phone':
            # Check if message contains digits
            return any(char.isdigit() for char in message)
        
        elif self.current_stage == 'experience':
            # Check if it's a number or "fresher"
            return message.strip().lower() in ['fresher', 'fresh graduate', '0'] or \
                   any(char.isdigit() for char in message)
        
        elif self.current_stage == 'name':
            # Expect full name: at least two words
            name = message.strip()
            return len(name) >= 3 and (" " in name)
        
        # Default: accept any non-empty input
        return len(message.strip()) > 0
    
    def _handle_techstack(self, message: str) -> str:
        """Handle tech stack declaration and generate questions"""
        self.candidate_data['techstack'] = message.strip()
        
        # Generate technical questions
        questions = self._generate_questions(message)
        self.candidate_data['questions'] = questions
        self.candidate_data['answers'] = []
        self.candidate_data['current_question'] = 0
        
        self.current_stage = 'questions'
        
        response = (
            f"Great. Based on your tech stack, I'd like to ask a few technical questions to understand your expertise.\n\n"
            f"We'll go through {len(questions)} questions. Take your time with each answer.\n\n"
            f"Question 1: {questions[0]}"
        )
        
        return response
    
    def _generate_questions(self, tech_stack: str) -> List[str]:
        """
        Generate technical questions based on tech stack using LLM.
        
        Args:
            tech_stack: Candidate's technical skills
            
        Returns:
            List of technical questions
        """
        prompt = QUESTION_GENERATION_PROMPT.format(
            num_questions=5,
            tech_stack=tech_stack
        )
        
        try:
        response = self.client.generate_content(
            [
                {"role": "user", "parts": [{"text": "You are an expert technical interviewer."}]},
                {"role": "user", "parts": [{"text": prompt}]}
            ],
            generation_config={
                "temperature": 0.7,
                "max_output_tokens": 800
            }
        )
        content = response.text
            questions = self._parse_questions(content, tech_stack)
            
            # Ensure 3–5 questions minimum
            if len(questions) < 3:
                questions.extend(self._get_default_questions(tech_stack))
            return questions[:5]
            
        except Exception as e:
            print(f"Error generating questions: {e}")
            # Fallback to default questions
            return self._get_default_questions(tech_stack)
    
    def _parse_questions(self, content: str, tech_stack: str) -> List[str]:
        """Parse questions from LLM response"""
        # Try to extract numbered questions
        questions = []
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            # Look for numbered questions (1., 1), Question 1:, etc.)
            if re.match(r'^\d+[\.\):]', line) or line.startswith('Question'):
                # Remove the number and clean up
                question = re.sub(r'^\d+[\.\):\s]+', '', line)
                question = re.sub(r'^Question\s+\d+[\:\s]+', '', question, flags=re.IGNORECASE)
                if question and len(question) > 10:
                    questions.append(question.strip())
        
        # If parsing failed, try splitting by double newlines
        if not questions:
            questions = [q.strip() for q in content.split('\n\n') if len(q.strip()) > 10]
        
        # Ensure we have at least 3 questions
        if len(questions) < 3:
            questions.extend(self._get_default_questions(tech_stack))
        
        return questions[:4]  # Return max 4 questions
    
    def _get_default_questions(self, tech_stack: str) -> List[str]:
        """Get default questions based on common technologies"""
        tech_lower = tech_stack.lower()
        questions = []
        
        # Python questions
        if 'python' in tech_lower:
            questions.extend([
                "Can you explain the difference between a list and a tuple in Python? When would you use each?",
                "How do you handle exceptions in Python? Can you walk me through a try-except block?",
                "What are Python decorators and have you used them in your projects?"
            ])
        
        # JavaScript questions
        if 'javascript' in tech_lower or 'js' in tech_lower:
            questions.extend([
                "What's the difference between 'let', 'var', and 'const' in JavaScript?",
                "Can you explain what a closure is and provide a practical example?",
                "What is the event loop in JavaScript and why is it important?"
            ])
        
        # React questions
        if 'react' in tech_lower:
            questions.extend([
                "What are React hooks? Which ones have you used most frequently?",
                "Can you explain the concept of virtual DOM in React?",
                "What's the difference between state and props in React?"
            ])
        
        # Backend framework questions
        if any(fw in tech_lower for fw in ['django', 'flask', 'express', 'spring']):
            questions.extend([
                "Can you explain the MVC (or MVT) architecture pattern?",
                "How do you handle authentication and authorization in your applications?",
                "What's your approach to API design? REST vs GraphQL?"
            ])
        
        # Database questions
        if any(db in tech_lower for db in ['sql', 'mysql', 'postgresql', 'mongodb', 'database']):
            questions.extend([
                "What's the difference between INNER JOIN and LEFT JOIN in SQL?",
                "How do you optimize database queries for better performance?",
                "Can you explain database indexing and when you'd use it?"
            ])
        
        # General questions if no specific tech matched
        if not questions:
            questions = [
                "Can you describe a challenging technical problem you've solved recently and your approach?",
                "How do you ensure your code is maintainable and follows best practices?",
                "What's your process for debugging complex issues?",
                "How do you stay updated with new technologies and best practices in your field?"
            ]
        
        return questions[:4]
    
    def _handle_technical_questions(self, message: str) -> str:
        """Handle technical Q&A"""
        # Store the answer
        self.candidate_data['answers'].append(message.strip())
        
        current_q = self.candidate_data['current_question']
        total_q = len(self.candidate_data['questions'])
        
        # Check if more questions remain
        if current_q < total_q:
            self.candidate_data['current_question'] += 1
            next_question = self.candidate_data['questions'][current_q]
            
            return f"""Great answer! Thank you for sharing that. 👍

**Question {current_q + 2}:** {next_question}"""
        else:
            # All questions answered
            self.current_stage = 'complete'
            return self._generate_completion_message()
    
    def _generate_completion_message(self) -> str:
        """Generate interview completion message"""
        name = self.candidate_data.get('name', 'there')
        summary_lines = [
            f"Name: {self.candidate_data.get('name', 'N/A')}",
            f"Email: {self.candidate_data.get('email', 'N/A')}",
            f"Phone: {self.candidate_data.get('phone', 'N/A')}",
            f"Experience: {self.candidate_data.get('experience', 'N/A')}",
            f"Desired Position: {self.candidate_data.get('position', 'N/A')}",
            f"Location: {self.candidate_data.get('location', 'N/A')}",
            f"Tech Stack: {self.candidate_data.get('techstack', 'N/A')}",
            f"Technical Questions Answered: {len(self.candidate_data.get('answers', []))}",
        ]

        return (
            f"Thank you, {name}. We have completed the initial screening.\n\n"
            f"Summary:\n- " + "\n- ".join(summary_lines) + "\n\n"
            "Next steps:\n"
            "- Our recruitment team will review your details and responses.\n"
            "- You will hear from us within 3–5 business days.\n\n"
            "If you have anything to add, let me know; otherwise, you may type 'bye' to end."
        )
    
    def _handle_completion(self, message: str) -> str:
        """Handle post-completion messages"""
        # Use LLM to generate contextual response
        try:
            # Build simple Gemini contents from stored conversation
            contents = []
            for m in self.conversation_history:
                contents.append({
                    "role": "user" if m.get("role") == "user" else "model",
                    "parts": [{"text": m.get("content", "")}]
                })
            contents.append({
                "role": "user",
                "parts": [{"text": f"The candidate said: '{message}'. Provide a brief, friendly response acknowledging their message and wishing them well."}]
            })

            response = self.client.generate_content(
                contents,
                generation_config={
                    "temperature": 0.7,
                    "max_output_tokens": 150
                }
            )
            return response.text
            
        except Exception as e:
            print(f"Error generating completion response: {e}")
            return "Thank you! We appreciate your time. Best of luck with your application! 👋"
    
    def end_conversation(self) -> str:
        """Generate farewell message including a brief summary"""
        name = self.candidate_data.get('name', 'there')
        summary = (
            f"Name: {self.candidate_data.get('name', 'N/A')}, "
            f"Email: {self.candidate_data.get('email', 'N/A')}, "
            f"Experience: {self.candidate_data.get('experience', 'N/A')}, "
            f"Desired Position: {self.candidate_data.get('position', 'N/A')}"
        )
        farewell = FAREWELL_PROMPT
        return f"{farewell}\n\nSummary: {summary}"
    
    def get_conversation_summary(self) -> Dict:
        """Get a summary of the conversation"""
        return {
            'candidate_data': self.candidate_data,
            'current_stage': self.current_stage,
            'total_messages': len(self.conversation_history),
            'questions_asked': len(self.candidate_data.get('questions', [])),
            'answers_provided': len(self.candidate_data.get('answers', []))
        }

    def _next_uncollected_field_prompt(self) -> str:
        """Return the next prompt for any uncollected field to guide the user back on-topic."""
        for stage in ['name', 'email', 'phone', 'experience', 'position', 'location', 'techstack']:
            if stage not in self.candidate_data:
                return self.stage_prompts.get(stage, stage)
        if self.current_stage == 'questions' and self.candidate_data.get('current_question', 0) < len(self.candidate_data.get('questions', [])):
            idx = self.candidate_data['current_question']
            return f"Question {idx + 1}: {self.candidate_data['questions'][idx]}"
        return ""