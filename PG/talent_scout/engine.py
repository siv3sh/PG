from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


EXIT_TOKENS = {"bye", "quit", "done", "exit"}


def is_exit(text: str) -> bool:
    return text.strip().lower() in EXIT_TOKENS


def normalize(text: str) -> str:
    return " ".join(text.strip().split())


@dataclass
class ConversationState:
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    years_experience: Optional[str] = None
    desired_positions: Optional[str] = None
    location: Optional[str] = None
    tech_stack_raw: Optional[str] = None
    tech_stack: List[str] = field(default_factory=list)
    completed: bool = False


class TalentScoutEngine:
    """Stateful engine for the TalentScout screening flow."""

    def __init__(self) -> None:
        self.state = ConversationState()

    def _next_prompt_and_field(self) -> Tuple[str, str]:
        s = self.state
        if s.full_name is None:
            return (
                "Hi! I’m TalentScout, your virtual hiring assistant. May I know your full name, please?",
                "full_name",
            )
        if s.email is None:
            return ("Thanks, {}. Could I have your email address, please?".format(s.full_name), "email")
        if s.phone is None:
            return ("Great. What’s the best phone number to reach you?", "phone")
        if s.years_experience is None:
            return ("How many years of professional experience do you have?", "years_experience")
        if s.desired_positions is None:
            return ("What position(s) are you interested in?", "desired_positions")
        if s.location is None:
            return ("What is your current location?", "location")
        if s.tech_stack_raw is None:
            return (
                "Please list your tech stack (languages, frameworks, databases, tools).",
                "tech_stack_raw",
            )
        return ("", "")

    def _parse_tech_stack(self, raw: str) -> List[str]:
        # Split on commas or semicolons; keep short items but normalize.
        tokens = [normalize(t) for t in raw.replace(";", ",").split(",")]
        return [t for t in tokens if t]

    def _fallback(self) -> str:
        return "Sorry, I didn’t quite catch that. Could you please rephrase?"

    def _generate_questions_for_tech(self, tech: str) -> List[str]:
        t = tech.lower()
        # Curated snippets; default to generic questions
        catalog: Dict[str, List[str]] = {
            "python": [
                "What are Python decorators?",
                "Explain list vs generator comprehensions.",
                "How do you manage virtual environments and dependencies?",
                "What is the GIL and how does it affect concurrency?",
            ],
            "django": [
                "Explain the Django ORM and migrations.",
                "How do you handle forms and validation in Django?",
                "What are class-based views vs function-based views?",
                "How do middleware and signals work?",
            ],
            "fastapi": [
                "How do you define request/response models with Pydantic?",
                "Explain dependency injection in FastAPI.",
                "How do you handle background tasks?",
                "What are best practices for async DB access?",
            ],
            "javascript": [
                "Explain event loop and microtasks/macrotasks.",
                "What are closures and how are they used?",
                "Differences between var, let, and const?",
                "How does prototypal inheritance work?",
            ],
            "typescript": [
                "How do generics improve type safety?",
                "Explain union vs intersection types.",
                "What are utility types (Partial, Pick, etc.)?",
                "How do declaration files work?",
            ],
            "react": [
                "Explain hooks and the rules of hooks.",
                "How do you optimize rendering with memo/useMemo/useCallback?",
                "What is the context API and when to use it?",
                "How does React reconciliation work?",
            ],
            "node": [
                "How do you design scalable Express middleware?",
                "Explain streams and backpressure.",
                "What is the event loop in Node.js?",
                "How do you handle clustering?",
            ],
            "java": [
                "Explain JVM memory model and garbage collection.",
                "Differences between interfaces and abstract classes?",
                "How do you use streams and optionals effectively?",
                "What is dependency injection in Spring?",
            ],
            "spring": [
                "Explain IoC and dependency injection in Spring.",
                "How do you configure Spring Boot auto-configuration?",
                "What are profiles and how to use them?",
                "How do you write Spring Data repositories?",
            ],
            "aws": [
                "How do you design a VPC and subnet strategy?",
                "When to use SQS vs SNS?",
                "Explain IAM least privilege best practices.",
                "How do you build highly available architectures?",
            ],
            "postgres": [
                "How do indexes work and when to use them?",
                "Explain transaction isolation levels.",
                "What are common query optimization techniques?",
                "How do you design schemas and constraints?",
            ],
            "mongodb": [
                "When to use embedding vs referencing?",
                "How do indexes work in MongoDB?",
                "Explain transactions and write concerns.",
                "How do you design aggregation pipelines?",
            ],
            "docker": [
                "How do you write efficient Dockerfiles?",
                "Explain multi-stage builds.",
                "How do you manage image layers and caching?",
                "What are best practices for container security?",
            ],
            "kubernetes": [
                "How do you design deployments and services?",
                "Explain liveness/readiness probes.",
                "What are StatefulSets vs Deployments?",
                "How do you manage ConfigMaps and Secrets?",
            ],
        }
        if t in catalog:
            return catalog[t][:4]
        # Generic fallback
        return [
            f"What core concepts should an experienced {tech} developer know?",
            f"How do you test and debug {tech} applications?",
            f"Describe performance optimization strategies in {tech}.",
        ]

    def receive(self, user_input: str) -> str:
        text = user_input or ""
        if is_exit(text):
            name = self.state.full_name or "there"
            self.state.completed = True
            return (
                f"Thank you for your time, {name}! Our team will review your responses and contact you soon. Have a great day!"
            )

        text_norm = normalize(text)

        # If we have gathered tech stack, generate questions and then end.
        if self.state.tech_stack_raw is not None and not self.state.completed:
            if not self.state.tech_stack:
                self.state.tech_stack = self._parse_tech_stack(self.state.tech_stack_raw)
            # Generate questions per tech
            lines: List[str] = []
            for tech in self.state.tech_stack:
                qs = self._generate_questions_for_tech(tech)
                lines.append(f"{tech}:")
                for q in qs:
                    lines.append(f"- {q}")
            self.state.completed = True
            return "Here are some technical questions based on your tech stack:\n" + "\n".join(lines)

        # Determine next field and prompt
        prompt, field = self._next_prompt_and_field()

        # If we have a field to ask and no prior data, ask it
        s = self.state
        if field == "full_name" and s.full_name is None:
            return prompt
        if field == "email" and s.email is None:
            # store response for previous field
            if not text_norm:
                return self._fallback()
            s.full_name = text_norm
            return prompt
        if field == "phone" and s.phone is None:
            if not text_norm:
                return self._fallback()
            s.email = text_norm
            return prompt
        if field == "years_experience" and s.years_experience is None:
            if not text_norm:
                return self._fallback()
            s.phone = text_norm
            return prompt
        if field == "desired_positions" and s.desired_positions is None:
            if not text_norm:
                return self._fallback()
            s.years_experience = text_norm
            return prompt
        if field == "location" and s.location is None:
            if not text_norm:
                return self._fallback()
            s.desired_positions = text_norm
            return prompt
        if field == "tech_stack_raw" and s.tech_stack_raw is None:
            if not text_norm:
                return self._fallback()
            s.location = text_norm
            return prompt

        # If we're here, we have just received the tech stack; store and proceed to generation next turn
        if s.tech_stack_raw is None:
            if not text_norm:
                return self._fallback()
            s.tech_stack_raw = text_norm
            # Acknowledge and say we will generate questions next
            return "Thank you. Generating relevant technical questions now..."

        return self._fallback()



