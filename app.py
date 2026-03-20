from flask import Flask, request, render_template_string
from google import genai
import PyPDF2

app = Flask(__name__)

# Add your Gemini API Key
client = genai.Client(api_key="Your API Key")

# HTML UI
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Resume Screening System</title>
</head>
<body>
    <h2>AI Resume Screening System</h2>

    <form method="POST" enctype="multipart/form-data">
        <label>Job Description:</label><br>
        <textarea name="jd" rows="10" cols="80"></textarea><br><br>

        <label>Upload Resumes (PDF):</label><br>
        <input type="file" name="resumes" multiple><br><br>

        <input type="submit" value="Analyze">
    </form>

    {% if results %}
    <h3>Results</h3>
    <table border="1" cellpadding="5">
        <tr>
            <th>Candidate</th>
            <th>Score</th>
            <th>Strengths</th>
            <th>Gaps</th>
            <th>Recommendation</th>
        </tr>
        {% for r in results %}
        <tr>
            <td>{{ r['name'] }}</td>
            <td>{{ r['score'] }}</td>
            <td>{{ r['strengths'] }}</td>
            <td>{{ r['gaps'] }}</td>
            <td>{{ r['recommendation'] }}</td>
        </tr>
        {% endfor %}
    </table>
    {% endif %}
</body>
</html>
"""

# 📄 Extract text from PDF
def extract_text(pdf_file):
    reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


# Gemini processing
def analyze_resume(jd, resume_text):
    prompt = f"""
You are an AI resume screening system.

Job Description:
{jd}

Candidate Resume:
{resume_text}

Return ONLY valid JSON in this format:

{{
  "score": number,
  "strengths": ["point 1", "point 2"],
  "gaps": ["point 1", "point 2"],
  "recommendation": "Strong Fit / Moderate Fit / Not Fit"
}}
"""

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt
    )

    return response.text


# 🎯 Parse Gemini output
import json

def parse_output(text):
    try:
        return json.loads(text)
    except:
        return {
            "score": "0",
            "strengths": ["Parsing error"],
            "gaps": ["Parsing error"],
            "recommendation": "Not Fit"
        }

    lines = text.split("\n")
    for line in lines:
        if "Score:" in line:
            result["score"] = line.split(":")[-1].strip()
        elif "Recommendation:" in line:
            result["recommendation"] = line.split(":")[-1].strip()

    # crude parsing
    if "Strengths:" in text:
        result["strengths"] = text.split("Strengths:")[1].split("Gaps:")[0].strip()

    if "Gaps:" in text:
        result["gaps"] = text.split("Gaps:")[1].split("Recommendation:")[0].strip()

    return result


# 🌐 Route
@app.route("/", methods=["GET", "POST"])
def index():
    results = []

    if request.method == "POST":
        jd = request.form.get("jd")
        files = request.files.getlist("resumes")

        for file in files:
            resume_text = extract_text(file)
            ai_output = analyze_resume(jd, resume_text)
            parsed = parse_output(ai_output)

            results.append({
                "name": file.filename,
                "score": parsed["score"],
                "strengths": parsed["strengths"],
                "gaps": parsed["gaps"],
                "recommendation": parsed["recommendation"]
            })

        # 🔽 Sort by score
        results = sorted(results, key=lambda x: int(x["score"]) if x["score"].isdigit() else 0, reverse=True)

    return render_template_string(HTML_TEMPLATE, results=results)


if __name__ == "__main__":
    app.run(debug=True)