from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple
import re

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_groq import ChatGroq


EXIT_TOKENS = {"bye", "quit", "done", "exit"}
GREETINGS = {"hi", "hello", "hey", "hola", "yo", "sup"}


@dataclass
class ChatState:
    messages: List[Dict[str, str]] = field(default_factory=list)  # {role, content}
    profile: Dict[str, Optional[str]] = field(
        default_factory=lambda: {
            "full_name": None,
            "email": None,
            "phone": None,
            "years_experience": None,
            "desired_positions": None,
            "location": None,
            "tech_stack": None,
        }
    )
    completed: bool = False


def is_exit(text: str) -> bool:
    return text.strip().lower() in EXIT_TOKENS


def system_prompt(profile: Dict[str, Optional[str]]) -> str:
    name = profile.get("full_name") or ""
    have_name = bool(name)
    have_email = bool(profile.get("email"))
    return (
        "You are TalentScout, a professional AI Hiring Assistant for a tech recruitment agency.\n"
        "Conversation rules:\n"
        "- Maintain memory and context; do not repeat greetings every turn.\n"
        "- Start with: 'Let's get started. I'd like to collect some basic information from you to find the best fit for your desired position. Could you please tell me your Full Name?'\n"
        "- If the user says hi/hello or anything irrelevant, politely redirect to asking for Full Name.\n"
        "- Validate name: require 'FirstName LastName'. If unclear (e.g., only one token or malformed), ask: 'Could you please provide your Full Name (First Name Last Name) and your Email so we can proceed?'\n"
        "- If both Full Name and Email are provided correctly, proceed to ask for: Tech Stack, Years of Experience, and Desired Position(s).\n"
        "- Ask one question at a time and keep responses short and professional.\n"
        "- If input is unclear or irrelevant at any step, say: 'Sorry, I didn’t quite catch that. Could you please rephrase?' and continue.\n"
        "- After tech stack is collected, generate 3–5 concise technical questions per technology, then conclude.\n"
        "- If user says bye/quit/done/exit, thank them and end.\n"
        f"Context known so far: full_name={'SET' if have_name else 'UNSET'}, email={'SET' if have_email else 'UNSET'}.\n"
    )


def validate_name_and_email(text: str) -> Tuple[Optional[str], Optional[str]]:
    text = (text or "").strip()
    email_pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    email_match = email_pattern.search(text)
    email = email_match.group(0) if email_match else None
    # Prefer tokens before email as name if present
    pre_email = text[: email_match.start()].strip() if email_match else text
    words = [t for t in pre_email.replace(",", " ").split() if t and "@" not in t]
    name = None
    if len(words) >= 2:
        name = f"{words[0]} {words[1]}"
    return name, email


def parse_tech_stack(text: str) -> List[str]:
    raw = (text or "").replace(";", ",")
    tokens = [t.strip() for t in raw.split(",")]
    return [t for t in tokens if t]


def generate_questions_for_tech(tech: str) -> List[str]:
    t = tech.lower()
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
    return [
        f"What core concepts should an experienced {tech} developer know?",
        f"How do you test and debug {tech} applications?",
        f"Describe performance optimization strategies in {tech}.",
    ]


def make_graph(groq_api_key: Optional[str] = None, model_name: str = "llama-3.1-8b-instant"):
    llm = ChatGroq(api_key=groq_api_key, model=model_name)
    memory = MemorySaver()

    def agent_node(state: Dict) -> Dict:
        chat_state = ChatState(**state)
        if chat_state.completed:
            return asdict(chat_state)

        # Exit handling
        if chat_state.messages:
            last = chat_state.messages[-1]
            if last.get("role") == "user" and is_exit(last.get("content", "")):
                chat_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Thank you for your time, {chat_state.profile.get('full_name') or 'there'}! Our team will review your responses and contact you soon. Have a great day!",
                    }
                )
                chat_state.completed = True
                return asdict(chat_state)

        # Deterministic handling for greetings or unclear name/email
        last_user = chat_state.messages[-1]["content"].strip().lower() if chat_state.messages else ""
        have_name = bool(chat_state.profile.get("full_name"))
        have_email = bool(chat_state.profile.get("email"))
        have_stack = bool(chat_state.profile.get("tech_stack"))

        if last_user in GREETINGS and not have_name:
            chat_state.messages.append(
                {
                    "role": "assistant",
                    "content": "Let's get started. I'd like to collect some basic information from you to find the best fit for your desired position. Could you please tell me your Full Name?",
                }
            )
            return asdict(chat_state)

        if not have_name or not have_email:
            # if user message doesn't contain an email or looks like a single token name, ask for both
            maybe_name, maybe_email = validate_name_and_email(last_user)
            single_token_name = (last_user and len(last_user.split()) == 1)
            if (not maybe_email or single_token_name) and not (have_name and have_email):
                chat_state.messages.append(
                    {
                        "role": "assistant",
                        "content": "Could you please provide your Full Name (First Name Last Name) and your Email so we can proceed?",
                    }
                )
                return asdict(chat_state)

        # If we now have name and email but no tech stack, ask for tech stack once
        have_name = bool(chat_state.profile.get("full_name"))
        have_email = bool(chat_state.profile.get("email"))
        have_stack = bool(chat_state.profile.get("tech_stack"))
        if have_name and have_email and not have_stack:
            full_name = chat_state.profile.get("full_name") or ""
            chat_state.messages.append(
                {
                    "role": "assistant",
                    "content": f"Thanks, {full_name}. Could you share your tech stack (languages, frameworks, databases, tools)?",
                }
            )
            return asdict(chat_state)

        # If tech stack is present (set by memory or prior turn), generate questions once and conclude
        if have_name and have_email and have_stack and not chat_state.completed:
            stack_text = chat_state.profile.get("tech_stack") or ""
            techs = parse_tech_stack(stack_text)
            lines: List[str] = ["Here are some technical questions based on your tech stack:"]
            for tech in techs:
                qs = generate_questions_for_tech(tech)
                lines.append(f"{tech}:")
                for q in qs:
                    lines.append(f"- {q}")
            chat_state.messages.append({"role": "assistant", "content": "\n".join(lines)})
            chat_state.completed = True
            return asdict(chat_state)

        # Build the running context for the LLM
        system = {"role": "system", "content": system_prompt(chat_state.profile)}
        prompt_messages = [system] + chat_state.messages

        # Ask the model to produce the next assistant message
        response = llm.invoke(prompt_messages)
        chat_state.messages.append({"role": "assistant", "content": response.content})
        return asdict(chat_state)

    def memory_node(state: Dict) -> Dict:
        chat_state = ChatState(**state)
        if not chat_state.messages:
            return asdict(chat_state)
        last = chat_state.messages[-1]
        if last.get("role") != "user":
            return asdict(chat_state)
        text = last.get("content", "")
        # try to capture name/email if provided
        name, email = validate_name_and_email(text)
        if name and not chat_state.profile.get("full_name"):
            chat_state.profile["full_name"] = name
        if email and not chat_state.profile.get("email"):
            chat_state.profile["email"] = email
        # capture tech stack heuristically (comma-separated list or keywords)
        if not chat_state.profile.get("tech_stack"):
            if "," in text or ";" in text:
                chat_state.profile["tech_stack"] = text
        return asdict(chat_state)

    graph = StateGraph(dict)
    graph.add_node("memory", memory_node)
    graph.add_node("agent", agent_node)
    graph.add_edge(START, "memory")
    graph.add_edge("memory", "agent")
    graph.add_edge("agent", END)
    compiled = graph.compile(checkpointer=memory)
    return compiled


