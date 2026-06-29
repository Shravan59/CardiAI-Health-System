import gradio as gr
import requests
import os
import time
import random
from dotenv import load_dotenv
from PyPDF2 import PdfReader

# ---------------- LOAD ENVIRONMENT ----------------
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("❌ GEMINI_API_KEY not found in .env file")
else:
    print("✅ Gemini API Key Loaded")


# ---------------- GEMINI API FUNCTION ----------------
def call_gemini(prompt):

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={API_KEY}"
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    last_error = None

    for attempt in range(8):

        try:

            response = requests.post(
                url,
                json=payload,
                timeout=90
            )

            if response.status_code == 200:

                data = response.json()

                return data["candidates"][0]["content"]["parts"][0]["text"]

            elif response.status_code == 503:

                wait_time = 2 + attempt * 2 + random.uniform(0, 1)
                time.sleep(wait_time)

                last_error = response.text
                continue

            else:
                return f"❌ API Error {response.status_code}\n\n{response.text}"

        except Exception as e:

            last_error = str(e)
            time.sleep(2)

    return f"""
⚠️ AI temporarily unavailable.

Basic Heart Health Tips:

• Exercise regularly
• Eat a balanced diet
• Avoid smoking
• Monitor blood pressure
• Get regular health checkups

Technical Error:
{last_error}
"""


# ---------------- CHAT FUNCTION ----------------
def chat_fn(message, history):

    if history is None:
        history = []

    prompt = f"""
You are a cardiology AI assistant.

User Question:
{message}
"""

    reply = call_gemini(prompt)
    
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})
    
    return history


# ---------------- CLEAR CHAT ----------------
def clear_chat():
    return []


# ---------------- HEART PREDICTION ----------------
def heart_prediction(
    age,
    bp,
    cholesterol,
    sugar,
    max_hr,
    chest_pain
):

    risk = 0

    if age and age > 50:
        risk += 2
    elif age and age > 40:
        risk += 1

    if bp and bp > 140:
        risk += 2

    if cholesterol and cholesterol > 240:
        risk += 2

    if sugar == "Yes":
        risk += 2

    if max_hr and max_hr < 120:
        risk += 1

    if chest_pain == "Yes":
        risk += 3

    if risk <= 2:
        level = "🟢 LOW RISK"
        advice = "Maintain a healthy lifestyle."
    elif risk <= 5:
        level = "🟠 MEDIUM RISK"
        advice = "Consider regular medical checkups."
    else:
        level = "🔴 HIGH RISK"
        advice = "Consult a cardiologist as soon as possible."

    return f"""
Risk Score: {risk}/10

Result: {level}

Advice:
{advice}
"""


# ---------------- PDF ANALYZER ----------------
def pdf_analyzer(file):

    if file is None:
        return "❌ Please upload a PDF file."

    try:

        reader = PdfReader(file.name)

        text = ""

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text

        if len(text.strip()) == 0:

            return """
❌ No readable text found.

Possible Reasons:
• PDF contains only images
• Scanned document
• OCR required
"""

        text = text[:6000]

        prompt = f"""
You are a medical report analyzer.

Read the report and explain it in simple language.

Medical Report:

{text}

Provide:
1. Summary
2. Important findings
3. Health risks
4. Recommendations
"""

        result = call_gemini(prompt)

        return result

    except Exception as e:

        return f"❌ PDF Error:\n{str(e)}"


# ---------------- UI ----------------
with gr.Blocks(theme=gr.themes.Soft()) as app:

    gr.Markdown(
        """
# 🧑‍⚕️ CardiAI Health System

### AI Chat + Heart Disease Risk Prediction + PDF Medical Report Analyzer
"""
    )

    with gr.Tabs():

        # ---------------- CHAT TAB ----------------
        with gr.Tab("💬 AI Chat"):

            chatbot = gr.Chatbot ()

            msg = gr.Textbox(
                label="Ask Your Question",
                placeholder="Example: What are symptoms of heart attack?"
            )

            send_btn = gr.Button("Send")
            clear_btn = gr.Button("Clear Chat")

            send_btn.click(
                fn=chat_fn,
                inputs=[msg, chatbot],
                outputs=chatbot
            )

            clear_btn.click(
                fn=clear_chat,
                outputs=chatbot
            )

        # ---------------- HEART PREDICTION TAB ----------------
        with gr.Tab("❤️ Heart Disease Risk Prediction"):

            gr.Markdown(
                "### Enter Patient Information"
            )

            age = gr.Number(label="Age")

            bp = gr.Number(
                label="Blood Pressure (mmHg)"
            )

            cholesterol = gr.Number(
                label="Cholesterol Level"
            )

            sugar = gr.Radio(
                ["Yes", "No"],
                label="Diabetes / High Blood Sugar"
            )

            max_hr = gr.Number(
                label="Maximum Heart Rate"
            )

            chest_pain = gr.Radio(
                ["Yes", "No"],
                label="Chest Pain"
            )

            predict_btn = gr.Button(
                "Predict Risk"
            )

            prediction_output = gr.Textbox(
                label="Prediction Result",
                lines=8
            )

            predict_btn.click(
                fn=heart_prediction,
                inputs=[
                    age,
                    bp,
                    cholesterol,
                    sugar,
                    max_hr,
                    chest_pain
                ],
                outputs=prediction_output
            )

        # ---------------- PDF ANALYZER TAB ----------------
        with gr.Tab("📄 Medical PDF Analyzer"):

            file_input = gr.File(
                label="Upload PDF Report",
                file_types=[".pdf"]
            )

            analyze_btn = gr.Button(
                "Analyze Report"
            )

            pdf_output = gr.Textbox(
                label="Analysis Result",
                lines=15
            )

            analyze_btn.click(
                fn=pdf_analyzer,
                inputs=file_input,
                outputs=pdf_output
            )

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.launch()