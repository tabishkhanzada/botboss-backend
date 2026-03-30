import uuid
import json
import os
from datetime import datetime
import random
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv

load_dotenv()

SESSIONS_DIR = "sessions"
REPORTS_DIR = "reports"
os.makedirs(SESSIONS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)


# ─────────────────────────────────────────────
# SESSION MANAGEMENT
# ─────────────────────────────────────────────

def create_session(job_description, questions):
    session_id = str(uuid.uuid4())
    session_data = {
        "session_id": session_id,
        "job_description": job_description,
        "status": "in_progress",
        "current_index": 0,
        "start_time": datetime.now().isoformat(),
        "end_time": None,
        "qa": [
            {
                "question_number": i + 1,
                "question": q,
                "answer": None,
                "answer_time": None,
                "score": None,
                "feedback": None,
                "answer_mode": None,
                "confidence_score": None,
                "clarity_score": None,
                "engagement_score": None
            }
            for i, q in enumerate(questions)
        ]
    }
    save_session(session_id, session_data)
    return session_id


def get_path(session_id):
    return f"{SESSIONS_DIR}/{session_id}.json"


def save_session(session_id, data):
    with open(get_path(session_id), "w", encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def load_session(session_id):
    path = get_path(session_id)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Session {session_id} not found.")
    with open(path, "r", encoding='utf-8') as f:
        return json.load(f)


def get_next_question(session_id):
    session = load_session(session_id)
    if session["current_index"] < len(session["qa"]):
        question_data = session["qa"][session["current_index"]]
        return {
            "question": question_data["question"],
            "question_number": question_data["question_number"]
        }
    else:
        session["status"] = "completed"
        session["end_time"] = datetime.now().isoformat()
        save_session(session_id, session)
        report = generate_report(session_id)
        save_report(session_id, report)
        return None


def submit_answer(session_id, answer, mode='text'):
    session = load_session(session_id)
    index = session["current_index"]
    question = session["qa"][index]["question"]
    job_description = session.get("job_description", "")

    session["qa"][index]["answer"] = answer
    session["qa"][index]["answer_time"] = datetime.now().isoformat()
    session["qa"][index]["answer_mode"] = mode

    # Full AI evaluation — answer score + soft scores
    evaluation = evaluate_answer_fully(question, answer, job_description, mode)

    session["qa"][index]["score"] = evaluation["score"]
    session["qa"][index]["feedback"] = evaluation["feedback"]
    session["qa"][index]["confidence_score"] = evaluation["confidence_score"]
    session["qa"][index]["clarity_score"] = evaluation["clarity_score"]
    session["qa"][index]["engagement_score"] = evaluation["engagement_score"]

    session["current_index"] += 1
    save_session(session_id, session)

    if session["current_index"] >= len(session["qa"]):
        session["status"] = "completed"
        session["end_time"] = datetime.now().isoformat()
        save_session(session_id, session)
        report = generate_report(session_id)
        save_report(session_id, report)
        return True
    return False


# ─────────────────────────────────────────────
# EVALUATION — MAIN
# ─────────────────────────────────────────────

def evaluate_answer_fully(question, answer, job_description="", mode='text'):
    """
    Full evaluation: answer score + confidence + clarity + engagement.
    Tries AI first, falls back to rule-based.
    Returns a dict with all scores and feedback.
    """

    # ── Guard: empty / garbage answers ──
    if not answer or len(answer.strip()) < 3:
        return build_zero_result("No answer provided.")

    irrelevant_phrases = [
        "i don't know", "i dont know", "idk", "no idea", "not sure",
        "don't know", "dont know", "no clue", "i have no idea",
        "i have no clue", "n/a", "na", "nothing", "i don't understand",
        "skip", "pass", "next", "i dont"
    ]
    answer_lower = answer.strip().lower()
    if answer_lower in irrelevant_phrases or len(answer.split()) < 4:
        return build_zero_result("Answer is not relevant. Please provide a proper response.")

    # ── Try AI evaluation ──
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key and api_key != "AIzaSyDB9W3DC-38GpXrrjUJu8OjgsnudmhEIVA":
        ai_result = try_ai_full_evaluation(question, answer, job_description)
        if ai_result:
            return ai_result

    # ── Fallback: rule-based ──
    return rule_based_full_evaluation(answer)


def build_zero_result(feedback_msg):
    return {
        "score": 0,
        "feedback": feedback_msg,
        "confidence_score": 0,
        "clarity_score": 0,
        "engagement_score": 0
    }


# ─────────────────────────────────────────────
# EVALUATION — AI (FIXED PROMPT)
# ─────────────────────────────────────────────

def try_ai_full_evaluation(question, answer, job_description=""):
    """
    Use Gemini to evaluate answer quality strictly based on CONTENT, not length.
    """
    try:
        api_key = os.getenv("GOOGLE_API_KEY")
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=api_key,
            temperature=0.1,
            max_tokens=400
        )

        prompt = ChatPromptTemplate.from_template("""
You are a strict, professional HR interview evaluator. Your job is to evaluate the QUALITY and ACCURACY of the candidate's answer — not just its length.

JOB CONTEXT: {job_description}
INTERVIEW QUESTION: {question}
CANDIDATE'S ANSWER: {answer}

CRITICAL RULES — READ CAREFULLY:
- A long answer is NOT automatically a good answer. Judge CONTENT, not word count.
- If the answer contains factually wrong, lazy, or unprofessional statements → score it LOW regardless of length.
- If the candidate says things like "I just copy from the internet", "I don't think deeply", "it's easy, no logic needed", "refresh fixes everything" → these are RED FLAGS → score 0-25.
- If the answer does NOT address the question asked → score 0-20 regardless of length.
- If the answer is detailed, relevant, and shows real skill/experience → score it HIGH.
- Do NOT reward candidates for writing a lot if the content is wrong or irrelevant.

SCORING CRITERIA:

1. ANSWER SCORE (0-98): Does the answer actually address the question with correct, relevant content?
   - 0-20: Wrong, irrelevant, lazy, or copy-paste attitude answers
   - 21-40: Partially relevant but missing key points
   - 41-60: Adequate, covers the basics
   - 61-75: Good answer with relevant details
   - 76-88: Strong answer with real examples and depth
   - 89-98: Exceptional — specific, insightful, demonstrates mastery

2. CONFIDENCE SCORE (0-100): Does the candidate sound confident and professional?
   - HIGH confidence: Clear statements, direct answers, no excessive hedging
   - LOW confidence: "I'm not sure", "maybe", "I think perhaps", vague language
   - NOTE: Overconfidence about wrong things = low score (e.g. "it's easy, I don't think deeply")
   - 0-30: Unconfident or overconfident about wrong things
   - 31-60: Somewhat confident
   - 61-80: Confident and professional
   - 81-100: Very assertive and professional

3. CLARITY SCORE (0-100): Is the answer well-structured and easy to understand?
   - HIGH clarity: Logical flow, clear points, easy to follow
   - LOW clarity: Rambling, contradictions, confusing structure
   - 0-30: Very unclear
   - 31-60: Somewhat clear
   - 61-80: Clear and organized
   - 81-100: Exceptionally structured

4. ENGAGEMENT SCORE (0-100): Is the answer relevant to THIS specific question and role?
   - HIGH engagement: Role-specific knowledge, real examples, shows genuine interest
   - LOW engagement: Generic, off-topic, shows no real interest or knowledge
   - Saying "I'm not interested in performance/UX" for a frontend role = 0-10 engagement
   - 0-30: Generic, off-topic, or shows disinterest
   - 31-60: Somewhat relevant
   - 61-80: Relevant with good details
   - 81-100: Highly relevant with strong role-specific examples

EXAMPLES OF BAD ANSWERS THAT MUST SCORE LOW:
- "JavaScript is easy, refresh fixes everything, I copy from internet" → SCORE: 5, ENGAGEMENT: 5
- "I'm not interested in performance or UX, I just make things look okay" → SCORE: 10, ENGAGEMENT: 5
- Answering a completely different question than what was asked → SCORE: 10-20

Respond ONLY in this exact format — no extra text, no explanation:
SCORE: [0-98]
CONFIDENCE: [0-100]
CLARITY: [0-100]
ENGAGEMENT: [0-100]
FEEDBACK: [one clear professional sentence about the answer quality]
""")

        chain = prompt | llm | StrOutputParser()
        result = chain.invoke({
            "question": question,
            "answer": answer,
            "job_description": job_description or "Not specified"
        })

        parsed = parse_ai_evaluation(result)

        # ── Safety check: if all scores are default (parsing failed), return None ──
        if parsed["score"] == 0 and parsed["confidence_score"] == 50 and parsed["clarity_score"] == 50:
            return None

        return parsed

    except Exception as e:
        return None


