from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os
import logging
from dotenv import load_dotenv
import random

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# ROLE DEFINITIONS
# ─────────────────────────────────────────────

ROLE_DEFINITIONS = {
    "software_developer": {
        "keywords": ["developer", "software engineer", "programmer", "coding", "python", "java",
                     "javascript", "react", "angular", "vue", "node", "django", "flask", "fastapi",
                     "spring", "html", "css", "typescript", "redux", "webpack", "rest", "graphql",
                     "git", "github", "frontend", "backend", "full stack", "fullstack", "api"],
        "label": "Software Developer"
    },
    "devops_engineer": {
        "keywords": ["devops", "docker", "kubernetes", "jenkins", "ci/cd", "terraform", "ansible",
                     "prometheus", "grafana", "linux", "aws", "azure", "gcp", "cloud", "infrastructure",
                     "deployment", "pipeline", "monitoring", "sre", "site reliability"],
        "label": "DevOps Engineer"
    },
    "data_scientist": {
        "keywords": ["data science", "machine learning", "ai", "artificial intelligence", "tensorflow",
                     "pytorch", "pandas", "numpy", "scikit", "deep learning", "nlp", "computer vision",
                     "model training", "data analysis", "statistics", "jupyter", "spark", "hadoop"],
        "label": "Data Scientist / ML Engineer"
    },
    "marketing": {
        "keywords": ["marketing", "seo", "sem", "social media", "content", "brand", "campaign",
                     "digital marketing", "email marketing", "google ads", "facebook ads", "influencer",
                     "market research", "advertising", "copywriting", "growth hacking", "analytics",
                     "conversion", "lead generation", "crm", "hubspot"],
        "label": "Marketing Professional"
    },
    "sales": {
        "keywords": ["sales", "business development", "account executive", "revenue", "pipeline",
                     "cold calling", "b2b", "b2c", "client acquisition", "deal closing", "quota",
                     "crm", "salesforce", "lead", "prospecting", "negotiation", "upselling"],
        "label": "Sales Professional"
    },
    "product_manager": {
        "keywords": ["product manager", "product management", "roadmap", "user stories", "backlog",
                     "stakeholder", "product strategy", "go-to-market", "gtm", "kpi", "okr",
                     "wireframe", "prototyping", "agile", "scrum", "sprint", "product owner"],
        "label": "Product Manager"
    },
    "designer": {
        "keywords": ["designer", "ui", "ux", "figma", "sketch", "adobe", "photoshop", "illustrator",
                     "user experience", "user interface", "wireframe", "prototype", "design system",
                     "visual design", "graphic design", "motion design", "brand design"],
        "label": "Designer"
    },
    "hr": {
        "keywords": ["human resources", "hr", "recruiter", "talent acquisition", "onboarding",
                     "employee relations", "payroll", "performance management", "hiring", "recruitment",
                     "workforce", "people ops", "culture", "training", "benefits", "compensation"],
        "label": "HR Professional"
    },
    "finance": {
        "keywords": ["finance", "accounting", "cpa", "financial analyst", "budgeting", "forecasting",
                     "auditing", "tax", "balance sheet", "p&l", "revenue", "cash flow", "excel",
                     "financial modeling", "investment", "risk management", "compliance"],
        "label": "Finance Professional"
    },
    "customer_support": {
        "keywords": ["customer support", "customer service", "helpdesk", "ticketing", "zendesk",
                     "freshdesk", "live chat", "customer success", "onboarding", "retention",
                     "escalation", "sla", "client support", "troubleshooting"],
        "label": "Customer Support"
    },
}


# ─────────────────────────────────────────────
# FIX 1: ROLE DETECTION (NEW FUNCTION)
# ─────────────────────────────────────────────

def detect_role(job_description):
    """
    Detect the primary role from job description.
    Returns role key and label.
    """
    text_lower = job_description.lower()
    
    role_scores = {}
    
    for role_key, role_data in ROLE_DEFINITIONS.items():
        score = 0
        for keyword in role_data["keywords"]:
            if keyword in text_lower:
                score += 1
        role_scores[role_key] = score
    
    # Get the role with highest score
    best_role = max(role_scores, key=role_scores.get)
    best_score = role_scores[best_role]
    
    if best_score == 0:
        logger.warning("No specific role detected, defaulting to general")
        return "general", "Professional"
    
    label = ROLE_DEFINITIONS[best_role]["label"]
    logger.info(f"✅ Detected role: {label} (score: {best_score})")
    return best_role, label


# ─────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────

def generate_questions(job_description):
    """
    Generate interview questions based on job description.
    Always tries AI first, falls back to role-aware template generation.
    """
    
    # Detect role first — used by both AI and fallback
    role_key, role_label = detect_role(job_description)
    logger.info(f"Role detected: {role_label}")

    # Try AI first
    ai_questions = try_ai_generation(job_description, role_label)
    if ai_questions and len(ai_questions) >= 5:
        logger.info(f"✅ AI generated {len(ai_questions)} questions")
        return ai_questions[:5]
    
    # If AI fails, use role-aware fallback
    logger.warning("⚠️ AI generation failed, using role-aware fallback")
    return generate_dynamic_questions(job_description, role_key, role_label)


