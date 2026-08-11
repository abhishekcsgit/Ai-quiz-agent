import os
import json
import re

import streamlit as st
from groq import Groq
from dotenv import load_dotenv


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:

    st.error(
        "GROQ_API_KEY is missing. "
        "Please add it to your .env file."
    )

    st.stop()


# ============================================================
# GROQ CLIENT
# ============================================================

client = Groq(
    api_key=GROQ_API_KEY
)

MODEL = "llama-3.3-70b-versatile"


# ============================================================
# AI FUNCTION
# ============================================================

def ask_ai(prompt, temperature=0.4):

    response = client.chat.completions.create(

        model=MODEL,

        messages=[
            {
                "role": "system",
                "content": """
You are an expert educational quiz generator.

Create accurate, clear and educational multiple-choice
questions.

Do not reveal private chain-of-thought or hidden reasoning.

Return structured output when requested.
"""
            },

            {
                "role": "user",
                "content": prompt
            }
        ],

        temperature=temperature,

        max_completion_tokens=4000
    )

    return response.choices[0].message.content


# ============================================================
# GENERATE QUIZ
# ============================================================

def generate_quiz(
    topic,
    difficulty,
    number_of_questions,
    study_text
):

    if study_text.strip():

        source = f"""
Use the following study material as the primary source:

{study_text}
"""

    else:

        source = f"""
Generate questions based on the topic:

{topic}
"""


    prompt = f"""
Create a multiple-choice quiz.

{source}

Difficulty:
{difficulty}

Number of Questions:
{number_of_questions}

For every question provide exactly:

Question
Option A
Option B
Option C
Option D
Correct Answer
Explanation

Requirements:

1. Each question must have exactly four options.
2. Only one option should be correct.
3. Questions should match the requested difficulty.
4. Explanations should clearly explain why the answer is correct.
5. Avoid ambiguous questions.
6. If study material is provided, base questions primarily
   on that material.
7. Do not reveal chain-of-thought.
8. Return the result as valid JSON.

Use exactly this JSON structure:

{{
    "questions": [
        {{
            "question": "Question text",
            "options": {{
                "A": "Option A",
                "B": "Option B",
                "C": "Option C",
                "D": "Option D"
            }},
            "answer": "A",
            "explanation": "Explanation"
        }}
    ]
}}
"""

    result = ask_ai(
        prompt,
        temperature=0.5
    )

    return parse_json(result)


# ============================================================
# PARSE JSON
# ============================================================

def parse_json(text):

    try:

        return json.loads(text)

    except json.JSONDecodeError:

        # Try to extract JSON from markdown/code fences
        match = re.search(
            r"\{.*\}",
            text,
            re.DOTALL
        )

        if match:

            try:

                return json.loads(
                    match.group(0)
                )

            except json.JSONDecodeError:

                return None

        return None


# ============================================================
# DISPLAY QUIZ
# ============================================================

def display_question(
    question,
    question_number
):

    st.subheader(
        f"Question {question_number}"
    )

    st.write(
        question["question"]
    )

    options = question["options"]

    answer = st.radio(
        "Choose your answer:",
        [
            "A",
            "B",
            "C",
            "D"
        ],
        format_func=lambda x:
            f"{x}. {options[x]}",
        key=f"question_{question_number}"
    )

    return answer


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="wide"
)


# ============================================================
# HEADER
# ============================================================

st.title("🧠 AI Quiz Generator")

st.write(
    "Generate interactive multiple-choice quizzes "
    "from any topic or pasted study material."
)

st.divider()


# ============================================================
# INPUT SECTION
# ============================================================

st.header("📚 Quiz Settings")


col1, col2 = st.columns(2)


with col1:

    topic = st.text_input(
        "📖 Topic",
        placeholder="Example: Python Basics"
    )

    difficulty = st.selectbox(
        "🎯 Difficulty",
        [
            "Easy",
            "Medium",
            "Hard"
        ]
    )


with col2:

    number_of_questions = st.slider(
        "🔢 Number of Questions",
        min_value=1,
        max_value=20,
        value=5
    )

    st.write(
        "Or paste your study material below."
    )


study_text = st.text_area(
    "📄 Paste Text / Study Material (Optional)",
    placeholder=(
        "Paste notes, textbook content, "
        "lecture notes or an article here..."
    ),
    height=220
)


st.divider()


# ============================================================
# GENERATE BUTTON
# ============================================================