def parse_ai_evaluation(result):
    """Parse AI response into structured evaluation dict"""
    lines = result.strip().split('\n')

    score = None
    confidence = None
    clarity = None
    engagement = None
    feedback = "Evaluation completed."

    for line in lines:
        line = line.strip()
        try:
            if line.startswith("SCORE:"):
                score = int(line.replace("SCORE:", "").strip())
                score = max(0, min(98, score))
            elif line.startswith("CONFIDENCE:"):
                confidence = int(line.replace("CONFIDENCE:", "").strip())
                confidence = max(0, min(100, confidence))
            elif line.startswith("CLARITY:"):
                clarity = int(line.replace("CLARITY:", "").strip())
                clarity = max(0, min(100, clarity))
            elif line.startswith("ENGAGEMENT:"):
                engagement = int(line.replace("ENGAGEMENT:", "").strip())
                engagement = max(0, min(100, engagement))
            elif line.startswith("FEEDBACK:"):
                feedback = line.replace("FEEDBACK:", "").strip()
        except (ValueError, AttributeError):
            continue

    # ── If any value failed to parse, return None so fallback kicks in ──
    if score is None or confidence is None or clarity is None or engagement is None:
        return None

    return {
        "score": score,
        "feedback": feedback,
        "confidence_score": confidence,
        "clarity_score": clarity,
        "engagement_score": engagement
    }