# ─────────────────────────────────────────────
# FIX 2: BETTER AI PROMPT (UPDATED)
# ─────────────────────────────────────────────

def try_ai_generation(job_description, role_label):
    """Try to generate questions using Google AI with role-aware prompt"""
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "AIzaSyDB9W3DC-38GpXrrjUJu8OjgsnudmhEIVA":
        logger.warning("No valid Google API key found")
        return None
    
    try:
        logger.info("Attempting AI question generation...")
        
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=api_key,
            temperature=0.8,
            max_tokens=800
        )

        # FIX 2: Role-aware prompt — tells AI exactly what role was detected
        prompt = ChatPromptTemplate.from_template("""
        You are an expert HR interviewer specializing in hiring for the role of: {role_label}

        Read the following job description carefully:

        JOB DESCRIPTION:
        {job_description}

        Your task is to generate exactly 5 interview questions.

        STRICT RULES:
        - Questions must ONLY be relevant to the role: {role_label}
        - Do NOT ask a marketing person about coding or GitHub
        - Do NOT ask a developer about marketing campaigns
        - Do NOT ask a designer about sales pipelines
        - Each question must be directly tied to skills or responsibilities in THIS job description
        - Mix of technical/role-specific and behavioral questions
        - Make them challenging but fair
        - Each question on a new line
        - No numbering, no bullet points, no extra text

        Return only 5 questions, one per line.
        """)

        chain = prompt | llm | StrOutputParser()
        result = chain.invoke({
            "job_description": job_description,
            "role_label": role_label
        })
        
        # Parse questions
        questions = []
        for line in result.strip().split('\n'):
            line = line.strip()
            if line and len(line) > 10 and '?' in line:
                # Remove any numbers if present
                if line[0].isdigit() and '.' in line:
                    line = line.split('.', 1)[1].strip()
                questions.append(line)
        
        logger.info(f"AI generated {len(questions)} questions")
        return questions if len(questions) >= 3 else None
        
    except Exception as e:
        logger.error(f"AI generation error: {str(e)}")
        return None


# ─────────────────────────────────────────────
# FIX 3: ROLE-AWARE FALLBACK (UPDATED)
# ─────────────────────────────────────────────

# Question templates per role — fallback uses these
ROLE_QUESTION_TEMPLATES = {
    "software_developer": [
        "Can you walk us through a complex feature you built end-to-end? What were the key technical decisions?",
        "How do you approach debugging a production issue under pressure?",
        "How do you ensure code quality in your projects? Do you write tests?",
        "Describe a time you had to refactor legacy code. What was your strategy?",
        "How do you stay updated with new technologies and programming trends?",
        "Tell me about a technical disagreement with a teammate. How did you resolve it?",
        "How do you handle tight deadlines when the feature scope is unclear?",
    ],
    "devops_engineer": [
        "How have you designed or improved a CI/CD pipeline in a previous role?",
        "Describe a major production outage you handled. What was your process?",
        "How do you approach infrastructure as code? What tools do you prefer and why?",
        "What monitoring and alerting strategies have you implemented?",
        "How do you balance speed of deployment with system reliability?",
        "Tell me about a time you had to migrate a system to the cloud. What challenges did you face?",
    ],
    "data_scientist": [
        "Walk me through a machine learning project from data collection to deployment.",
        "How do you handle missing or imbalanced data in your models?",
        "How do you evaluate whether a model is production-ready?",
        "Describe a time your model performed poorly in production. What did you do?",
        "How do you communicate complex data findings to non-technical stakeholders?",
        "What's your approach to feature engineering for a new dataset?",
    ],
    "marketing": [
        "Tell me about a marketing campaign you led from strategy to execution. What were the results?",
        "How do you measure the success of a marketing campaign?",
        "How do you approach building a content strategy for a new product?",
        "Describe a time a campaign underperformed. What did you learn and change?",
        "How do you stay ahead of changes in digital marketing platforms and algorithms?",
        "How do you align marketing efforts with sales targets?",
    ],
    "sales": [
        "Walk me through your typical sales process from prospecting to closing.",
        "How do you handle objections from a potential client?",
        "Tell me about your biggest deal. How did you close it?",
        "How do you manage a large pipeline with multiple clients at different stages?",
        "Describe a time you lost a deal. What did you learn?",
        "How do you build long-term relationships with clients after closing?",
    ],
    "product_manager": [
        "How do you prioritize features when you have limited engineering resources?",
        "Tell me about a product you launched. What was your go-to-market strategy?",
        "How do you gather and incorporate user feedback into your product roadmap?",
        "Describe a time you had to say no to a stakeholder request. How did you handle it?",
        "How do you define and measure success for a new product feature?",
        "How do you work with engineering, design, and business teams to align on goals?",
    ],
    "designer": [
        "Walk me through your design process from brief to final deliverable.",
        "How do you incorporate user research and feedback into your designs?",
        "Tell me about a design that went through major changes after user testing. What happened?",
        "How do you handle disagreements between design decisions and stakeholder preferences?",
        "How do you ensure your designs are accessible and inclusive?",
        "What tools do you use for prototyping and how do you choose between them?",
    ],
    "hr": [
        "How do you approach sourcing candidates for hard-to-fill roles?",
        "Tell me about a difficult employee situation you handled. How did you resolve it?",
        "How do you ensure a fair and bias-free hiring process?",
        "How do you measure the success of your recruitment efforts?",
        "Describe how you have contributed to improving company culture.",
        "How do you handle conflicts between employees or teams?",
    ],
    "finance": [
        "Walk me through how you would build a financial model for a new project.",
        "How do you ensure accuracy and compliance in financial reporting?",
        "Describe a time you identified a financial risk and how you addressed it.",
        "How do you communicate financial data to non-finance stakeholders?",
        "How do you manage budget planning across multiple departments?",
        "Tell me about a cost-saving initiative you led or contributed to.",
    ],
    "customer_support": [
        "Tell me about a time you handled a very frustrated customer. What was your approach?",
        "How do you prioritize tickets when you have a high volume of support requests?",
        "Describe a situation where you went above and beyond for a customer.",
        "How do you handle a situation where you don't know the answer to a customer's question?",
        "How do you maintain quality and empathy when dealing with repetitive issues?",
        "How do you collect and use customer feedback to improve the support process?",
    ],
    "general": [
        "Tell me about yourself and why you applied for this role.",
        "What are your greatest professional strengths relevant to this position?",
        "Describe a challenging situation at work and how you handled it.",
        "Where do you see yourself professionally in the next 3 years?",
        "What motivates you in your work?",
        "How do you handle feedback or criticism?",
        "Tell me about a project you are particularly proud of.",
    ]
}