if st.button(
    "🚀 Generate Quiz",
    use_container_width=True
):

    if not topic.strip() and not study_text.strip():

        st.warning(
            "Please enter a topic or paste study material."
        )

    else:

        with st.spinner(
            "AI is generating your quiz..."
        ):

            try:

                quiz = generate_quiz(
                    topic,
                    difficulty,
                    number_of_questions,
                    study_text
                )

                if quiz and "questions" in quiz:

                    st.session_state["quiz"] = quiz

                    # Reset answers
                    st.session_state[
                        "submitted"
                    ] = False

                    st.session_state[
                        "score"
                    ] = None

                    st.success(
                        "Quiz generated successfully!"
                    )

                else:

                    st.error(
                        "Could not generate a valid quiz. "
                        "Please try again."
                    )

            except Exception as e:

                st.error(
                    f"Something went wrong: {str(e)}"
                )


# ============================================================
# INTERACTIVE QUIZ
# ============================================================

if "quiz" in st.session_state:

    quiz = st.session_state["quiz"]

    questions = quiz["questions"]

    st.divider()

    st.header("📝 Your Quiz")

    st.write(
        f"Total Questions: {len(questions)}"
    )

    # --------------------------------------------------------
    # Display Questions
    # --------------------------------------------------------

    user_answers = {}

    for i, question in enumerate(
        questions,
        start=1
    ):

        answer = display_question(
            question,
            i
        )

        user_answers[i] = answer

        st.divider()


    # ========================================================
    # SUBMIT QUIZ
    # ========================================================

    if st.button(
        "🏆 Submit Quiz",
        use_container_width=True
    ):

        score = 0

        for i, question in enumerate(
            questions,
            start=1
        ):

            correct_answer = (
                question["answer"]
            )

            selected_answer = (
                user_answers[i]
            )

            if selected_answer == correct_answer:

                score += 1


        st.session_state[
            "score"
        ] = score

        st.session_state[
            "submitted"
        ] = True


# ============================================================
# SCORE
# ============================================================

if st.session_state.get(
    "submitted",
    False
):

    quiz = st.session_state["quiz"]

    questions = quiz["questions"]

    score = st.session_state["score"]

    total = len(questions)

    percentage = (
        score / total
    ) * 100


    st.divider()

    st.header("🏆 Final Score")

    st.metric(
        "Your Score",
        f"{score} / {total}"
    )

    st.metric(
        "Percentage",
        f"{percentage:.1f}%"
    )


    # --------------------------------------------------------
    # Performance Message
    # --------------------------------------------------------

    if percentage >= 80:

        st.success(
            "🎉 Excellent! You have a strong understanding "
            "of this topic."
        )

    elif percentage >= 60:

        st.info(
            "👍 Good job! Review the explanations "
            "to improve further."
        )

    else:

        st.warning(
            "📚 Keep practicing! Review the explanations "
            "and try the quiz again."
        )


# ============================================================
# ANSWERS & EXPLANATIONS
# ============================================================

if st.session_state.get(
    "submitted",
    False
):

    st.divider()

    st.header(
        "💡 Correct Answers & Explanations"
    )

    quiz = st.session_state["quiz"]

    questions = quiz["questions"]


    for i, question in enumerate(
        questions,
        start=1
    ):

        st.subheader(
            f"Question {i}"
        )

        st.write(
            question["question"]
        )

        correct = question["answer"]

        option_text = question[
            "options"
        ][correct]

        st.success(
            f"Correct Answer: {correct}. "
            f"{option_text}"
        )

        st.info(
            f"Explanation: "
            f"{question['explanation']}"
        )

        st.divider()


# ============================================================
# QUIZ EXPORT
# ============================================================

if "quiz" in st.session_state:

    st.divider()

    quiz = st.session_state["quiz"]

    questions = quiz["questions"]

    download_text = ""

    for i, question in enumerate(
        questions,
        start=1
    ):

        download_text += (
            f"QUESTION {i}\n"
        )

        download_text += (
            question["question"]
            + "\n\n"
        )

        for letter in [
            "A",
            "B",
            "C",
            "D"
        ]:

            download_text += (
                f"{letter}. "
                f"{question['options'][letter]}\n"
            )

        download_text += (
            f"\nCorrect Answer: "
            f"{question['answer']}\n"
        )

        download_text += (
            f"Explanation: "
            f"{question['explanation']}\n"
        )

        download_text += (
            "\n----------------------\n\n"
        )


    st.download_button(
        "📥 Download Quiz",
        data=download_text,
        file_name="ai_quiz.txt",
        mime="text/plain"
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "AI Quiz Generator | "
    "Python + Streamlit + Groq | "
    "Prompt Templates + Structured Decomposition"
)