# ─────────────────────────────────────────────
# EVALUATION — RULE-BASED FALLBACK
# ─────────────────────────────────────────────

def rule_based_full_evaluation(answer):
    """
    Rule-based scoring when AI is unavailable.
    All scores derived from answer text — no randomness.
    """
    answer_lower = answer.strip().lower()
    words = answer.split()
    word_count = len(words)

    # Garbage / bad attitude check
    garbage_phrases = [
        "i don't know", "i dont know", "idk", "no idea", "not sure",
        "don't know", "dont know", "no clue", "nothing", "skip", "pass",
        "i have no idea", "n/a", "na", "i don't understand", "next",
        "no", "yes", "ok", "okay", "hmm", "uh",
        "copy from internet", "copy from the internet", "refresh fixes",
        "refresh the page", "not interested in performance",
        "not interested in ux", "doesn't require much logic",
        "i just copy", "copy designs from"
    ]
    for phrase in garbage_phrases:
        if phrase in answer_lower:
            return build_zero_result("Answer contains unprofessional or irrelevant content.")

    # ── Answer Score (by word count) ──
    if word_count < 5:
        score = 0
        feedback = "Answer is too short. Please elaborate."
    elif word_count < 10:
        score = 15
        feedback = "Very brief. Please provide more details."
    elif word_count < 20:
        score = 38
        feedback = "Somewhat relevant but needs more elaboration."
    elif word_count < 40:
        score = 62
        feedback = "Good answer with some relevant details."
    elif word_count < 70:
        score = 75
        feedback = "Solid answer. Good effort."
    else:
        score = 85
        feedback = "Detailed and comprehensive answer."

    # ── Confidence Score ──
    hedging_words = ["maybe", "perhaps", "i think", "i guess", "i'm not sure",
                     "probably", "might", "could be", "i believe", "sort of", "kind of"]
    hedging_count = sum(1 for h in hedging_words if h in answer_lower)
    confidence = max(0, min(100, 70 - (hedging_count * 10) + min(word_count, 30)))

    # ── Clarity Score ──
    sentences = [s.strip() for s in answer.split('.') if len(s.strip()) > 5]
    sentence_count = len(sentences)
    if sentence_count >= 4:
        clarity = 80
    elif sentence_count == 3:
        clarity = 68
    elif sentence_count == 2:
        clarity = 52
    else:
        clarity = 35

    # ── Engagement Score ──
    engagement_indicators = ["for example", "for instance", "i worked on", "i built",
                              "i developed", "i managed", "in my experience", "specifically",
                              "in my previous", "when i", "i implemented", "i designed"]
    engagement_hits = sum(1 for e in engagement_indicators if e in answer_lower)
    engagement = min(100, 45 + (engagement_hits * 15) + min(word_count // 5, 20))

    return {
        "score": score,
        "feedback": feedback,
        "confidence_score": int(confidence),
        "clarity_score": int(clarity),
        "engagement_score": int(engagement)
    }


# ─────────────────────────────────────────────
# REPORT GENERATION
# ─────────────────────────────────────────────

def generate_report(session_id):
    session = load_session(session_id)
    qa_list = session["qa"]

    # ── Answer scores ──
    scores = [qa["score"] for qa in qa_list if qa["score"] is not None and qa["score"] > 0]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    # ── Soft scores — averaged from per-question evaluations ──
    conf_scores = [qa["confidence_score"] for qa in qa_list if qa.get("confidence_score") is not None]
    clar_scores = [qa["clarity_score"] for qa in qa_list if qa.get("clarity_score") is not None]
    eng_scores = [qa["engagement_score"] for qa in qa_list if qa.get("engagement_score") is not None]

    confidence_score = round(sum(conf_scores) / len(conf_scores), 1) if conf_scores else 0
    clarity_score = round(sum(clar_scores) / len(clar_scores), 1) if clar_scores else 0
    engagement_score = round(sum(eng_scores) / len(eng_scores), 1) if eng_scores else 0

    # ── Question analysis ──
    question_analysis = []
    strengths = []
    weaknesses = []

    for qa in qa_list:
        q_score = qa["score"] if qa["score"] is not None else 0
        question_analysis.append({
            "question_number": qa["question_number"],
            "question": qa["question"],
            "answer": qa["answer"] or "Not answered",
            "score": q_score,
            "feedback": qa["feedback"] or "Not answered",
            "mode": qa["answer_mode"] or "unknown",
            "confidence_score": qa.get("confidence_score", 0),
            "clarity_score": qa.get("clarity_score", 0),
            "engagement_score": qa.get("engagement_score", 0)
        })

        if q_score >= 75:
            strengths.append(f"Strong answer for Q{qa['question_number']}")
        elif q_score <= 20:
            weaknesses.append(f"Needs major improvement on Q{qa['question_number']}")
        elif q_score <= 50:
            weaknesses.append(f"Needs improvement on Q{qa['question_number']}")

    if not strengths:
        strengths.append("Completed all interview questions")
    if not weaknesses:
        weaknesses.append("Keep practicing to improve further")

    # ── Recommendation ──
    if avg_score >= 80:
        recommendation = "Strongly Recommend — Excellent candidate"
    elif avg_score >= 65:
        recommendation = "Recommend — Good fit for the role"
    elif avg_score >= 50:
        recommendation = "Consider — Shows potential, needs development"
    elif avg_score >= 30:
        recommendation = "Needs Improvement — Requires significant practice"
    else:
        recommendation = "Not Recommended — Insufficient responses"

    answered = len([q for q in qa_list if q['answer'] and q['score'] and q['score'] > 0])

    summary = (
        f"Candidate answered {answered} out of {len(qa_list)} questions meaningfully. "
        f"Overall score: {avg_score}%. "
        f"Confidence: {confidence_score}% | Clarity: {clarity_score}% | Engagement: {engagement_score}%. "
        f"{recommendation}."
    )

    return {
        "session_id": session_id,
        "candidate_name": "Candidate",
        "interview_date": session["start_time"],
        "completion_date": session["end_time"] or datetime.now().isoformat(),
        "overall_score": avg_score,
        "confidence_score": confidence_score,
        "clarity_score": clarity_score,
        "engagement_score": engagement_score,
        "total_questions": len(qa_list),
        "answered_questions": answered,
        "question_analysis": question_analysis,
        "strengths": strengths[:3],
        "weaknesses": weaknesses[:3],
        "recommendation": recommendation,
        "summary": summary
    }


def save_report(session_id, report):
    report_path = f"{REPORTS_DIR}/{session_id}.json"
    with open(report_path, "w", encoding='utf-8') as f:
        json.dump(report, f, indent=4, ensure_ascii=False)
    session = load_session(session_id)
    session["report"] = report
    save_session(session_id, session)
    return report_path


def get_report(session_id):
    try:
        report_path = f"{REPORTS_DIR}/{session_id}.json"
        if os.path.exists(report_path):
            with open(report_path, "r", encoding='utf-8') as f:
                return json.load(f)
        session = load_session(session_id)
        if "report" in session:
            return session["report"]
        if session["status"] == "completed":
            report = generate_report(session_id)
            save_report(session_id, report)
            return report
        else:
            return {"error": "Interview not completed yet"}
    except FileNotFoundError:
        return {"error": "Session not found"}
    except Exception as e:
        return {"error": str(e)}