def generate_dynamic_questions(job_description, role_key, role_label):
    """
    Generate role-specific questions using templates + job description keywords.
    """
    
    # Get role-specific templates
    templates = ROLE_QUESTION_TEMPLATES.get(role_key, ROLE_QUESTION_TEMPLATES["general"])
    
    # Extract keywords relevant to this role only
    keywords = extract_role_keywords(job_description, role_key)
    logger.info(f"Role-specific keywords: {keywords}")
    
    questions = list(templates)  # Start with role templates
    
    # Add keyword-personalized questions
    for keyword in keywords[:3]:
        questions.append(f"How have you specifically used {keyword} in your previous work?")
        questions.append(f"Can you give an example of a challenge you faced with {keyword} and how you solved it?")
    
    # Add contextual questions
    questions.extend(generate_contextual_questions(job_description))
    
    # Remove duplicates, shuffle, return 5
    questions = list(dict.fromkeys(questions))
    random.shuffle(questions)
    
    logger.info(f"✅ Fallback generated {len(questions)} questions for role: {role_label}")
    return questions[:5]


def extract_role_keywords(text, role_key):
    """
    Extract only the keywords relevant to the detected role.
    Avoids cross-role keyword contamination.
    """
    text_lower = text.lower()
    
    if role_key not in ROLE_DEFINITIONS:
        return []
    
    role_keywords = ROLE_DEFINITIONS[role_key]["keywords"]
    found = [kw for kw in role_keywords if kw in text_lower]
    
    return list(set(found))


def generate_contextual_questions(job_description):
    """Generate contextual questions based on job description — role-neutral triggers only"""
    
    questions = []
    text_lower = job_description.lower()
    
    if 'team' in text_lower or 'collaborate' in text_lower:
        questions.append("How do you prefer to collaborate with cross-functional team members?")
    
    if 'deadline' in text_lower or 'fast-paced' in text_lower:
        questions.append("How do you manage your time and priorities when working under tight deadlines?")
    
    if 'startup' in text_lower or 'fast-growing' in text_lower:
        questions.append("What attracts you to working in a fast-paced, growing environment?")
    
    if 'remote' in text_lower or 'distributed' in text_lower:
        questions.append("How do you stay productive and connected in a remote work environment?")
    
    if 'mentor' in text_lower or 'lead' in text_lower:
        questions.append("Do you have experience mentoring or leading others? What is your approach?")
    
    if 'agile' in text_lower or 'scrum' in text_lower:
        questions.append("What is your experience with Agile or Scrum methodologies?")
    
    if 'client' in text_lower or 'customer' in text_lower:
        questions.append("How do you manage expectations when working directly with clients or customers?")
    
    return questions