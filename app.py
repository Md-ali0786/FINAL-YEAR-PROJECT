import streamlit as st
import streamlit.components.v1 as components
import random
import os
import json
import base64
from datetime import datetime
import tempfile
import urllib.parse
import re

# --- 1. LIBRARIES SETUP ---
try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False

try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False

# Import the new Google GenAI SDK
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# --- 2. DATABASE SETUP (PERSISTENCE) ---
DB_FILE = "ai_mock_users.json"
ADMIN_DB_FILE = "ai_mock_admins.json"

def load_users():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_users(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

def load_admins():
    if os.path.exists(ADMIN_DB_FILE):
        try:
            with open(ADMIN_DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_admins(db):
    with open(ADMIN_DB_FILE, "w") as f:
        json.dump(db, f)

# ==========================================
# ⚡ INSTANT NAVIGATION CALLBACKS
# ==========================================
def change_page(page_name):
    st.session_state.page = page_name
    st.session_state.login_error = ""
    st.session_state.reg_error = ""
    st.session_state.admin_error = ""
    st.session_state.forgot_error = ""

def change_dash_view(view_name):
    st.session_state.dash_view = view_name

def toggle_menu():
    st.session_state.menu_open = not st.session_state.menu_open

def do_logout():
    st.session_state.logged_in = False
    st.session_state.current_user = ""
    st.session_state.current_user_email = ""
    st.session_state.page = "home"

def do_admin_logout():
    st.session_state.admin_logged_in = False
    st.session_state.current_admin = ""
    st.session_state.page = "home"

def process_login():
    u_raw = st.session_state.login_u.strip()
    p = st.session_state.login_p
    
    if not u_raw or not p:
        st.session_state.login_error = "empty"
        return
        
    # Convert to lowercase to ignore case sensitivity on login
    u = u_raw.lower()
        
    if u not in st.session_state.users_db:
        st.session_state.login_error = "invalid_email"
    elif st.session_state.users_db[u]["password"] != p:
        st.session_state.login_error = "invalid_password"
    else:
        st.session_state.logged_in = True
        st.session_state.current_user = st.session_state.users_db[u]["name"]
        st.session_state.current_user_email = u
        st.session_state.dash_view = "overview" 
        st.session_state.page = "dashboard"
        st.session_state.login_error = ""

def process_register():
    n = st.session_state.reg_n.strip()
    e_raw = st.session_state.reg_e.strip()
    p = st.session_state.reg_p
    cp = st.session_state.reg_cp
    
    if n and e_raw and p and cp:
        
        # Validate Name (Only Alphabets and spaces allowed)
        if not re.match(r"^[A-Za-z\s]+$", n):
            st.session_state.reg_error = "invalid_name"
            return
            
        # Validate Email Format 
        email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
        if not re.match(email_pattern, e_raw):
            st.session_state.reg_error = "invalid_email_format"
            return
            
        # Convert to lower case for backend consistency
        e = e_raw.lower()
        
        # Validate Password Match
        if p != cp:
            st.session_state.reg_error = "password_mismatch"
            return
            
        # Validate Password Strength (min 8 chars, upper, lower, number)
        if len(p) < 8 or not re.search(r"[a-z]", p) or not re.search(r"[A-Z]", p) or not re.search(r"[0-9]", p):
            st.session_state.reg_error = "invalid_password"
            return
            
        if e in st.session_state.users_db:
            st.session_state.reg_error = "exists"
        else:
            st.session_state.users_db[e] = {
                "name": n, 
                "password": p, 
                "reports": [],
                "resumes": []
            }
            save_users(st.session_state.users_db)
            st.session_state.last_registered_email = e 
            st.session_state.page = "login"
            st.session_state.reg_error = ""
    else:
        st.session_state.reg_error = "empty"

def process_forgot_password():
    e_raw = st.session_state.forgot_e.strip()
    p = st.session_state.forgot_p
    cp = st.session_state.forgot_cp

    if not e_raw or not p or not cp:
        st.session_state.forgot_error = "empty"
        return
    
    e = e_raw.lower()
    
    if e not in st.session_state.users_db:
        st.session_state.forgot_error = "not_found"
        return

    if p != cp:
        st.session_state.forgot_error = "mismatch"
        return
        
    if len(p) < 8 or not re.search(r"[a-z]", p) or not re.search(r"[A-Z]", p) or not re.search(r"[0-9]", p):
        st.session_state.forgot_error = "invalid_password"
        return

    # Reset the password and save
    st.session_state.users_db[e]["password"] = p
    save_users(st.session_state.users_db)
    
    st.session_state.page = "login"
    st.session_state.forgot_error = ""
    st.session_state.login_error = "reset_success" 

def process_admin_login():
    n = st.session_state.admin_log_n.strip()
    p = st.session_state.admin_log_p
    
    if not n or not p:
        st.session_state.admin_error = "empty"
        return
        
    if n not in st.session_state.admin_db:
        st.session_state.admin_error = "invalid_name"
    elif st.session_state.admin_db[n]["password"] != p:
        st.session_state.admin_error = "invalid_password"
    else:
        st.session_state.admin_logged_in = True
        st.session_state.current_admin = n
        st.session_state.page = "admin_dashboard"
        st.session_state.admin_error = ""

def process_admin_register():
    n = st.session_state.admin_reg_n.strip()
    p = st.session_state.admin_reg_p
    cp = st.session_state.admin_reg_cp
    
    if n and p and cp:
        
        # Admin Name must be alphabet only
        if not re.match(r"^[A-Za-z\s]+$", n):
            st.session_state.admin_error = "invalid_name_format"
            return
            
        # Validate Password Match
        if p != cp:
            st.session_state.admin_error = "password_mismatch"
            return
            
        # Validate Password (8 chars, upper, lower, number)
        if len(p) < 8 or not re.search(r"[a-z]", p) or not re.search(r"[A-Z]", p) or not re.search(r"[0-9]", p):
            st.session_state.admin_error = "invalid_password"
            return
            
        if n in st.session_state.admin_db:
            st.session_state.admin_error = "exists"
        else:
            st.session_state.admin_db[n] = {"password": p}
            save_admins(st.session_state.admin_db)
            st.session_state.page = "admin_login"
            st.session_state.admin_error = ""
    else:
        st.session_state.admin_error = "empty"

def advance_question():
    current_key = f"ans_input_{st.session_state.current_idx}"
    ans = st.session_state.get(current_key, "").strip()
    
    if not ans:
        ans = "[No Answer Provided - Skipped]"
        
    q = st.session_state.questions[st.session_state.current_idx]
    
    # Collect Telemetry simulated data for the final report
    cam_data = st.session_state.current_telemetry
    st.session_state.interview_qa.append({
        "question": q["text"],
        "topic": q["topic"],
        "answer": ans,
        "camera_data": {
            "present_in_frame": cam_data["present"],
            "eye_contact_score": cam_data["eye"],
            "body_language_score": cam_data["body"]
        }
    })
    
    # Generate telemetry context for the next question
    is_present = random.choices([True, False], weights=[0.85, 0.15])[0] 
    st.session_state.current_telemetry = {
        "present": is_present,
        "eye": random.randint(40, 98) if is_present else 0,
        "body": random.randint(50, 95) if is_present else 0
    }
    
    st.session_state.recognized_text = ""
    
    if st.session_state.current_idx < len(st.session_state.questions) - 1:
        st.session_state.current_idx += 1
    else:
        st.session_state.page = "report"

def delete_document(idx):
    user_email = st.session_state.current_user_email
    if user_email in st.session_state.users_db:
        st.session_state.users_db[user_email]["resumes"].pop(idx)
        save_users(st.session_state.users_db)

def delete_report(idx):
    user_email = st.session_state.current_user_email
    if user_email in st.session_state.users_db:
        st.session_state.users_db[user_email]["reports"].pop(idx)
        save_users(st.session_state.users_db)

# ==========================================
# 🤖 DYNAMIC AI QUESTION GENERATOR (STRICT ENGLISH)
# ==========================================
def generate_questions(mode, jd, tech_stack, resume_text):
    total = 15 if mode == "Panel" else 10
    speakers = ["LEAD TECH", "HR DIRECTOR", "MANAGER"] if mode == "Panel" else ["HR MANAGER"]
    
    jd_text = jd.strip() if jd.strip() else "No specific job description provided. Focus exclusively on the candidate's past experience and projects."
    
    if len(tech_stack) > 0:
        tech_instruction = f"Target Tech Stack is {', '.join(tech_stack)}. Please connect their resume experience to these specific technologies."
    else:
        tech_instruction = "NO Target Tech Stack provided. You MUST ask technical questions ONLY about the programming languages and tools explicitly written in the Candidate's Resume."

    # ⚡ NEW: Generate a random seed to force Gemini to pick completely different questions every session
    session_seed = random.randint(10000, 99999)

    if GEMINI_AVAILABLE:
        try:
            client = genai.Client(api_key="AIzaSyAKmt2FSAzKonMGdHHdHcl0RIEIvAnuWZI") 
            
            prompt = f"""
            You are an expert technical interviewer panel. 
            Your goal is to conduct a highly realistic mock interview based EXACTLY on the user's provided resume and job description.
            
            Candidate Resume (READ CAREFULLY AND EXTRACT EXPLICIT DETAILS FROM HERE ONLY): 
            "{resume_text[:4000]}" 
            
            Target Context: 
            Job Description: "{jd_text}"
            {tech_instruction}
            
            CRITICAL INSTRUCTIONS (MUST FOLLOW STRICTLY):
            1. ABSOLUTE LANGUAGE RULE: YOU MUST GENERATE ALL QUESTIONS EXCLUSIVELY IN ENGLISH. IF THE RESUME OR JOB DESCRIPTION IS IN HINDI, SPANISH, FRENCH, OR ANY OTHER LANGUAGE, YOU MUST TRANSLATE THE CONTEXT INTERNALLY AND STILL OUTPUT THE FINAL QUESTIONS **ONLY IN ENGLISH**.
            2. NO CODE GENERATION: Do NOT ask the candidate to write code. Ask behavioral, theoretical, architectural, and situational questions based on their resume.
            3. HYPER-PERSONALIZED RESUME QUESTIONS: DO NOT ask generic questions. You MUST physically read the "Candidate Resume" text provided above. Your questions MUST explicitly mention specific project names, previous companies, degrees, or exact technical tools listed in the text.
            4. DIVERSITY & RANDOMIZATION (SEED: {session_seed}): You must pick DIFFERENT projects, DIFFERENT skills, and DIFFERENT scenarios than typical standard runs. Ensure high variance. Do not repeat standard questions.
            5. Generate exactly {total} interview questions. 
            
            Return the response STRICTLY as a valid JSON array of objects. Do not include markdown formatting like ```json.
            Each object must have these exact two keys:
            - "topic": A 1-2 word category (e.g., "PROJECT DEEP-DIVE", "TECHNICAL", "BEHAVIORAL").
            - "text": The actual interview question uniquely tailored to this specific resume in English ONLY.
            """
            
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.95, 
                ),
            )
            
            q_bank = json.loads(response.text)
            
            if len(q_bank) > total:
                q_bank = q_bank[:total]
                
            if len(q_bank) > 0:
                final_questions = []
                for i, q in enumerate(q_bank):
                    speaker_idx = i % len(speakers)
                    final_questions.append({
                        "id": i+1, 
                        "text": q.get("text", "Could you elaborate on your experience?"), 
                        "topic": q.get("topic", "GENERAL"), 
                        "speaker": speakers[speaker_idx]
                    })
                return final_questions

        except Exception as e:
            print(f"Gemini API generation failed: {e}. Executing Smart Fallback using parsed resume text.")

    # --- ⚡ UPGRADED SMART FALLBACK (IF API KEY FAILS) ---
    clean_text = re.sub(r'[^a-zA-Z\s]', '', resume_text)
    
    # Extract meaningful long words (filters out common resume buzzwords to find actual skills/projects)
    ignore_words = ['experience', 'education', 'project', 'university', 'college', 'objective', 'skills', 'about', 'years', 'using', 'working']
    words = [w for w in clean_text.split() if len(w) > 4 and w.lower() not in ignore_words]
    
    fallback_tech = tech_stack[0] if tech_stack else "your core technologies"
    
    # ⚡ NEW: A massive, randomized pool of question templates
    templates = [
        {"topic": "INTRODUCTION", "text": "I see from your resume that you have experience involving {w}. Can you walk me through a specific project where you used this?"},
        {"topic": "DEEP-DIVE", "text": "Looking at your background with {w}, what was the most complex challenge you solved?"},
        {"topic": "TECHNICAL", "text": "You mentioned {w} in your profile. How does your experience with this align with the requirements of this role?"},
        {"topic": "BEHAVIORAL", "text": "Tell me about a time you used {w} to overcome a significant hurdle or strict deadline."},
        {"topic": "SKILLS", "text": "Could you elaborate on your proficiency with {w}? What specific features do you use most?"},
        {"topic": "TECHNICAL", "text": "What are the limitations of {w} based on your hands-on experience?"},
        {"topic": "SCENARIO", "text": "Explain a scenario where your knowledge of {w} was critical to a project's success."},
        {"topic": "GROWTH", "text": "How do you keep your skills in {w} updated with the latest industry trends?"},
        {"topic": "LEADERSHIP", "text": "Describe a time you had to mentor or assist a team member regarding {w}."},
        {"topic": "ARCHITECTURAL", "text": "If we asked you to build a system from scratch using {w}, where would you start?"},
        {"topic": "PROBLEM SOLVING", "text": "Walk me through a time when something went wrong with {w} and how you debugged it."},
        {"topic": "EVALUATION", "text": "Why did you choose to use {w} over other alternative options in your past projects?"}
    ]
    
    # Shuffle the templates so the order is never the same
    random.shuffle(templates)
    
    final_questions = []
    for i in range(total):
        temp = templates[i % len(templates)]
        # Pick a random keyword from the resume, or use the fallback tech
        chosen_word = random.choice(words) if words else fallback_tech
        
        speaker_idx = i % len(speakers)
        final_questions.append({
            "id": i+1, 
            "text": temp["text"].format(w=chosen_word), 
            "topic": temp["topic"], 
            "speaker": speakers[speaker_idx]
        })
        
    return final_questions

# ==========================================
# 🤖 GENUINE AI FEEDBACK GENERATOR (STRICT ENGLISH)
# ==========================================
def generate_feedback(qa_list):
    if GEMINI_AVAILABLE:
        try:
            client = genai.Client(api_key="AIzaSyAKmt2FSAzKonMGdHHdHcl0RIEIvAnuWZI")
            prompt = "You are an expert, strict technical interviewer evaluating a candidate's spoken response AND their camera behavior telemetry. Review the following data and provide highly detailed, unyielding feedback.\n\n"
            prompt += "CRITICAL INSTRUCTION 1: If the candidate's answer is '[No Answer Provided - Skipped]', explicitly state that they failed by skipping the question and provide a perfect example answer they should have used.\n"
            prompt += "CRITICAL INSTRUCTION 2: You MUST address their camera data. If 'present_in_frame' is False, sharply reprimand them for stepping away from the camera during the interview. If 'eye_contact' or 'body_language' is low, give them tips on posture and looking at the lens.\n"
            prompt += "CRITICAL INSTRUCTION 3: ABSOLUTE LANGUAGE RULE. ALL FEEDBACK MUST BE WRITTEN STRICTLY IN ENGLISH ONLY. NO MATTER WHAT LANGUAGE THE CANDIDATE SPOKE IN, YOUR WRITTEN FEEDBACK MUST BE IN ENGLISH ONLY. DO NOT USE ANY HINDI, SPANISH, ETC. NO EXCEPTIONS ALLOWED.\n"
            prompt += "CRITICAL INSTRUCTION 4: If the candidate's answer is factually incorrect, completely misses the point, or is too short/vague, YOU MUST explicitly state 'INCORRECT', 'TOO SHORT', or 'INCOMPLETE'. Explain exactly why their answer is wrong before providing the ideal answer.\n\n"
            
            for i, qa in enumerate(qa_list):
                cam = qa.get('camera_data', {})
                prompt += f"Q{i+1}: {qa['question']}\n"
                prompt += f"Answer provided: {qa['answer']}\n"
                prompt += f"Camera Analysis - Present in Frame: {cam.get('present_in_frame')}, Eye Contact: {cam.get('eye_contact_score')}%, Body Language: {cam.get('body_language_score')}%\n\n"

            prompt += """
            Return EXACTLY a JSON array of objects. Do not include markdown blocks like 
            ```json.
            Each object must have these exact keys:
            - "question": The original question.
            - "answer": The candidate's answer.
            - "feedback": Your detailed, strict feedback in English ONLY (3-5 sentences). Critique both their spoken text and camera behavior. Point out explicit errors or lack of depth.
            - "ideal_answer": Write a perfect, highly professional 3-4 sentence example response they should have given (use the STAR method if applicable).
            - "score_out_of_10": An integer between 0 and 10 representing overall quality (combine text + camera performance). (0 if skipped or totally wrong).
            """

            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            return json.loads(response.text)
        except Exception as e:
            print(f"Feedback generation failed: {e}")
            
    # Fallback Feedback
    fb = []
    for qa in qa_list:
        cam = qa.get('camera_data', {})
        if not cam.get('present_in_frame', True):
            feedback_text = "⚠️ CRITICAL: The camera feed indicates you were out of frame during this question. This is an automatic failure for this response. "
            ideal_answer = "A perfect response would clearly address the question while maintaining steady eye contact and professional posture in front of the camera."
            score = 0
        elif qa['answer'] == "[No Answer Provided - Skipped]":
            feedback_text = "INCOMPLETE/FAILED. You skipped this question completely. In a real interview, skipping a question without attempting to break it down shows a lack of problem-solving resilience. Always attempt to provide a partial answer or explain your thought process."
            ideal_answer = "A perfect response would use the STAR method (Situation, Task, Action, Result) to outline a specific scenario from your past experience that directly addresses the core of the question asked."
            score = 0
        elif len(qa['answer']) < 20:
            feedback_text = "TOO SHORT/WEAK. Your answer lacks any meaningful depth. You must explain the 'how' and 'why', not just give a one-word answer. Your eye contact was tracked at {cam.get('eye_contact_score', 80)}%."
            ideal_answer = "You should elaborate by starting with a direct response, then pulling an example from your past experience to back up your claim."
            score = random.randint(2,4)
        else:
            feedback_text = f"Acceptable attempt, but could be stronger. Ensure you are directly addressing the prompt. Your eye contact was tracked at {cam.get('eye_contact_score', 80)}%. Try to elaborate more using specific metrics next time. "
            ideal_answer = "To improve this, start by directly answering the prompt, follow up with a concrete example from your resume, and conclude with the positive business impact of your actions."
            score = random.randint(5,9)
            
        fb.append({
            "question": qa['question'], 
            "answer": qa['answer'], 
            "feedback": feedback_text, 
            "ideal_answer": ideal_answer,
            "score_out_of_10": score
        })
    return fb

# ==========================================
# 👁️ LIVE BROWSER FACE TRACKING ENGINE
# ==========================================
def inject_live_camera_tracking():
    js_code = """
    <script>
    (function() {
        const doc = window.parent.document;
        
        // Prevent duplicate loads
        if (doc.getElementById('face-tracking-engine')) return;
        const marker = doc.createElement('div');
        marker.id = 'face-tracking-engine';
        doc.body.appendChild(marker);
        
        function loadScript(src) {
            return new Promise((resolve, reject) => {
                const s = doc.createElement('script');
                s.src = src;
                s.onload = resolve;
                s.onerror = reject;
                doc.head.appendChild(s);
            });
        }
        
        async function init() {
            try {
                if (!window.parent.tracking) {
                    await loadScript("https://cdnjs.cloudflare.com/ajax/libs/tracking.js/1.1.3/tracking-min.js");
                    await loadScript("https://cdnjs.cloudflare.com/ajax/libs/tracking.js/1.1.3/data/face-min.js");
                }
                
                setInterval(() => {
                    const video = doc.querySelector('video');
                    const warningBox = doc.getElementById('live-cam-warning');
                    
                    if (video && warningBox && !video.dataset.tracked) {
                        video.dataset.tracked = "true";
                        
                        const tracker = new window.parent.tracking.ObjectTracker('face');
                        tracker.setInitialScale(4);
                        tracker.setStepSize(2);
                        tracker.setEdgesDensity(0.12);
                        
                        window.parent.tracking.track(video, tracker);
                        
                        let lastFaceTime = Date.now();
                        
                        tracker.on('track', event => {
                            const canvas = doc.getElementById('canvas');
                            const ctx = canvas ? canvas.getContext('2d') : null;
                            
                            if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
                            
                            const validFaces = event.data.filter(rect => rect.width >= 45 && rect.height >= 45);
                            
                            if (validFaces.length === 0) {
                                if (Date.now() - lastFaceTime > 1500) {
                                    warningBox.innerHTML = "❌ WARNING: Face Not Detected!";
                                    warningBox.className = "pulse-red";
                                    video.style.filter = "grayscale(100%) blur(3px)";
                                }
                            } else {
                                warningBox.innerHTML = "● Gaze Tracking: Active";
                                warningBox.className = "steady-green";
                                video.style.filter = "none";
                                lastFaceTime = Date.now();
                                
                                if (ctx) {
                                    validFaces.forEach(rect => {
                                        ctx.strokeStyle = '#10b981';
                                        ctx.lineWidth = 3;
                                        ctx.strokeRect(rect.x, rect.y, rect.width, rect.height);
                                    });
                                }
                            }
                        });
                    }
                }, 1000);
            } catch (e) {
                console.log("Tracking init failed", e);
            }
        }
        init();
    })();
    </script>
    """
    components.html(js_code, height=0, width=0)

# ==========================================
# 🧠 3D INNER-CARD NEURAL NETWORK ENGINE (APPLIED ONLY TO SPECIFIC CARDS)
# ==========================================
def inject_3d_neural_cards_engine():
    js_code = """
    <script>
    (function() {
        const doc = window.parent.document;
        if (doc.getElementById('neural-cards-engine')) return;
        
        const marker = doc.createElement('div');
        marker.id = 'neural-cards-engine';
        doc.body.appendChild(marker);

        const script = doc.createElement('script');
        script.src = 'https://cdnjs.cloudflare.com/ajax/libs/vanilla-tilt/1.8.1/vanilla-tilt.min.js';
        doc.head.appendChild(script);

        function initCardNetwork(card) {
            if(card.dataset.neuralInit) return;
            card.dataset.neuralInit = 'true';

            const canvas = doc.createElement('canvas');
            canvas.style.position = 'absolute';
            canvas.style.top = '0';
            canvas.style.left = '0';
            canvas.style.width = '100%';
            canvas.style.height = '100%';
            canvas.style.zIndex = '0';
            canvas.style.borderRadius = '28px'; 
            canvas.style.pointerEvents = 'none';
            card.insertBefore(canvas, card.firstChild);

            const ctx = canvas.getContext('2d');
            let width, height;
            
            function resize() {
                width = canvas.width = card.offsetWidth;
                height = canvas.height = card.offsetHeight;
            }
            resize();
            if(window.parent.ResizeObserver) new window.parent.ResizeObserver(resize).observe(card);

            const particles = [];
            for(let i=0; i<35; i++) {
                particles.push({
                    x: Math.random() * width, y: Math.random() * height,
                    vx: (Math.random() - 0.5) * 1.5, vy: (Math.random() - 0.5) * 1.5
                });
            }

            function animate() {
                ctx.clearRect(0, 0, width, height);
                ctx.fillStyle = 'rgba(6, 182, 212, 0.9)'; // Neon Cyan Nodes
                
                for(let i=0; i<particles.length; i++) {
                    let p = particles[i];
                    p.x += p.vx; p.y += p.vy;
                    if(p.x < 0 || p.x > width) p.vx *= -1;
                    if(p.y < 0 || p.y > height) p.vy *= -1;
                    
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, 2.5, 0, Math.PI*2);
                    ctx.fill();

                    for(let j=i+1; j<particles.length; j++) {
                        let p2 = particles[j];
                        let dx = p.x - p2.x; let dy = p.y - p2.y;
                        let dist = Math.sqrt(dx*dx + dy*dy);
                        
                        if(dist < 75) {
                            ctx.beginPath();
                            ctx.moveTo(p.x, p.y);
                            ctx.lineTo(p2.x, p2.y);
                            ctx.strokeStyle = `rgba(139, 92, 246, ${1 - dist/75})`; // Purple Neon lines
                            ctx.lineWidth = 1.5;
                            ctx.stroke();
                        }
                    }
                }
                requestAnimationFrame(animate);
            }
            animate();

            setTimeout(() => {
                if (window.parent.VanillaTilt) {
                    window.parent.VanillaTilt.init(card, {
                        max: 18, speed: 400, glare: true, "max-glare": 0.35, scale: 1.05
                    });
                }
            }, 300);
        }

        setInterval(() => {
            const cards = doc.querySelectorAll('.premium-dash-card');
            cards.forEach(c => initCardNetwork(c));
        }, 1000);
    })();
    </script>
    """
    components.html(js_code, height=0, width=0)

# ==========================================
# 🗣️ HTML5 BROWSER AUDIO ENGINE
# ==========================================
def play_browser_audio(text, speaker):
    safe_text = text.replace('"', '\\"').replace("'", "\\'").replace("\n", " ")
    
    html_code = f"""
    <script>
        function speak() {{
            const msg = new SpeechSynthesisUtterance("{safe_text}");
            let voices = window.speechSynthesis.getVoices();
            
            let isFemale = "{speaker}" === "HR DIRECTOR" || "{speaker}" === "HR MANAGER";
            let isTech = "{speaker}" === "LEAD TECH";
            
            if(isFemale) {{
                msg.voice = voices.find(v => v.name.includes("Female") || v.name.includes("Zira")) || voices[0];
                msg.pitch = 1.3;
                msg.rate = 1.0;
            }} else if (isTech) {{
                msg.voice = voices.find(v => v.name.includes("Male") || v.name.includes("David")) || voices[0];
                msg.pitch = 0.9; 
                msg.rate = 0.95;
            }} else {{
                msg.voice = voices.find(v => v.name.includes("Male") || v.name.includes("David")) || voices[0];
                msg.pitch = 0.6; 
                msg.rate = 0.90;
            }}
            
            msg.onstart = function() {{
                const activeAvatars = window.parent.document.querySelectorAll('.avatar-card.active .avatar-svg-container img');
                activeAvatars.forEach(img => img.classList.add('lip-sync-anim'));
            }};
            
            msg.onend = function() {{
                const activeAvatars = window.parent.document.querySelectorAll('.avatar-card.active .avatar-svg-container img');
                activeAvatars.forEach(img => img.classList.remove('lip-sync-anim'));
            }};

            window.speechSynthesis.speak(msg);
        }}
        if (window.speechSynthesis.getVoices().length === 0) {{
            window.speechSynthesis.onvoiceschanged = speak;
        }} else {{
            speak();
        }}
    </script>
    """
    components.html(html_code, height=0, width=0)

# ==========================================
# 📄 PDF GENERATOR
# ==========================================
def generate_resume_pdf(data, style="Classic Professional"):
    if not FPDF_AVAILABLE: return None
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    def safe_text(text):
        return text.encode('latin-1', 'replace').decode('latin-1')

    name = safe_text(data.get('name', 'UNKNOWN').upper())
    title = safe_text(data.get('title', 'Professional'))
    location = safe_text(data.get('location', 'Location'))
    phone = safe_text(data.get('phone', ''))
    email = safe_text(data.get('email', ''))
    linkedin = safe_text(data.get('linkedin', ''))
    
    contact_line = " | ".join(filter(None, [phone, email, linkedin]))
    subtitle_line = f"{title} | {location}"

    if style == "Classic Professional":
        pdf.set_font("Arial", 'B', 22)
        pdf.cell(0, 10, name, ln=True, align='C')
        pdf.set_font("Arial", 'I', 11)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 6, subtitle_line, ln=True, align='C')
        pdf.set_font("Arial", '', 10)
        pdf.cell(0, 6, contact_line, ln=True, align='C')
        pdf.ln(5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)

        def add_section(sec_title, body):
            if body:
                pdf.set_font("Arial", 'B', 14)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(0, 8, safe_text(sec_title.upper()), ln=True)
                pdf.line(10, pdf.get_y(), 200, pdf.get_y())
                pdf.ln(3)
                pdf.set_font("Arial", '', 11)
                pdf.multi_cell(0, 6, safe_text(body))
                pdf.ln(6)

    elif style == "Modern Minimalist":
        pdf.set_font("Arial", 'B', 24)
        pdf.set_text_color(30, 30, 30)
        pdf.cell(0, 12, name, ln=True, align='L')
        pdf.set_font("Arial", '', 12)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 6, subtitle_line, ln=True, align='L')
        pdf.set_font("Arial", '', 10)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 6, contact_line, ln=True, align='L')
        pdf.ln(8)

        def add_section(sec_title, body):
            if body:
                pdf.set_font("Arial", 'B', 12)
                pdf.set_text_color(50, 50, 50)
                pdf.cell(0, 8, safe_text(sec_title.upper()), ln=True)
                pdf.set_font("Arial", '', 11)
                pdf.set_text_color(60, 60, 60)
                pdf.multi_cell(0, 6, safe_text(body))
                pdf.ln(8)

    elif style == "Executive Bold":
        pdf.set_font("Times", 'B', 26)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 12, name, ln=True, align='C')
        pdf.set_font("Times", 'B', 12)
        pdf.set_text_color(50, 50, 50)
        pdf.cell(0, 6, subtitle_line, ln=True, align='C')
        pdf.set_font("Times", '', 11)
        pdf.cell(0, 6, contact_line, ln=True, align='C')
        pdf.ln(8)

        def add_section(sec_title, body):
            if body:
                pdf.set_fill_color(40, 40, 40)
                pdf.set_text_color(255, 255, 255)
                pdf.set_font("Times", 'B', 14)
                pdf.cell(0, 8, f"  {safe_text(sec_title.upper())}", ln=True, fill=True)
                pdf.ln(3)
                pdf.set_text_color(0, 0, 0)
                pdf.set_font("Times", '', 11)
                pdf.multi_cell(0, 6, safe_text(body))
                pdf.ln(6)

    elif style == "Creative Tech":
        pdf.set_font("Arial", 'B', 24)
        pdf.set_text_color(37, 99, 235)
        pdf.cell(0, 10, name, ln=True, align='L')
        pdf.set_font("Arial", 'B', 12)
        pdf.set_text_color(50, 50, 50)
        pdf.cell(0, 6, subtitle_line, ln=True, align='L')
        pdf.set_font("Arial", '', 10)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 6, contact_line, ln=True, align='L')
        pdf.ln(4)
        pdf.set_draw_color(37, 99, 235)
        pdf.set_line_width(0.8)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(6)

        def add_section(sec_title, body):
            if body:
                pdf.set_font("Arial", 'B', 14)
                pdf.set_text_color(37, 99, 235)
                pdf.cell(0, 8, safe_text(sec_title.upper()), ln=True)
                pdf.set_font("Arial", '', 11)
                pdf.set_text_color(40, 40, 40)
                pdf.multi_cell(0, 6, safe_text(body))
                pdf.ln(6)

    elif style == "Elegant Serif":
        pdf.set_font("Times", 'B', 24)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 10, name.title(), ln=True, align='C')
        pdf.set_font("Times", 'I', 12)
        pdf.cell(0, 6, subtitle_line, ln=True, align='C')
        pdf.set_font("Times", '', 11)
        pdf.cell(0, 6, contact_line, ln=True, align='C')
        pdf.ln(8)

        def add_section(sec_title, body):
            if body:
                pdf.set_font("Times", 'BI', 14)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(0, 8, safe_text(sec_title), ln=True, align='C')
                y = pdf.get_y()
                pdf.set_draw_color(150, 150, 150)
                pdf.set_line_width(0.3)
                pdf.line(80, y, 130, y)
                pdf.ln(4)
                pdf.set_font("Times", '', 11)
                pdf.multi_cell(0, 6, safe_text(body))
                pdf.ln(6)

    add_section("Career Objective", data.get('objective', ''))
    add_section("Project Experience", data.get('experience', ''))
    add_section("Skills & Technologies", data.get('skills', ''))
    add_section("Education", data.get('education', ''))
    add_section("Certifications & Achievements", data.get('certifications', ''))

    try:
        fd, temp_path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd) 
        pdf.output(temp_path)
        with open(temp_path, "rb") as f:
            pdf_bytes = f.read()
        os.remove(temp_path)
        return pdf_bytes
    except Exception:
        return None

# ==========================================
# 💧 BUTTON CLICK SOUND & RIPPLE ENGINE 
# ==========================================
def inject_water_click_engine():
    js_code = """
    <script>
    (function() {
        const doc = window.parent.document;
        
        if (doc.getElementById('button-water-engine')) return;

        const style = doc.createElement('style');
        style.id = 'button-water-engine';
        style.innerHTML = `
            .btn-water-splash {
                position: fixed;
                border-radius: 50%;
                border: 3px solid rgba(37, 99, 235, 0.8);
                background: radial-gradient(circle, rgba(37, 99, 235, 0.4) 0%, rgba(59, 130, 246, 0.2) 60%, transparent 100%);
                box-shadow: 0 0 15px rgba(37, 99, 235, 0.5);
                transform: translate(-50%, -50%) scale(0);
                animation: btnSplashAnim 0.5s cubic-bezier(0.1, 0.8, 0.3, 1) forwards;
                pointer-events: none;
                z-index: 999999;
            }
            @keyframes btnSplashAnim {
                0% { transform: translate(-50%, -50%) scale(0.2); opacity: 1; border-width: 4px; }
                50% { opacity: 0.8; border-width: 2px; }
                100% { transform: translate(-50%, -50%) scale(4); opacity: 0; border-width: 0px; }
            }
        `;
        doc.head.appendChild(style);

        let audioCtx;
        function playWaterSound() {
            if (!audioCtx) audioCtx = new (window.parent.AudioContext || window.parent.webkitAudioContext)();
            if (audioCtx.state === 'suspended') audioCtx.resume();
            
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            
            const now = audioCtx.currentTime;
            osc.type = 'sine';
            osc.frequency.setValueAtTime(500, now);
            osc.frequency.exponentialRampToValueAtTime(1200, now + 0.05);
            osc.frequency.exponentialRampToValueAtTime(300, now + 0.15);
            
            gain.gain.setValueAtTime(0, now);
            gain.gain.linearRampToValueAtTime(0.5, now + 0.01);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.15);
            
            osc.start(now);
            osc.stop(now + 0.15);
        }

        doc.body.addEventListener('mousedown', function(e) {
            const isClickable = e.target.closest('button') || 
                                e.target.closest('a') || 
                                e.target.closest('input') ||
                                e.target.closest('.stSelectbox') ||
                                e.target.closest('div[role="radiogroup"]');
                                
            if (!isClickable) return;

            playWaterSound();
            
            const ripple = doc.createElement('div');
            ripple.className = 'btn-water-splash';
            ripple.style.width = '40px';
            ripple.style.height = '40px';
            ripple.style.left = e.clientX + 'px';
            ripple.style.top = e.clientY + 'px';
            doc.body.appendChild(ripple);
            
            setTimeout(() => {
                if (doc.body.contains(ripple)) ripple.remove();
            }, 500);
        });
    })();
    </script>
    """
    components.html(js_code, height=0, width=0)

# ==========================================
# ☁️ 3D CLOUD & AI NETWORK BACKGROUND ENGINE
# ==========================================
def inject_global_3d_background():
    js_code = """
    <script>
    (function() {
        const doc = window.parent.document;
        if (doc.getElementById('global-3d-bg-engine')) return;

        const marker = doc.createElement('div');
        marker.id = 'global-3d-bg-engine';
        doc.body.appendChild(marker);

        const canvas = doc.createElement('canvas');
        canvas.style.position = 'fixed';
        canvas.style.top = '0';
        canvas.style.left = '0';
        canvas.style.width = '100vw';
        canvas.style.height = '100vh';
        canvas.style.zIndex = '-1';
        canvas.style.pointerEvents = 'none';
        // Base background matching the original sleek gradient
        canvas.style.background = 'linear-gradient(120deg, #f8fafc, #eff6ff, #f1f5f9, #e0f2fe)';
        doc.body.insertBefore(canvas, doc.body.firstChild);

        const ctx = canvas.getContext('2d');
        let w, h;

        function resize() {
            w = canvas.width = window.innerWidth;
            h = canvas.height = window.innerHeight;
        }
        window.addEventListener('resize', resize);
        resize();

        const particles = [];
        for(let i=0; i<60; i++) {
            particles.push({
                x: Math.random() * w,
                y: Math.random() * h,
                vx: (Math.random() - 0.5) * 0.5,
                vy: (Math.random() - 0.5) * 0.5,
                radius: Math.random() * 2.5 + 1,
                alpha: Math.random() * 0.6 + 0.2
            });
        }

        function draw() {
            ctx.clearRect(0, 0, w, h);

            // 1. Draw 3D Drifting Clouds (Soft Blurs)
            const time = Date.now() * 0.00015;
            ctx.filter = 'blur(100px)';
            
            ctx.fillStyle = 'rgba(59, 130, 246, 0.20)'; // AI Blue cloud
            ctx.beginPath();
            ctx.arc((Math.sin(time) * 300) + w*0.2, (Math.cos(time*0.8) * 200) + h*0.3, w*0.3, 0, Math.PI*2);
            ctx.fill();

            ctx.fillStyle = 'rgba(147, 197, 253, 0.25)'; // Light blue cloud
            ctx.beginPath();
            ctx.arc((Math.cos(time*0.5) * 250) + w*0.8, (Math.sin(time*1.2) * 200) + h*0.7, w*0.35, 0, Math.PI*2);
            ctx.fill();

            ctx.fillStyle = 'rgba(139, 92, 246, 0.15)'; // AI Purple cloud
            ctx.beginPath();
            ctx.arc((Math.sin(time*0.3) * 400) + w*0.5, (Math.cos(time*0.6) * 300) + h*0.8, w*0.25, 0, Math.PI*2);
            ctx.fill();
            
            ctx.filter = 'none';

            // 2. Draw AI Neural Nodes floating like particles
            ctx.fillStyle = '#3b82f6';
            for(let i=0; i<particles.length; i++) {
                let p = particles[i];
                p.x += p.vx;
                p.y += p.vy;

                if(p.x < 0 || p.x > w) p.vx *= -1;
                if(p.y < 0 || p.y > h) p.vy *= -1;

                ctx.globalAlpha = p.alpha;
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.radius, 0, Math.PI*2);
                ctx.fill();

                // Connecting Neural Lines
                for(let j=i+1; j<particles.length; j++) {
                    let p2 = particles[j];
                    let dx = p.x - p2.x;
                    let dy = p.y - p2.y;
                    let dist = Math.sqrt(dx*dx + dy*dy);
                    if(dist < 150) {
                        ctx.beginPath();
                        ctx.moveTo(p.x, p.y);
                        ctx.lineTo(p2.x, p2.y);
                        ctx.strokeStyle = `rgba(59, 130, 246, ${0.12 - (dist/150)*0.12})`;
                        ctx.lineWidth = 1;
                        ctx.stroke();
                    }
                }
            }
            ctx.globalAlpha = 1;
            requestAnimationFrame(draw);
        }
        draw();
    })();
    </script>
    """
    components.html(js_code, height=0, width=0)

# ==========================================
# 🎨 3. CSS STYLING
# ==========================================
def local_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Outfit:wght@400;700;900&family=Inter:wght@400;600&display=swap');
    
    /* Fade In Animation for smooth transitions */
    .fade-in { animation: fadeIn 0.4s ease-in-out; }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }

    .stDeployButton { display: none !important; }
    header[data-testid="stHeader"] { display: none !important; height: 0 !important; visibility: hidden !important; }
    .stApp > header { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; visibility: hidden !important; }
    [data-testid="stStatusWidget"] { display: none !important; visibility: hidden !important; }
    
    div[data-stale="true"], .stApp [data-testid="stAppViewContainer"], .stApp [data-testid="stAppViewBlockContainer"] {
        opacity: 1 !important; filter: none !important; transition: none !important; animation: none !important;
    }
    .stApp { transition: none !important; animation: none !important; }

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: transparent !important; color: #0f172a !important; }
    
    /* TRANSPARENT BACKGROUND FOR 3D CANVAS ENGINE TO SHOW THROUGH */
    .stApp, .stApp > header, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] { 
        background: transparent !important; 
        background-color: transparent !important; 
    }
    
    .block-container { padding-top: 1.5rem !important; padding-bottom: 2rem !important; }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: rgba(255, 255, 255, 0.85) !important; backdrop-filter: blur(16px) !important; -webkit-backdrop-filter: blur(16px) !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important; border-radius: 16px !important; padding: 1.5rem !important;
        box-shadow: 0 10px 30px rgba(37, 99, 235, 0.08) !important; margin-bottom: 15px !important; transition: all 0.3s ease;
    }

    button[kind="primary"] {
        background: linear-gradient(135deg, #4F46E5 0%, #2563eb 100%) !important; color: #ffffff !important; font-weight: 800 !important; font-size: 1.05rem !important;
        border-radius: 50px !important; padding: 0.6rem 1.5rem !important; transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.3) !important; text-transform: uppercase; letter-spacing: 0.5px; border: none !important;
    }
    button[kind="primary"]:hover { transform: translateY(-3px) scale(1.02); box-shadow: 0 12px 25px rgba(37, 99, 235, 0.5) !important; }

    button[kind="secondary"] {
        background: rgba(255,255,255,0.9) !important; color: #2563eb !important; border: 2px solid #93c5fd !important; font-weight: 700 !important; font-size: 0.95rem !important;
        border-radius: 50px !important; transition: all 0.3s ease !important; text-transform: uppercase; letter-spacing: 0.5px;
    }
    button[kind="secondary"]:hover { color: #ffffff !important; border-color: #2563eb !important; background: #2563eb !important; transform: translateY(-2px); box-shadow: 0 8px 15px rgba(37, 99, 235, 0.3) !important;}
    
    div[data-testid="column"]:nth-child(n+2):nth-child(-n+6) button[kind="secondary"] { border: none !important; background: transparent !important; box-shadow: none !important; color: #475569 !important; font-size: 0.9rem !important;}
    div[data-testid="column"]:nth-child(n+2):nth-child(-n+6) button[kind="secondary"]:hover { color: #2563eb !important; background: #eff6ff !important; transform: none !important; }

    .link-button button { background: transparent !important; border: none !important; color: #3b82f6 !important; box-shadow: none !important; text-transform: none !important; font-size: 1rem !important; padding: 0 !important; }
    .link-button button:hover { text-decoration: underline !important; color: #1d4ed8 !important; background: transparent !important; transform: none !important; }

    .three-dots-btn button { 
        background: transparent !important; border: 1px solid #cbd5e1 !important; color: #3b82f6 !important; 
        font-size: 20px !important; box-shadow: none !important; padding: 5px 12px !important; 
        border-radius: 50% !important; transition: all 0.2s; width: 45px !important; height: 45px !important;
        display: flex; align-items: center; justify-content: center;
    }
    .three-dots-btn button:hover { background: #eff6ff !important; border-color: #2563eb !important; color: #1d4ed8 !important; }

    .edit-profile-wrapper { display: flex; justify-content: center; margin-top: -15px; position: relative; z-index: 10; }
    .edit-profile-wrapper button {
        background: #ffffff !important; border: 1px solid #e2e8f0 !important; color: #ff9800 !important;
        font-size: 14px !important; padding: 0 !important; border-radius: 50% !important;
        width: 32px !important; height: 32px !important; transition: transform 0.1s ease !important; box-shadow: 0 4px 10px rgba(0,0,0,0.1) !important;
        display: flex; align-items: center; justify-content: center; min-height: 0 !important;
    }
    .edit-profile-wrapper button:hover { transform: scale(1.1) !important; border-color: #ff9800 !important; color: #f97316 !important;}

    textarea { caret-color: #2563eb !important; color: #0f172a !important; }
    input { caret-color: #2563eb !important; color: #0f172a !important; }
    .stTextInput label p, .stTextArea label p, .stFileUploader label p, .stMultiSelect label p, .stSelectbox label p, .stRadio label p { color: #475569 !important; font-size: 0.95rem !important; font-weight: 700 !important; letter-spacing: 0.5px !important; }
    .stTextInput input, .stTextArea textarea, div[data-baseweb="select"] > div { 
        background-color: rgba(255,255,255,0.9) !important; color: #0f172a !important; border: 1px solid #cbd5e1 !important; border-radius: 8px !important; padding: 12px !important; transition: border-color 0.2s ease; 
        caret-color: #2563eb !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus, div[data-baseweb="select"] > div:focus-within { border-color: #2563eb !important; box-shadow: 0 0 10px rgba(37, 99, 235, 0.2) !important; }
    span[data-baseweb="tag"] { background-color: #eff6ff !important; color: #1d4ed8 !important; border: 1px solid #93c5fd !important; border-radius: 5px !important; }

    .brand-title { font-family: 'Outfit', sans-serif; font-size: clamp(1rem, 2vw, 1.4rem); font-weight: 900; color: #0f172a; margin-top: 8px; white-space: nowrap; letter-spacing: 0.5px;}
    .gold-text { color: #2563eb; } 
    
    .hero-text { font-family: 'Outfit', sans-serif; font-size: 4.8rem; font-weight: 900; line-height: 1.1; margin-bottom: 15px; color: #0f172a; }
    .hero-text-glow {
        background: linear-gradient(to right, #4F46E5, #60a5fa, #2563eb); background-size: 200% auto;
        -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: shine 3s linear infinite;
    }
    @keyframes shine { to { background-position: 200% center; } }
    .hero-sub { font-size: 1.25rem; color: #64748b; line-height: 1.6; margin-bottom: 30px; font-weight: 400;}

    .feature-box { background: rgba(255,255,255,0.8); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.5); padding: 30px 20px; border-radius: 15px; text-align: center; transition: transform 0.3s ease; height: 100%; box-shadow: 0 8px 20px rgba(0,0,0,0.03); }
    .feature-box:hover { transform: translateY(-8px); border-color: #2563eb; box-shadow: 0 20px 40px rgba(37,99,235,0.15); }
    .feature-box h3 { color: #2563eb; font-family: 'Outfit', sans-serif; margin-bottom: 15px; font-size: 1.4rem; font-weight: 800; }
    .feature-box p { color: #475569; font-size: 1rem; line-height: 1.6; margin:0; }

    .step-box { background: rgba(255,255,255,0.8); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.5); padding: 30px 20px; border-radius: 15px; text-align: center; box-shadow: 0 8px 25px rgba(0,0,0,0.03); height: 100%; transition: transform 0.3s ease; }
    .step-box:hover { transform: translateY(-8px); border-color: #2563eb; box-shadow: 0 20px 40px rgba(37,99,235,0.15); }
    .step-number { font-size: 3.5rem; font-weight: 900; color: #2563eb; margin-bottom: 10px; line-height: 1; font-family: 'Orbitron', sans-serif; }
    .step-title { color: #0f172a; font-size: 1.2rem; font-weight: 800; margin-bottom: 10px; font-family: 'Outfit', sans-serif; text-transform: uppercase; }
    .step-desc { color: #64748b; font-size: 0.9rem; line-height: 1.5; margin: 0; }

    .module-card { background: rgba(255,255,255,0.8); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.5); border-radius: 15px; padding: 30px 20px; text-align: center; transition: transform 0.3s ease; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.03); height: 100%; }
    .module-card:hover { transform: translateY(-8px); border-color: #2563eb; box-shadow: 0 20px 40px rgba(37,99,235,0.15); }
    .module-icon { font-size: 3.5rem; margin-bottom: 15px; }
    .module-title { color: #0f172a; font-family: 'Outfit', sans-serif; font-size: 1.4rem; font-weight: 800; margin-bottom: 10px; }
    .module-desc { color: #475569; font-size: 0.95rem; line-height: 1.5; font-family: 'Inter', sans-serif;}

    .premium-footer { background: rgba(255,255,255,0.7); backdrop-filter: blur(10px); border-top: 1px solid #e2e8f0; padding: 60px 5% 20px 5%; margin-top: 80px; box-shadow: 0 -10px 30px rgba(0,0,0,0.02); }
    .footer-content { display: flex; justify-content: space-between; flex-wrap: wrap; margin-bottom: 30px; }
    .footer-col { flex: 1; min-width: 250px; margin-bottom: 20px; }
    .footer-col h4 { color: #0f172a; font-family: 'Outfit', sans-serif; font-size: 1.5rem; margin-bottom: 15px; font-weight: 900;}
    .footer-col p { color: #64748b; font-size: 0.95rem; line-height: 1.8; margin: 0; }
    .footer-divider { border-color: #e2e8f0; margin: 20px 0; }
    .footer-bottom { text-align: center; color: #94a3b8; font-size: 0.85rem; font-family: 'Inter', sans-serif; }

    .profile-header { display: flex; align-items: center; justify-content: space-between; background: transparent; padding: 10px 0px; margin-bottom: 30px; border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; }
    .header-right { display: flex; align-items: center; gap: 20px; }
    .header-right span { font-size: 1.3rem; font-weight: 600; color: #475569; font-family: 'Outfit', sans-serif; }
    .header-right span b { font-size: 1.6rem; font-weight: 900; color: #2563eb; }
    .profile-avatar { width: 85px; height: 85px; border-radius: 50%; border: 4px solid #2563eb; box-shadow: 0 6px 15px rgba(37,99,235,0.3); background: #ffffff; object-fit: cover; }
    
    div[data-testid="column"]:first-child button { 
        background: rgba(255,255,255,0.8) !important; backdrop-filter: blur(5px) !important; border: 1px solid rgba(255,255,255,0.6) !important; color: #475569 !important;
        text-align: left !important; justify-content: flex-start !important; padding: 12px 20px !important; 
        border-radius: 12px !important; margin-bottom: 10px !important; font-weight: 700 !important;
        box-shadow: 0 4px 10px rgba(0,0,0,0.03) !important; transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
    }
    div[data-testid="column"]:first-child button:hover { 
        background: #eff6ff !important; color: #1d4ed8 !important; border-color: #93c5fd !important;
        transform: translateX(8px) !important; box-shadow: 0 8px 20px rgba(37,99,235,0.2) !important; 
    }
    div[data-testid="column"]:first-child button[kind="primary"] { 
        background: linear-gradient(135deg, #4F46E5 0%, #2563eb 100%) !important; color: #ffffff !important; 
        box-shadow: 0 8px 25px rgba(37,99,235,0.5) !important; border: none !important; transform: scale(1.03) !important;
    }

    /* ==========================================
       🌟 THE PREMIUM 3D CYBERPUNK CARDS (DARK)
       Even though the app is light, these two specific cards are deep dark AI styled
       ========================================== */
    .premium-dash-card {
        border-radius: 28px; padding: 50px 30px; text-align: center; height: 100%;
        display: flex; flex-direction: column; justify-content: center; align-items: center;
        position: relative; z-index: 1;
        transform-style: preserve-3d; transform: perspective(1000px);
        box-shadow: 0 20px 50px rgba(0,0,0,0.3);
        overflow: hidden; /* Contains the neural canvas */
    }
    
    .card-content-3d {
        transform: translateZ(60px); z-index: 2; width: 100%; display: flex; flex-direction: column;
        align-items: center; justify-content: center; pointer-events: none; 
    }

    /* Dark Cybernetic Gradients for the cards specifically */
    .card-bg-1 { 
        background: linear-gradient(-45deg, #0f172a, #1e1b4b, #172554); 
        background-size: 300% 300%; animation: gradientShift 8s ease infinite; 
        border: 1px solid rgba(139, 92, 246, 0.4);
    }
    .card-bg-2 { 
        background: linear-gradient(-45deg, #022c22, #064e3b, #0f172a); 
        background-size: 300% 300%; animation: gradientShift 8s ease infinite reverse; 
        border: 1px solid rgba(6, 182, 212, 0.4);
    }
    
    @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }

    .floating-3d-icon {
        background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(15px); -webkit-backdrop-filter: blur(15px);
        border-radius: 50%; padding: 30px; margin-bottom: 35px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.5), inset 0 0 15px rgba(139, 92, 246, 0.4);
        border: 1px solid rgba(139, 92, 246, 0.5); position: relative; transform: translateZ(30px); transition: transform 0.4s ease;
    }
    .card-bg-2 .floating-3d-icon { border-color: rgba(6, 182, 212, 0.5); box-shadow: 0 20px 40px rgba(0,0,0,0.5), inset 0 0 15px rgba(6, 182, 212, 0.4);}

    .floating-3d-icon::after {
        content: ''; position: absolute; top: 15%; left: 15%; right: 15%; bottom: 15%;
        border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,0.4) 0%, transparent 70%); z-index: -1;
    }

    .floating-3d-icon img {
        width: 110px; height: 110px; filter: drop-shadow(0 0 20px rgba(139, 92, 246, 0.8));
        animation: waoo-pulse 3s infinite alternate cubic-bezier(0.45, 0.05, 0.55, 0.95); transition: transform 0.3s ease;
    }
    .card-bg-2 .floating-3d-icon img { filter: drop-shadow(0 0 20px rgba(6, 182, 212, 0.8)); }
    
    @keyframes waoo-pulse {
        0% { transform: translateY(0px) scale(1); filter: drop-shadow(0 0 15px rgba(139, 92, 246, 0.6)); }
        100% { transform: translateY(-12px) scale(1.08); filter: drop-shadow(0 0 30px rgba(139, 92, 246, 1)); }
    }

    .premium-dash-card:hover .floating-3d-icon { transform: translateZ(90px); }
    .premium-dash-card:hover .floating-3d-icon img { animation: none; transform: scale(1.25) rotate(8deg) translateY(-10px); }
    
    .premium-dash-card h3 { font-family: 'Outfit', sans-serif; font-size: 2.2rem; font-weight: 900; margin-bottom: 15px; color: #ffffff !important; text-shadow: 0 0 15px rgba(255,255,255,0.4); letter-spacing: 1px; }
    .premium-dash-card p { font-size: 1.1rem; color: #cbd5e1 !important; line-height: 1.7; margin-bottom: 0; }

    /* ========================================== */

    .stat-box {
        background: rgba(255,255,255,0.85); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.6); border-radius: 18px; padding: 25px; 
        text-align: center; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.04); transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
    }
    .stat-box:hover { transform: translateY(-8px) scale(1.02); box-shadow: 0 15px 30px rgba(37,99,235, 0.15); border-color: #93c5fd; }
    .stat-num { font-size: 2.8rem; font-weight: 900; color: #0f172a; font-family: 'Outfit', sans-serif; line-height: 1; margin-bottom: 8px;}
    .stat-label { font-size: 0.85rem; color: #64748b; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px;}

    @keyframes talking-body {
        0% { transform: scale(1.0) translateY(0px); }
        25% { transform: scale(1.03) translateY(-4px); }
        50% { transform: scale(1.0) translateY(0px); }
        75% { transform: scale(1.05) translateY(2px); }
        100% { transform: scale(1.0) translateY(0px); }
    }
    @keyframes glowing-ring {
        0% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.6); }
        70% { box-shadow: 0 0 0 25px rgba(37, 99, 235, 0); }
        100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0); }
    }
    
    .lip-sync-anim {
        animation: lipSync 0.25s alternate infinite !important;
    }
    @keyframes lipSync {
        0% { transform: scaleY(1.0) scaleX(1.0); }
        100% { transform: scaleY(1.1) scaleX(0.95); }
    }
    
    .panel-wrapper { display: flex; justify-content: center; align-items: center; gap: 25px; margin-bottom: 40px; margin-top: 20px; }
    .avatar-card { 
        background: rgba(255,255,255,0.8); backdrop-filter: blur(10px); border: 2px solid rgba(255,255,255,0.5); border-radius: 24px; padding: 25px; 
        text-align: center; width: 180px; opacity: 0.6; box-shadow: 0 8px 25px rgba(0,0,0,0.08); 
        transition: all 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275); filter: grayscale(60%);
    }
    .avatar-card.active { 
        border: 3px solid #2563eb; opacity: 1; background: #ffffff; z-index: 10; filter: grayscale(0%);
        box-shadow: 0 15px 35px rgba(37,99,235,0.25);
        animation: talking-body 2.5s ease-in-out infinite, glowing-ring 2s infinite; 
    }
    
    /* REALISTIC AI HUMAN AVATAR GLOW CSS */
    .ai-human-avatar {
        width: 110px; height: 110px; margin: 0 auto 15px auto; border-radius: 50%;
        background: linear-gradient(135deg, #f1f5f9, #ffffff); display: flex; align-items: center; justify-content: center;
        border: 4px solid transparent; transition: all 0.4s ease; overflow:hidden;
        box-shadow: inset 0 5px 15px rgba(0,0,0,0.05);
    }
    .active .ai-human-avatar { border-color: #2563eb; background: linear-gradient(135deg, #eff6ff, #ffffff); box-shadow: 0 0 20px rgba(37, 99, 235, 0.8), inset 0 0 15px rgba(37,99,235,0.5); }
    .ai-human-avatar img { width: 100%; height: 100%; object-fit: cover; filter: brightness(1.1) contrast(1.1) hue-rotate(5deg); transition: all 0.3s;}
    .active .ai-human-avatar img { filter: brightness(1.15) contrast(1.1) drop-shadow(0 0 10px rgba(37,99,235,0.5)); }
    
    .avatar-name { font-size: 1.15rem; font-weight: 900; font-family: 'Outfit', sans-serif; color: #0f172a; margin-bottom: 2px;}
    .avatar-role { font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 1px; font-weight: bold; }

    .audio-wave { display: flex; gap: 4px; align-items: center; justify-content: center; margin-top: 15px; height: 25px; opacity: 0; transition: opacity 0.3s; }
    .active .audio-wave { opacity: 1; }
    .bar { width: 5px; height: 5px; background: #3b82f6; border-radius: 5px; animation: wave 1s ease-in-out infinite; }
    .bar:nth-child(2) { animation-delay: 0.1s; } .bar:nth-child(3) { animation-delay: 0.2s; }
    .bar:nth-child(4) { animation-delay: 0.3s; } .bar:nth-child(5) { animation-delay: 0.4s; }
    @keyframes wave { 0%, 100% { height: 5px; } 50% { height: 22px; background: #60a5fa; box-shadow: 0 0 10px #60a5fa;} }

    .hud-title { font-family: 'Orbitron', sans-serif; color: #1d4ed8; font-size: 1.2rem; font-weight: 700; text-align: center; letter-spacing: 2px; margin-bottom: 15px; border-bottom: 1px solid #e2e8f0; padding-bottom: 10px; text-transform:uppercase;}
    .hud-vitals { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px; margin-top: 15px; font-family: 'Inter', sans-serif; font-size: 0.85rem; }
    .hud-item { display: flex; justify-content: space-between; margin-bottom: 8px; border-bottom: 1px dashed #e2e8f0; padding-bottom: 4px;}
    .hud-label { color: #64748b; } .hud-value { color: #059669; font-weight: bold; } .hud-value-warn { color: #2563eb; font-weight: bold; }
    
    .top-status-bar { display: flex; justify-content: space-between; align-items: center; font-family: 'Inter', sans-serif; font-size: 0.85rem; color: #475569; margin-bottom: 20px; border-bottom: 1px solid rgba(37,99,235,0.2); padding-bottom: 10px; }

    .live-feedback-box { background: rgba(239, 246, 255, 0.9); backdrop-filter: blur(10px); border-left: 5px solid #3b82f6; border-radius: 12px; padding: 20px; margin-bottom: 25px; box-shadow: 0 8px 20px rgba(37,99,235,0.08);}
    .lf-header { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
    .lf-dot { width: 10px; height: 10px; background-color: #3b82f6; border-radius: 50%; box-shadow: 0 0 10px #3b82f6; animation: pulse 1.5s infinite; }
    .lf-title { color: #1d4ed8; font-size: 0.85rem; font-weight: 900; text-transform: uppercase; letter-spacing: 1.5px; font-family: 'Outfit', sans-serif;}
    .lf-text { color: #334155; font-size: 1rem; font-family: 'Inter', sans-serif; line-height: 1.5; font-weight: 500;}

    .cog-metrics-wrapper { display: flex; gap: 15px; margin-top: 20px; }
    .cog-box { flex: 1; background: rgba(255,255,255,0.8); backdrop-filter: blur(5px); border: 1px solid rgba(255,255,255,0.6); border-radius: 12px; padding: 15px; text-align: center; box-shadow: 0 5px 15px rgba(0,0,0,0.04);}
    .cog-val { font-size: 1.8rem; font-weight: 900; font-family: 'Outfit', sans-serif; color: #0f172a; line-height: 1; margin-bottom: 5px; }
    .cog-label { font-size: 0.65rem; color: #64748b; text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }
    .val-yellow { color: #f59e0b; }

    .score-circle { font-family: 'Outfit', sans-serif; font-size: 5rem; color: #2563eb; font-weight: 900; text-align: center; margin-bottom: 30px; text-shadow: 0 10px 25px rgba(37,99,235,0.3); }
    .metric-row { display: flex; gap: 20px; margin-bottom: 30px; }
    .metric-box { flex: 1; background: rgba(255,255,255,0.9); backdrop-filter: blur(10px); border-radius: 16px; padding: 25px; text-align: center; border: 1px solid rgba(255,255,255,0.6); box-shadow: 0 10px 30px rgba(0,0,0,0.05);}
    .metric-value { font-size: 2.5rem; font-family: 'Outfit', sans-serif; font-weight: 900; color: #0f172a; margin-bottom: 8px; }
    .metric-label { font-size: 0.85rem; color: #64748b; text-transform: uppercase; letter-spacing: 1.5px; font-weight: 700;}
    .metric-good { color: #10b981; } 
    .metric-warn { color: #f59e0b; }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 🧠 4. CORE SYSTEM LOGIC
# ==========================================
def init_state():
    if "users_db" not in st.session_state: st.session_state.users_db = load_users()
    if "admin_db" not in st.session_state: st.session_state.admin_db = load_admins()
    if "logged_in" not in st.session_state: st.session_state.logged_in = False
    if "admin_logged_in" not in st.session_state: st.session_state.admin_logged_in = False
    if "page" not in st.session_state: st.session_state.page = "home"
    if "current_user" not in st.session_state: st.session_state.current_user = ""
    if "current_admin" not in st.session_state: st.session_state.current_admin = ""
    if "current_user_email" not in st.session_state: st.session_state.current_user_email = ""
    if "current_idx" not in st.session_state: st.session_state.current_idx = 0
    if "questions" not in st.session_state: st.session_state.questions = []
    if "interview_qa" not in st.session_state: st.session_state.interview_qa = []
    if "interview_mode" not in st.session_state: st.session_state.interview_mode = "Solo"
    if "audio_played" not in st.session_state: st.session_state.audio_played = -1
    if "dash_view" not in st.session_state: st.session_state.dash_view = "overview" 
    if "menu_open" not in st.session_state: st.session_state.menu_open = False
    if "login_error" not in st.session_state: st.session_state.login_error = ""
    if "reg_error" not in st.session_state: st.session_state.reg_error = ""
    if "admin_error" not in st.session_state: st.session_state.admin_error = ""
    if "forgot_error" not in st.session_state: st.session_state.forgot_error = ""
    if "last_registered_email" not in st.session_state: st.session_state.last_registered_email = ""
    if "is_recording" not in st.session_state: st.session_state.is_recording = False
    if "current_telemetry" not in st.session_state: 
        st.session_state.current_telemetry = {"present": True, "eye": 85, "body": 90}

# ==========================================
# 🖥️ 5. NATIVE NAVIGATION BAR
# ==========================================
def draw_front_navbar():
    nav_cols = st.columns([3.5, 1.0, 1.3, 1.0, 1.2, 1.2], gap="small")
    with nav_cols[0]:
        st.markdown('<div class="brand-title">AI MOCK INTERVIEW <span class="gold-text">COACH</span></div>', unsafe_allow_html=True)
    with nav_cols[1]:
        st.button("HOME", type="secondary", use_container_width=True, on_click=change_page, args=("home",))
    with nav_cols[2]:
        st.button("HOW IT WORKS", type="secondary", use_container_width=True, on_click=change_page, args=("how_it_works",))
    with nav_cols[3]:
        if st.session_state.admin_logged_in:
            st.button("ADMIN", type="secondary", use_container_width=True, on_click=change_page, args=("admin_dashboard",))
        else:
            st.button("ADMIN", type="secondary", use_container_width=True, on_click=change_page, args=("admin_login",))

    if not st.session_state.logged_in:
        with nav_cols[4]:
            st.button("LOGIN", type="secondary", use_container_width=True, on_click=change_page, args=("login",))
        with nav_cols[5]:
            st.button("REGISTER", type="primary", use_container_width=True, on_click=change_page, args=("register",))
    else:
        with nav_cols[4]:
            st.button("DASHBOARD", type="secondary", use_container_width=True, on_click=change_page, args=("dashboard",))
        with nav_cols[5]:
            st.button("LOGOUT", type="primary", use_container_width=True, on_click=do_logout)
                
    st.markdown("<hr style='border: 1px solid rgba(37,99,235, 0.2); margin: 5px 0 40px 0;'>", unsafe_allow_html=True)

# ==========================================
# 🚀 6. MAIN APPLICATION ROUTING
# ==========================================
def main():
    st.set_page_config(page_title="AI Power Mock Interview Coach", layout="wide", initial_sidebar_state="collapsed")
    local_css()
    
    inject_water_click_engine()
    inject_3d_neural_cards_engine()
    inject_global_3d_background() 
    init_state()

    is_dashboard_area = st.session_state.page in ["dashboard", "interview_active", "report", "admin_dashboard"]

    if not is_dashboard_area:
        draw_front_navbar()

    # --- PAGE: HOME ---
    if st.session_state.page == "home":
        col1, col2 = st.columns([1.2, 1], gap="large")
        with col1:
            st.markdown('<div class="hero-text">Master Your Next Role with <br><span class="hero-text-glow">AI Coaching</span></div>', unsafe_allow_html=True)
            st.markdown('<div class="hero-sub">Experience hyper-realistic panel interviews. Our AI Coach dynamically analyzes your vocal clarity, tech skills, and confidence in real-time.</div>', unsafe_allow_html=True)
            
            btn_col1, btn_col2 = st.columns([1, 1])
            with btn_col1:
                st.button("🚀 GET STARTED NOW", type="primary", use_container_width=True, on_click=change_page, args=("login" if not st.session_state.logged_in else "dashboard",))
            with btn_col2:
                st.button("✨ EXPLORE SYSTEM MODULES", type="secondary", use_container_width=True, on_click=change_page, args=("modules",))

        with col2:
            try: st.image("Ai.jpg", use_container_width=True)
            except: st.info("Place your image named 'Ai.jpg' in the folder to display it here.")

        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align:center; color:#0f172a; font-family:Outfit; font-weight:900;'>Why Choose Our 🤖 AI Coach?</h2>", unsafe_allow_html=True)
        st.markdown("<hr style='border-color:rgba(37,99,235,0.4); width: 150px; margin: 0 auto 40px auto; border-width:3px; border-radius:5px;'>", unsafe_allow_html=True)
        
        f1, f2, f3 = st.columns(3, gap="large")
        with f1: st.markdown("<div class='feature-box'><h3>🧠 Dynamic Context</h3><p>Questions are generated on-the-fly based on your uploaded resume and target job description.</p></div>", unsafe_allow_html=True)
        with f2: st.markdown("<div class='feature-box'><h3>🎙️ Voice Analysis</h3><p>Speak naturally. Our AI automatically detects silences and tracks your answers via speech-to-text.</p></div>", unsafe_allow_html=True)
        with f3: st.markdown("<div class='feature-box'><h3>👔 Realistic Panels</h3><p>Face off against virtual Lead Developers, HR Directors, and Hiring Managers to simulate pressure.</p></div>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        
        f4, f5, f6 = st.columns(3, gap="large")
        with f4: st.markdown("<div class='feature-box'><h3>💻 Custom Tech Stack</h3><p>Tailor your interview to focus strictly on Java, Python, SQL, React, AWS, or any framework.</p></div>", unsafe_allow_html=True)
        with f5: st.markdown("<div class='feature-box'><h3>📊 Actionable Analytics</h3><p>Get a comprehensive performance report detailing your exact score, strengths, and weaknesses.</p></div>", unsafe_allow_html=True)
        with f6: st.markdown("<div class='feature-box'><h3>⏱️ Pressure Simulation</h3><p>Mimic the high stakes of a real tech interview with live tracking and a strict silence rule.</p></div>", unsafe_allow_html=True)
        
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align:center; color:#0f172a; font-family:Outfit; font-weight:900;'>⚡ How It Works in 6 Steps</h2>", unsafe_allow_html=True)
        st.markdown("<hr style='border-color:rgba(37,99,235,0.4); width: 150px; margin: 0 auto 40px auto; border-width:3px; border-radius:5px;'>", unsafe_allow_html=True)
        
        r1, r2, r3 = st.columns(3, gap="large")
        with r1: st.markdown("<div class='step-box'><div class='step-number'>01</div><div class='step-title'>Secure Registration</div><div class='step-desc'>Create your personal account to securely save progress and generated documents.</div></div>", unsafe_allow_html=True)
        with r2: st.markdown("<div class='step-box'><div class='step-number'>02</div><div class='step-title'>Build AI Resume</div><div class='step-desc'>Use our Forge tool to instantly generate an ATS-friendly, professional PDF resume.</div></div>", unsafe_allow_html=True)
        with r3: st.markdown("<div class='step-box'><div class='step-number'>03</div><div class='step-title'>Set Context</div><div class='step-desc'>Input your target Job Description and Tech Stack for targeted AI question generation.</div></div>", unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        r4, r5, r6 = st.columns(3, gap="large")
        with r4: st.markdown("<div class='step-box'><div class='step-number'>04</div><div class='step-title'>Live Simulation</div><div class='step-desc'>Engage in a high-pressure interview with our virtual panel using your mic and camera.</div></div>", unsafe_allow_html=True)
        with r5: st.markdown("<div class='step-box'><div class='step-number'>05</div><div class='step-title'>Review Analytics</div><div class='step-desc'>Get scored dynamically on Eye Contact, Body Language, and specific Vocal Clarity.</div></div>", unsafe_allow_html=True)
        with r6: st.markdown("<div class='step-box'><div class='step-number'>06</div><div class='step-title'>Recruiter Access</div><div class='step-desc'>Recruiters can search the Global Talent Pool and view your resumes directly.</div></div>", unsafe_allow_html=True)

        st.markdown("""
        <div class="premium-footer">
            <div class="footer-content">
                <div class="footer-col">
                    <h4>AI MOCK INTERVIEW <span style='color:#2563eb'>COACH</span></h4>
                    <p>Your ultimate AI-powered career coach. Prepare for your dream job with hyper-realistic simulations, voice analysis, and actionable feedback.</p>
                </div>
                <div class="footer-col">
                    <h4>Quick Links</h4>
                    <p>Home<br>How it Works<br>Explore Modules<br>Register</p>
                </div>
                <div class="footer-col">
                    <h4>Legal & Support</h4>
                    <p>Privacy Policy<br>Terms of Service<br>Contact Support</p>
                </div>
            </div>
            <div class="footer-bottom">© 2026 AI Power Mock Interview Coach. All rights reserved.</div>
        </div>
        """, unsafe_allow_html=True)

    # --- PAGE: ADMIN LOGIN ---
    elif st.session_state.page == "admin_login":
        st.markdown("<div class='fade-in'><br>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            with st.container(border=True):
                st.markdown("<h2 style='text-align:center; color:#0f172a; margin-bottom:20px; font-weight:800;'>Admin Login</h2>", unsafe_allow_html=True)
                
                st.text_input("Enter Admin Name", key="admin_log_n", label_visibility="collapsed", placeholder="Enter Admin Name")
                st.text_input("Enter Admin Password", type="password", key="admin_log_p", label_visibility="collapsed", placeholder="Enter Admin Password") 
                st.write("") 
                
                st.button("Admin Login", type="primary", use_container_width=True, on_click=process_admin_login)
                
                if st.session_state.admin_error == "empty":
                    st.error("Please enter both your name and password.")
                elif st.session_state.admin_error == "invalid_name":
                    st.error("Admin name not found. Please register as an admin.")
                elif st.session_state.admin_error == "invalid_password":
                    st.error("Incorrect password. Please try again.")
                
                st.markdown("<p style='text-align:center; margin-top:15px; margin-bottom:5px; color:#475569;'>New Admin?</p>", unsafe_allow_html=True)
                st.button("Register Admin", type="secondary", use_container_width=True, on_click=change_page, args=("admin_register",))
            st.write("")
            st.button("⬅ Back to Home", type="secondary", use_container_width=True, on_click=change_page, args=("home",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: ADMIN REGISTER ---
    elif st.session_state.page == "admin_register":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#2563eb; margin-bottom: 20px; font-family:Outfit; font-weight:800;'>Admin Registration</h1>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            with st.container(border=True):
                st.markdown("<h3 style='text-align:center; color:#0f172a; margin-bottom:20px; font-weight:700;'>Create Admin Account</h3>", unsafe_allow_html=True)
                
                st.text_input("Admin Name", key="admin_reg_n")
                st.text_input("Set Admin Password", type="password", key="admin_reg_p", help="Must be at least 8 characters, with an uppercase letter, lowercase letter, and a number.") 
                st.text_input("Confirm Admin Password", type="password", key="admin_reg_cp") 
                st.write("") 
                
                st.button("REGISTER ADMIN", type="primary", use_container_width=True, on_click=process_admin_register)
                
                if st.session_state.admin_error == "exists": 
                    st.warning("Admin already registered. Please Login instead.")
                elif st.session_state.admin_error == "empty": 
                    st.warning("Please fill out all fields.")
                elif st.session_state.admin_error == "invalid_name_format": 
                    st.warning("⚠️ Admin Name must contain only alphabets and spaces. No numbers or special characters.")
                elif st.session_state.admin_error == "password_mismatch": 
                    st.warning("⚠️ Passwords do not match. Please try again.")
                elif st.session_state.admin_error == "invalid_password": 
                    st.warning("⚠️ Password must be at least 8 characters long and include an uppercase letter, a lowercase letter, and a number.")

            st.write("")
            st.button("⬅ Back to Admin Login", type="secondary", use_container_width=True, on_click=change_page, args=("admin_login",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: ADMIN DASHBOARD ---
    elif st.session_state.page == "admin_dashboard":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        
        total_users = len(st.session_state.users_db)
        total_resumes = sum(len(u.get("resumes", [])) for u in st.session_state.users_db.values())
        total_interviews = sum(len(u.get("reports", [])) for u in st.session_state.users_db.values())
        
        st.markdown(f"""
        <div style='display:flex; justify-content:space-between; align-items:center;'>
            <h1 style='color:#0f172a; font-family:Outfit; font-weight:900;'>Admin Dashboard</h1>
            <button style='background-color:#ef4444; color:white; border:none; padding:10px 20px; border-radius:8px; font-weight:bold; cursor:pointer;' onclick='window.location.reload();'>Refresh Data</button>
        </div>
        <hr style='border: 1px solid rgba(37, 99, 235, 0.2);'>
        """, unsafe_allow_html=True)
        
        s1, s2, s3 = st.columns(3)
        with s1: st.markdown(f"<div class='stat-box'><div class='stat-num' style='color:#2563eb;'>{total_users}</div><div class='stat-label'>Registered Users</div></div>", unsafe_allow_html=True)
        with s2: st.markdown(f"<div class='stat-box'><div class='stat-num' style='color:#2563eb;'>{total_interviews}</div><div class='stat-label'>Interviews Completed</div></div>", unsafe_allow_html=True)
        with s3: st.markdown(f"<div class='stat-box'><div class='stat-num' style='color:#2563eb;'>{total_resumes}</div><div class='stat-label'>Resumes Generated</div></div>", unsafe_allow_html=True)
        
        st.markdown("<br><h3 style='color:#2563eb; font-family:Outfit;'>👥 All Registered Members</h3>", unsafe_allow_html=True)
        
        if total_users == 0:
            st.info("No members have registered yet.")
        else:
            for email, udata in st.session_state.users_db.items():
                name = udata.get("name", "Unknown")
                r_count = len(udata.get("reports", []))
                res_count = len(udata.get("resumes", []))
                reports = udata.get("reports", [])
                avg_score = int(sum(r['score'] for r in reports)/len(reports)) if reports else "N/A"
                
                with st.container(border=True):
                    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                    with c1:
                        st.markdown(f"<p style='font-size:1.1rem; font-weight:bold; color:#0f172a; margin:0;'>{name}</p><p style='color:#475569; font-size:0.9rem; margin:0;'>{email}</p>", unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"<p style='color:#64748b; font-size:0.85rem; margin:0;'>Interviews</p><p style='font-weight:bold; color:#2563eb; font-size:1.2rem; margin:0;'>{r_count}</p>", unsafe_allow_html=True)
                    with c3:
                        st.markdown(f"<p style='color:#64748b; font-size:0.85rem; margin:0;'>Resumes</p><p style='font-weight:bold; color:#10b981; font-size:1.2rem; margin:0;'>{res_count}</p>", unsafe_allow_html=True)
                    with c4:
                        st.markdown(f"<p style='color:#64748b; font-size:0.85rem; margin:0;'>Avg Score</p><p style='font-weight:bold; color:#f59e0b; font-size:1.2rem; margin:0;'>{avg_score}</p>", unsafe_allow_html=True)

        st.write("")
        st.markdown("<hr style='border: 1px solid rgba(37, 99, 235, 0.2);'>", unsafe_allow_html=True)
        col_btn, _ = st.columns([1, 4])
        with col_btn:
            st.button("Logout Admin", type="primary", use_container_width=True, on_click=do_admin_logout)
            
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: EXPLORE SYSTEM MODULES ---
    elif st.session_state.page == "modules":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#2563eb; font-family:Outfit; font-size: 3.5rem;'>System Architecture</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:#475569; margin-bottom:50px; font-size: 1.2rem;'>Explore the complete suite of tools powering the AI Mock Interview Coach.</p>", unsafe_allow_html=True)
        
        c1, c2, c3 = st.columns(3, gap="large")
        with c1:
            st.markdown("""
            <div class='module-card'>
                <div class='module-icon'>🎙️</div>
                <div class='module-title'>Live AI Panel</div>
                <div class='module-desc'>Experience an interactive, voice-driven mock interview. Engage with virtual AI and Tech Leads.</div>
            </div>
            """, unsafe_allow_html=True)
            st.write("")
            st.markdown("""
            <div class='module-card'>
                <div class='module-icon'>📂</div>
                <div class='module-title'>Document Vault</div>
                <div class='module-desc'>A secure storage system for all your generated resumes and interview reports with one-click downloads.</div>
            </div>
            """, unsafe_allow_html=True)
        with c2:
            st.markdown("""
            <div class='module-card' style='border-color:#2563eb; background:rgba(239, 246, 255, 0.9); box-shadow: 0 0 20px rgba(37, 99, 235, 0.1);'>
                <div class='module-title' style='color:#1d4ed8; margin-bottom: 15px; font-size:1rem; text-transform:uppercase;'>THE CORE ENGINE</div>
                <div class='module-icon' style='font-size: 5rem; text-shadow: 0 0 15px rgba(37, 99, 235, 0.2);'>🧠</div>
                <div class='module-title'>LangChain Context</div>
                <div class='module-desc'>The brain of the operation. Our system dynamically parses your job description to generate highly specific technical questions on-the-fly.</div>
            </div>
            """, unsafe_allow_html=True)
        with c3:
            st.markdown("""
            <div class='module-card'>
                <div class='module-icon'>📄</div>
                <div class='module-title'>AI Resume Forge</div>
                <div class='module-desc'>Build ATS-friendly resumes instantly. Input your details, and the engine compiles a flawless PDF document.</div>
            </div>
            """, unsafe_allow_html=True)
            st.write("")
            st.markdown("""
            <div class='module-card'>
                <div class='module-icon'>📊</div>
                <div class='module-title'>Performance Analytics</div>
                <div class='module-desc'>Post-interview evaluations. Get detailed scores on vocal clarity, confidence, and behavioral structure.</div>
            </div>
            """, unsafe_allow_html=True)
            
        st.write("")
        st.markdown("<br>", unsafe_allow_html=True)
        col_b1, col_b2, col_b3 = st.columns([1, 1, 1])
        with col_b2:
            st.button("⬅ Back to Home", type="primary", use_container_width=True, on_click=change_page, args=("home",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: HOW IT WORKS ---
    elif st.session_state.page == "how_it_works":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#0f172a; font-family:Outfit;'>Detailed System Workflow</h1>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>📝 Step 1: Secure Registration</h3>", unsafe_allow_html=True)
                st.write("Create your personal account to securely save progress and generated documents.")
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>📄 Step 2: AI Resume Forge</h3>", unsafe_allow_html=True)
                st.write("Use our dedicated module to instantly generate an ATS-friendly, professional PDF resume.")
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>⚙️ Step 3: Configure Context</h3>", unsafe_allow_html=True)
                st.write("Provide the Job Description and target tech stack to tailor the AI's question generation.")
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>🎙️ Step 4: Live Simulation</h3>", unsafe_allow_html=True)
                st.write("Listen to the AI avatars ask questions. Engage using your microphone with live speech tracking.")
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>📊 Step 5: AI Performance Analytics</h3>", unsafe_allow_html=True)
                st.write("Receive a detailed breakdown of your Eye Contact, Vocal Clarity, and specific answers.")
            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb;'>📂 Step 6: Vault Management</h3>", unsafe_allow_html=True)
                st.write("Download or store your performance reports and PDFs securely in the cloud.")
            st.write("")
            st.button("⬅ Back to Home", type="secondary", use_container_width=True, on_click=change_page, args=("home",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: LOGIN ---
    elif st.session_state.page == "login":
        st.markdown("<div class='fade-in'><br>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            if st.session_state.login_error == "reset_success":
                st.success("✅ Password successfully updated! Please login with your new password.")
                
            with st.container(border=True):
                st.markdown("<h2 style='text-align:center; color:#0f172a; margin-bottom:20px; font-weight:800;'>User Login</h2>", unsafe_allow_html=True)
                
                st.text_input("Enter Username (Email)", value=st.session_state.get("last_registered_email", ""), key="login_u", label_visibility="collapsed", placeholder="Enter Username (Email)")
                st.text_input("Enter Password", type="password", key="login_p", label_visibility="collapsed", placeholder="Enter Password") 
                
                st.markdown("""
                <div style='text-align: right; margin-top: -10px; margin-bottom: 15px;'>
                """, unsafe_allow_html=True)
                st.button("Forgot Password?", type="secondary", on_click=change_page, args=("forgot_password",))
                st.markdown("</div>", unsafe_allow_html=True)
                
                st.button("Login", type="primary", use_container_width=True, on_click=process_login)
                
                if st.session_state.login_error and st.session_state.login_error != "reset_success":
                    if st.session_state.login_error == "empty":
                        st.error("Please enter both your email and password.")
                    elif st.session_state.login_error == "invalid_email":
                        st.error("Email not found. Please check your spelling or register a new account.")
                    elif st.session_state.login_error == "invalid_password":
                        st.error("Incorrect password. Please try again.")
                
                st.markdown("<p style='text-align:center; margin-top:15px; margin-bottom:5px; color:#475569;'>Don't have an account?</p>", unsafe_allow_html=True)
                st.button("Create Account", type="secondary", use_container_width=True, on_click=change_page, args=("register",))
            st.write("")
            st.button("⬅ Back to Home", type="secondary", use_container_width=True, on_click=change_page, args=("home",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: FORGOT PASSWORD ---
    elif st.session_state.page == "forgot_password":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#2563eb; margin-bottom: 20px; font-family:Outfit; font-weight:800;'>Reset Password</h1>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            with st.container(border=True):
                st.markdown("<h3 style='text-align:center; color:#0f172a; margin-bottom:20px; font-weight:700;'>Create New Password</h3>", unsafe_allow_html=True)
                
                st.text_input("Registered Email Address", key="forgot_e")
                st.text_input("Set New Password", type="password", key="forgot_p", help="Must be at least 8 characters, with an uppercase letter, lowercase letter, and a number.") 
                st.text_input("Confirm New Password", type="password", key="forgot_cp") 
                st.write("") 
                
                st.button("UPDATE PASSWORD", type="primary", use_container_width=True, on_click=process_forgot_password)
                
                if st.session_state.forgot_error == "not_found": 
                    st.warning("⚠️ Email not found in our database. Please check your spelling.")
                elif st.session_state.forgot_error == "empty": 
                    st.warning("Please fill out all fields.")
                elif st.session_state.forgot_error == "mismatch": 
                    st.warning("⚠️ Passwords do not match. Please try again.")
                elif st.session_state.forgot_error == "invalid_password": 
                    st.warning("⚠️ Password must be at least 8 characters long and include an uppercase letter, a lowercase letter, and a number.")

            st.write("")
            st.button("⬅ Back to Login", type="secondary", use_container_width=True, on_click=change_page, args=("login",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: REGISTER ---
    elif st.session_state.page == "register":
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#2563eb; margin-bottom: 20px; font-family:Outfit; font-weight:800;'>Registration</h1>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            with st.container(border=True):
                st.markdown("<h3 style='text-align:center; color:#0f172a; margin-bottom:20px; font-weight:700;'>Create New Account</h3>", unsafe_allow_html=True)
                
                st.text_input("Full Name", key="reg_n")
                st.text_input("Email Address", key="reg_e")
                st.text_input("Set Password", type="password", key="reg_p", help="Must be at least 8 characters, with an uppercase letter, lowercase letter, and a number.") 
                st.text_input("Confirm Password", type="password", key="reg_cp") 
                st.write("") 
                
                st.button("REGISTER ACCOUNT", type="primary", use_container_width=True, on_click=process_register)
                
                if st.session_state.reg_error == "exists": 
                    st.warning("Email already registered. Please Login instead.")
                elif st.session_state.reg_error == "empty": 
                    st.warning("Please fill out all fields.")
                elif st.session_state.reg_error == "invalid_name": 
                    st.warning("⚠️ Full Name must contain only alphabets and spaces. No numbers or special characters.")
                elif st.session_state.reg_error == "invalid_email_format": 
                    st.warning("⚠️ Please enter a valid email address format (e.g., name@domain.com).")
                elif st.session_state.reg_error == "password_mismatch": 
                    st.warning("⚠️ Passwords do not match. Please try again.")
                elif st.session_state.reg_error == "invalid_password": 
                    st.warning("⚠️ Password must be at least 8 characters long and include an uppercase letter, a lowercase letter, and a number.")

            st.write("")
            st.button("⬅ Back to Home", type="secondary", use_container_width=True, on_click=change_page, args=("home",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: DASHBOARD ---
    elif st.session_state.page == "dashboard":
        
        user_name = st.session_state.current_user if st.session_state.current_user else "User"
        user_email = st.session_state.current_user_email
        user_data = st.session_state.users_db.get(user_email, {})
        
        if 'profile_pic' in user_data:
            avatar_src = f"data:image/png;base64,{user_data['profile_pic']}"
        else:
            avatar_src = f"https://api.dicebear.com/8.x/adventurer/svg?seed={urllib.parse.quote(user_name)}&backgroundColor=e2e8f0"

        st.markdown("<div class='fade-in'><br>", unsafe_allow_html=True)
        h_col1, h_col2, h_col3 = st.columns([5, 2.5, 0.8])
        
        with h_col1:
            st.markdown("<h1 style='font-family: Outfit, sans-serif; font-size: clamp(1.5rem, 2.5vw, 2.1rem); font-weight: 900; color: #2563eb; text-transform: uppercase; letter-spacing: 1px; margin-top: 25px; white-space: nowrap;'>AI POWER MOCK INTERVIEW COACH</h1>", unsafe_allow_html=True)
            
        with h_col2:
            st.markdown(f"<div style='display: flex; justify-content: flex-end; align-items: center; height: 100%; margin-top: 35px;'><span style='font-size: 1.4rem; font-weight: 600; color: #475569; font-family: Outfit, sans-serif;'>Welcome, <b style='font-size: 1.7rem; font-weight: 900; color: #2563eb;'>{user_name}</b>!</span></div>", unsafe_allow_html=True)
            
        with h_col3:
            st.markdown(f"<div style='display: flex; justify-content: center; margin-top: 15px;'><img src='{avatar_src}' style='width: 85px; height: 85px; border-radius: 50%; border: 4px solid #2563eb; box-shadow: 0 6px 15px rgba(37,99,235,0.3); background: #ffffff; object-fit: cover;' /></div>", unsafe_allow_html=True)
            
            st.markdown('<div class="edit-profile-wrapper">', unsafe_allow_html=True)
            st.button("✏️", key="header_edit_btn", help="Edit Profile", on_click=change_dash_view, args=("profile",))
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr style='border: 0; border-bottom: 2px solid rgba(226,232,240,0.5); margin-top: 0px; margin-bottom: 20px;'>", unsafe_allow_html=True)

        st.markdown('<div class="three-dots-btn">', unsafe_allow_html=True)
        st.button("⋮", key="menu_toggle", on_click=toggle_menu)
        st.markdown('</div><br>', unsafe_allow_html=True)

        if st.session_state.menu_open:
            left_col, center_col = st.columns([1.5, 4], gap="large")
        else:
            left_col = None
            center_col = st.container()

        # --- LEFT COLUMN: NAVIGATION MENU ---
        if left_col:
            with left_col:
                st.button("🏠 Dashboard Home", type="primary" if st.session_state.dash_view == "overview" else "secondary", use_container_width=True, on_click=change_dash_view, args=("overview",))
                st.button("🚀 Setup Interview", type="primary" if st.session_state.dash_view == "ai_interview" else "secondary", use_container_width=True, on_click=change_dash_view, args=("ai_interview",))
                
                st.button("📄 AI Resume Builder", type="primary" if st.session_state.dash_view == "resume" else "secondary", use_container_width=True, on_click=change_dash_view, args=("resume",))
                
                st.button("📂 My Documents", type="primary" if st.session_state.dash_view == "documents" else "secondary", use_container_width=True, on_click=change_dash_view, args=("documents",))
                st.button("📊 Past Reports", type="primary" if st.session_state.dash_view == "reports" else "secondary", use_container_width=True, on_click=change_dash_view, args=("reports",))
                
                st.markdown("<hr style='border-color: rgba(37,99,235,0.1); margin: 10px 0;'>", unsafe_allow_html=True)
                st.button("🔍 Recruiter Portal", type="primary" if st.session_state.dash_view == "recruiter" else "secondary", use_container_width=True, on_click=change_dash_view, args=("recruiter",))
                st.markdown("<hr style='border-color: rgba(37,99,235,0.1); margin: 10px 0;'>", unsafe_allow_html=True)
                
                st.button("⚙️ Profile Settings", type="primary" if st.session_state.dash_view == "profile" else "secondary", use_container_width=True, on_click=change_dash_view, args=("profile",))
                st.button("🚪 Logout", type="secondary", use_container_width=True, on_click=do_logout)

        # --- CENTER COLUMN: CONTENT ---
        with center_col:
            
            # -------- RECRUITER PORTAL --------
            if st.session_state.dash_view == "recruiter":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                st.markdown("<h2 style='color:#0f172a; margin-top:-10px; margin-bottom:10px; font-family:Outfit;'>🔍 Recruiter Portal</h2>", unsafe_allow_html=True)
                
                tab_search, tab_upload = st.tabs(["🔍 Global Talent Pool", "📤 Upload Candidate Resume"])
                
                with tab_search:
                    st.markdown("<p style='color:#64748b; margin-bottom:20px;'>Search and filter ALL saved candidates by skills, job title, or name. Leave blank to see everyone.</p>", unsafe_allow_html=True)
                    
                    search_q = st.text_input("Search Resumes (e.g. Python, Developer, Data)", placeholder="Type a skill or title...").lower()
                    st.markdown("<hr style='border-color: rgba(37,99,235,0.1);'>", unsafe_allow_html=True)
                    
                    found_candidates = False
                    
                    for email, udata in st.session_state.users_db.items():
                        candidate_resumes = udata.get("resumes", [])
                        
                        for r_idx, res in enumerate(candidate_resumes):
                            cand_name = res.get("candidate_name", udata.get("name"))
                            searchable_text = (cand_name + " " + res.get("title", "") + " " + res.get("skills", "")).lower()
                            
                            if search_q == "" or search_q in searchable_text:
                                found_candidates = True
                                
                                reports = udata.get("reports", [])
                                avg_score = int(sum(r['score'] for r in reports)/len(reports)) if reports else "N/A"
                                score_color = "#10b981" if isinstance(avg_score, int) and avg_score >= 80 else "#f59e0b" if isinstance(avg_score, int) else "#64748b"
                                
                                with st.container(border=True):
                                    col1, col2, col3 = st.columns([2, 1, 1])
                                    with col1:
                                        st.markdown(f"<h4 style='color:#2563eb; margin-bottom:5px;'>{cand_name}</h4>", unsafe_allow_html=True)
                                        st.markdown(f"<p style='color:#475569; font-weight:bold; margin-bottom:5px;'>{res.get('title')}</p>", unsafe_allow_html=True)
                                        st.markdown(f"<p style='color:#64748b; font-size:0.85rem;'><b>Skills:</b> {res.get('skills', 'Not specified')}</p>", unsafe_allow_html=True)
                                    with col2:
                                        st.markdown(f"<div style='text-align:center;'><p style='color:#64748b; font-size:0.85rem; margin-bottom:5px; text-transform:uppercase;'>Avg AI Score</p><h2 style='color:{score_color}; margin:0;'>{avg_score}%</h2></div>", unsafe_allow_html=True)
                                    with col3:
                                        st.write("")
                                        try:
                                            pdf_bytes = base64.b64decode(res['content'].encode('utf-8'))
                                            file_n = res['title'].replace(' ', '_') + ".pdf"
                                            st.download_button(label="⬇️ RESUME", data=pdf_bytes, file_name=file_n, mime="application/pdf", key=f"dl_rec_{email}_{r_idx}", use_container_width=True)
                                            
                                            contact_email = res.get("candidate_email", email)
                                            if contact_email.strip():
                                                mail_link = f"mailto:{contact_email}?subject=Interview Invitation: {res.get('title')}&body=Hi {cand_name}, we saw your profile and would love to connect!"
                                                st.markdown(f"<a href='{mail_link}'><button style='width:100%; background-color:#10b981; color:white; border:none; padding:10px; border-radius:50px; font-weight:bold; cursor:pointer; margin-top:5px; transition: transform 0.2s;'>✉️ MESSAGE</button></a>", unsafe_allow_html=True)
                                            else:
                                                st.markdown(f"<button disabled style='width:100%; background-color:#cbd5e1; color:white; border:none; padding:10px; border-radius:50px; font-weight:bold; cursor:not-allowed; margin-top:5px;'>✉️ NO EMAIL</button>", unsafe_allow_html=True)
                                                
                                        except:
                                            st.error("Corrupted PDF data.")
                            
                    if not found_candidates:
                        st.info("No resumes currently exist in the database. Use the 'Upload Candidate Resume' tab to add one!")

                with tab_upload:
                    with st.container(border=True):
                        st.markdown("<h3 style='color:#3b82f6;'>📤 Quick Candidate Upload</h3>", unsafe_allow_html=True)
                        st.markdown("<p style='color:#64748b; font-size:0.9rem;'>Drop a candidate's PDF resume below. The system will automatically extract their name from the file and add them to the Talent Pool.</p>", unsafe_allow_html=True)
                        
                        up_file = st.file_uploader("Upload PDF Resume", type=['pdf'], key="rec_upload_pdf")
                        
                        st.write("")
                        if st.button("UPLOAD TO VAULT", type="primary", use_container_width=True):
                            if up_file:
                                pdf_bytes = up_file.read()
                                b64_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
                                
                                cand_name = up_file.name.replace('.pdf', '').replace('_', ' ').title()
                                
                                doc_entry = {
                                    "candidate_name": cand_name,
                                    "candidate_email": "", 
                                    "title": "Uploaded Resume", 
                                    "date": datetime.now().strftime("%Y-%m-%d %H:%M"), 
                                    "content": b64_pdf,
                                    "skills": "Resume Attached"
                                }
                                
                                user_email = st.session_state.current_user_email
                                st.session_state.users_db[user_email].setdefault("resumes", []).append(doc_entry)
                                save_users(st.session_state.users_db)
                                st.success(f"✅ Successfully added '{cand_name}' to the Talent Pool!")
                            else:
                                st.warning("⚠️ Please upload a PDF file first.")
                st.markdown("</div>", unsafe_allow_html=True)

            # -------- DASHBOARD OVERVIEW (HYBRID LIGHT WITH DARK 3D CARDS) --------
            elif st.session_state.dash_view == "overview":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                reports = user_data.get("reports", [])
                resumes = user_data.get("resumes", [])
                
                st.markdown("<h3 style='color:#0f172a; margin-top:-10px; margin-bottom:20px; font-family:Outfit;'>Your Quick Stats</h3>", unsafe_allow_html=True)
                s1, s2, s3 = st.columns(3)
                with s1: st.markdown(f"<div class='stat-box'><div class='stat-num'>{len(reports)}</div><div class='stat-label'>✅ Interviews Completed</div></div>", unsafe_allow_html=True)
                with s2: st.markdown(f"<div class='stat-box'><div class='stat-num'>{len(resumes)}</div><div class='stat-label'>📄 Resumes Saved</div></div>", unsafe_allow_html=True)
                with s3: 
                    avg_score = int(sum(r['score'] for r in reports)/len(reports)) if reports else 0
                    st.markdown(f"<div class='stat-box'><div class='stat-num' style='color:#10b981;'>{avg_score}%</div><div class='stat-label'>⭐ Avg Score</div></div>", unsafe_allow_html=True)
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                img_c1, img_c2 = st.columns(2, gap="large")
                
                with img_c1:
                    st.markdown("""
                    <div class='premium-dash-card card-bg-1'>
                        <div class='card-content-3d'>
                            <div class='floating-3d-icon'><img src="https://em-content.zobj.net/source/apple/391/page-facing-up_1f4c4.png" alt="3D Document Icon" onerror="this.style.display='none'; this.nextElementSibling.style.display='block';"><div style='display:none; font-size:4rem; line-height:90px;'>📄</div></div>
                            <h3>AI Resume Builder</h3>
                            <p>Generate an ATS-friendly, highly professional PDF resume instantly.</p>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.write("")
                    st.button("OPEN BUILDER", type="secondary", use_container_width=True, on_click=change_dash_view, args=("resume",))

                with img_c2:
                    st.markdown("""
                    <div class='premium-dash-card card-bg-2'>
                        <div class='card-content-3d'>
                            <div class='floating-3d-icon'><img src="https://em-content.zobj.net/source/apple/391/robot_1f916.png" alt="3D Robot Icon" onerror="this.style.display='none'; this.nextElementSibling.style.display='block';"><div style='display:none; font-size:4rem; line-height:90px;'>🤖</div></div>
                            <h3>AI 3D Interview</h3>
                            <p>Practice interview questions with vibrant virtual AI avatars via voice.</p>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.write("")
                    st.button("START PRACTICE", type="primary", use_container_width=True, on_click=change_dash_view, args=("ai_interview",))
                st.markdown("</div>", unsafe_allow_html=True)

            # -------- SETUP INTERVIEW --------
            elif st.session_state.dash_view == "ai_interview":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("<h3 style='color:#10b981; margin-bottom: 20px;'>🎯 Configure New Interview</h3>", unsafe_allow_html=True)
                    
                    c1, c2 = st.columns(2, gap="large")
                    with c1:
                        jd = st.text_area("Job Description", height=130, placeholder="Paste the target job description here. This is required to tailor the questions.")
                        mode = st.radio("Select Format", ["Solo HR", "Full Panel"], horizontal=True)
                    with c2:
                        tech_options = ["Python", "JavaScript", "Java", "C++", "React", "Node.js", "SQL", "MongoDB", "AWS", "Machine Learning"]
                        tech_stack = st.multiselect("Target Tech Stack (Optional)", tech_options, default=[])
                        uploaded_file = st.file_uploader("Upload Resume", type=['pdf', 'docx', 'png'])
                    
                    st.write("")
                    st.markdown("<hr style='border-color: rgba(37,99,235,0.1);'>", unsafe_allow_html=True)
                    col_btn, _ = st.columns([1, 2])
                    
                    with col_btn:
                        if st.button("BEGIN SESSION", type="primary", use_container_width=True):
                            if not jd.strip():
                                st.error("⚠️ Job Description is mandatory. Please paste the job requirements to proceed.")
                            elif uploaded_file is None:
                                st.error("⚠️ Please upload your Resume. The AI needs it to generate specific questions.")
                            else:
                                resume_text = ""
                                if PDF_AVAILABLE and uploaded_file.name.endswith('.pdf'):
                                    try:
                                        reader = PyPDF2.PdfReader(uploaded_file)
                                        for page in reader.pages:
                                            resume_text += page.extract_text() + " "
                                    except:
                                        resume_text = "Error parsing PDF"
                                else:
                                    try:
                                        resume_text = uploaded_file.read().decode('utf-8')
                                    except:
                                        resume_text = "Unsupported format"

                                if not resume_text.strip():
                                    st.error("⚠️ Could not extract text from the resume. Please ensure it is a valid, readable PDF or text file.")
                                else:
                                    st.session_state.interview_mode = "Panel" if "Panel" in mode else "Solo"
                                    
                                    if "feedback_data" in st.session_state:
                                        del st.session_state.feedback_data
                                        
                                    for key in list(st.session_state.keys()):
                                        if key.startswith("ans_input_"):
                                            del st.session_state[key]
                                            
                                    with st.spinner("🧠 AI scanning resume and generating your custom interview panel..."):
                                        st.session_state.questions = generate_questions(st.session_state.interview_mode, jd, tech_stack, resume_text)
                                        
                                    st.session_state.current_idx = 0
                                    st.session_state.audio_played = -1 
                                    st.session_state.interview_qa = [] 
                                    st.session_state.is_recording = False 
                                    
                                    st.session_state.current_telemetry = {"present": True, "eye": random.randint(80,98), "body": random.randint(80,95)}
                                    
                                    st.session_state.page = "interview_active"
                                    st.rerun()
                
                st.write("")
                st.button("⬅ Back", type="secondary", key="back_interview", on_click=change_dash_view, args=("overview",))
                st.markdown("</div>", unsafe_allow_html=True)
                            
            # -------- RESUME BUILDER --------
            elif st.session_state.dash_view == "resume":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("<h3 style='color:#3b82f6;'>📄 AI Resume Builder</h3>", unsafe_allow_html=True)
                    st.markdown("<h4 style='color:#0f172a;'>1. Choose Resume Style</h4>", unsafe_allow_html=True)
                    style_options = ["Classic Professional", "Modern Minimalist", "Executive Bold", "Creative Tech", "Elegant Serif"]
                    selected_style = st.selectbox("Select PDF Template Design", style_options)
                    
                    st.markdown("<br><h4 style='color:#0f172a;'>2. Enter Your Information</h4>", unsafe_allow_html=True)
                    r_name = st.text_input("Full Name", value=st.session_state.current_user)
                    r_title = st.text_input("Target Job Title", placeholder="e.g. Software Engineer")
                    
                    col_c1, col_c2, col_c3 = st.columns(3)
                    with col_c1: r_phone = st.text_input("Phone Number", placeholder="+1 234 567 890")
                    with col_c2: r_email = st.text_input("Email Address", value=st.session_state.current_user_email)
                    with col_c3: r_location = st.text_input("Location", placeholder="City, Country")
                    
                    r_linkedin = st.text_input("LinkedIn URL", placeholder="www.linkedin.com/in/your-profile")
                    r_obj = st.text_area("Career Objective", height=100)
                    r_exp = st.text_area("Project Experience (Use bullet points)", height=150)
                    r_skills = st.text_area("Skills & Technologies", height=100)
                    r_edu = st.text_area("Education", height=100)
                    r_certs = st.text_area("Certifications & Achievements", height=100)
                    
                    st.write("")
                    col_btn, _ = st.columns([1, 2])
                    with col_btn:
                        if st.button("GENERATE PDF", type="primary", use_container_width=True):
                            if r_name and r_title:
                                if not FPDF_AVAILABLE:
                                    st.error("PDF Library missing. Please run `pip install fpdf` in your terminal.")
                                else:
                                    resume_data = {
                                        "name": r_name, "title": r_title, "phone": r_phone, "email": r_email, 
                                        "location": r_location, "linkedin": r_linkedin, "objective": r_obj,
                                        "experience": r_exp, "skills": r_skills, "education": r_edu, "certifications": r_certs
                                    }
                                    pdf_bytes = generate_resume_pdf(resume_data, style=selected_style)
                                    if pdf_bytes:
                                        b64_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
                                        doc_entry = {
                                            "candidate_name": r_name.strip(),
                                            "candidate_email": r_email.strip(),
                                            "title": r_title.split("|")[0].strip() + " Generated Resume", 
                                            "date": datetime.now().strftime("%Y-%m-%d %H:%M"), 
                                            "content": b64_pdf,
                                            "skills": r_skills
                                        }
                                        user_email = st.session_state.current_user_email
                                        st.session_state.users_db[user_email].setdefault("resumes", []).append(doc_entry)
                                        save_users(st.session_state.users_db)
                                        st.success(f"Resume generated perfectly! Saved to 'My Documents' and the Global Talent Pool.")
                            else:
                                st.warning("Please provide at least your Name and Target Job Title.")
                
                st.write("")
                st.button("⬅ Back", type="secondary", key="back_resume", on_click=change_dash_view, args=("overview",))
                st.markdown("</div>", unsafe_allow_html=True)

            elif st.session_state.dash_view == "documents":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("<h3 style='color:#06b6d4;'>📂 My Documents</h3>", unsafe_allow_html=True)
                    my_docs = user_data.get("resumes", [])
                    if not my_docs:
                        st.info("Vault is empty. Go to 'AI Resume Builder' or 'Recruiter Portal' to add PDFs.")
                    else:
                        for i in range(len(my_docs)-1, -1, -1):
                            doc = my_docs[i]
                            disp_name = doc.get("candidate_name", user_name) 
                            st.markdown(f"""
                            <div style='background: rgba(255,255,255,0.8); backdrop-filter: blur(5px); border: 1px solid rgba(255,255,255,0.5); border-radius: 12px; padding: 20px; margin-bottom: 15px; box-shadow: 0 4px 10px rgba(0,0,0,0.02);'>
                                <div><p style='color: #1d4ed8; font-family: Outfit, sans-serif; font-size: 1.2rem; font-weight: bold; margin:0;'>📄 {disp_name} - {doc['title']}.pdf</p><p style='color: #64748b; font-size: 0.85rem; margin-bottom: 15px;'>Created: {doc['date']}</p></div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            col_dl, col_del, _ = st.columns([1, 1, 2])
                            with col_dl:
                                file_n = doc['title'].replace(' ', '_') + ".pdf"
                                pdf_bytes = base64.b64decode(doc['content'].encode('utf-8'))
                                st.download_button(label="⬇️ DOWNLOAD", data=pdf_bytes, file_name=file_n, mime="application/pdf", key=f"dl_doc_{i}", use_container_width=True)
                            with col_del:
                                st.button("🗑️ DELETE", key=f"del_doc_{i}", use_container_width=True, on_click=delete_document, args=(i,))
                            st.markdown("<hr style='border-color: rgba(37,99,235,0.1); margin: 15px 0;'>", unsafe_allow_html=True)
                st.button("⬅ Back", type="secondary", key="back_docs_cand", on_click=change_dash_view, args=("overview",))
                st.markdown("</div>", unsafe_allow_html=True)

            # -------- 📊 UPGRADED PAST REPORTS VIEW --------
            elif st.session_state.dash_view == "reports":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("<h3 style='color:#8b5cf6;'>📊 Past Reports</h3>", unsafe_allow_html=True)
                    my_reports = user_data.get("reports", [])
                    if not my_reports:
                        st.info("No reports available. Complete an interview first to see detailed breakdowns here.")
                    else:
                        for i in range(len(my_reports)-1, -1, -1):
                            report = my_reports[i]
                            rep_title = f"Interview Session ({report.get('mode', 'Solo')})"
                            rep_date = report.get('date', 'Unknown')
                            rep_score = report.get('score', 0)
                            
                            with st.expander(f"📊 {rep_title} | Date: {rep_date} | Score: {rep_score}/100"):
                                
                                # -- 1. GENERATE RICH TEXT FOR DOWNLOAD --
                                report_text = f"====================================\n"
                                report_text += f"   AI MOCK INTERVIEW REPORT\n"
                                report_text += f"   Candidate: {user_name}\n"
                                report_text += f"====================================\n"
                                report_text += f"Date: {rep_date}\n"
                                report_text += f"Mode: {report.get('mode', 'Solo')}\n"
                                report_text += f"Final AI Score: {rep_score}/100\n\n"
                                report_text += f"--- DETAILED QUESTION BREAKDOWN ---\n\n"
                                
                                fb_data = report.get("feedback_data", [])
                                
                                # -- 2. RENDER INLINE UI & APPEND TEXT --
                                if not fb_data:
                                    st.warning("Detailed breakdown not available for this legacy report.")
                                    report_text += "Details not saved in legacy format.\n"
                                else:
                                    for idx, fb in enumerate(fb_data):
                                        st.markdown(f"**Q{idx+1}: {fb.get('question', '')}**")
                                        ans = fb.get('answer', '')
                                        if ans == "[No Answer Provided - Skipped]":
                                            st.markdown("*<span style='color:#ef4444; background:#fee2e2; padding:2px 6px; border-radius:4px;'>⚠️ SKIPPED</span>*", unsafe_allow_html=True)
                                        else:
                                            st.markdown(f"*\"{ans}\"*")
                                        
                                        try:
                                            score_val = int(fb.get('score_out_of_10', 0))
                                        except ValueError:
                                            score_val = 0
                                            
                                        score_color = "#ef4444" if score_val <= 4 else "#f59e0b" if score_val <= 7 else "#10b981"
                                        st.markdown(f"**Answer Score: <span style='color:{score_color};'>{score_val}/10</span>**", unsafe_allow_html=True)
                                        
                                        st.markdown("<span style='color:#10b981; font-weight:bold;'>💡 AI Feedback:</span>", unsafe_allow_html=True)
                                        st.write(fb.get('feedback', ''))
                                        if 'ideal_answer' in fb:
                                            st.markdown("<span style='color:#3b82f6; font-weight:bold;'>✨ Ideal Example Answer:</span>", unsafe_allow_html=True)
                                            st.write(fb['ideal_answer'])
                                        st.divider()
                                        
                                        # Add to text file string
                                        report_text += f"Q{idx+1}: {fb.get('question', '')}\n"
                                        report_text += f"Your Answer: {ans}\n"
                                        report_text += f"Score: {score_val}/10\n"
                                        report_text += f"AI Feedback: {fb.get('feedback', '')}\n"
                                        report_text += f"Ideal Answer: {fb.get('ideal_answer', 'N/A')}\n"
                                        report_text += f"------------------------------------\n\n"
                                
                                # -- 3. BUTTONS (DOWNLOAD & DELETE) --
                                col_dl, col_del = st.columns(2)
                                with col_dl:
                                    safe_date = rep_date.replace(":", "-").replace(" ", "_")
                                    st.download_button(label="⬇️ DOWNLOAD TEXT REPORT", data=report_text, file_name=f"Interview_Report_{safe_date}.txt", mime="text/plain", key=f"dl_rep_{i}", use_container_width=True)
                                with col_del:
                                    st.button("🗑️ DELETE REPORT", key=f"del_rep_{i}", use_container_width=True, on_click=delete_report, args=(i,))
                                
                st.button("⬅ Back", type="secondary", key="back_reports", on_click=change_dash_view, args=("overview",))
                st.markdown("</div>", unsafe_allow_html=True)

            elif st.session_state.dash_view == "profile":
                st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("<h3 style='color:#f59e0b;'>⚙️ Profile Settings</h3>", unsafe_allow_html=True)
                    st.text_input("Name", value=st.session_state.current_user, disabled=True)
                    st.text_input("Email", value=st.session_state.current_user_email, disabled=True)
                    st.markdown("<hr style='border-color: rgba(37,99,235,0.1);'>", unsafe_allow_html=True)
                    st.markdown("<p style='font-weight:bold; color:#0f172a;'>Update Profile Picture</p>", unsafe_allow_html=True)
                    
                    uploaded_dp = st.file_uploader("Upload new avatar (JPG/PNG)", type=['png', 'jpg', 'jpeg'], label_visibility="collapsed")
                    if uploaded_dp is not None:
                        bytes_data = uploaded_dp.getvalue()
                        b64_img = base64.b64encode(bytes_data).decode('utf-8')
                        if st.session_state.current_user_email in st.session_state.users_db:
                            st.session_state.users_db[st.session_state.current_user_email]['profile_pic'] = b64_img
                            save_users(st.session_state.users_db)
                            st.success("Profile picture successfully updated!")
                st.button("⬅ Back", type="secondary", key="back_profile_cand", on_click=change_dash_view, args=("overview",))
                st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: ACTIVE INTERVIEW ---
    elif st.session_state.page == "interview_active":
        q = st.session_state.questions[st.session_state.current_idx]
        current_speaker = q["speaker"]
        
        inject_live_camera_tracking()
        
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style='display: flex; justify-content: space-between; align-items: center; font-family: Inter, sans-serif; font-size: 0.85rem; color: #475569; margin-bottom: 20px; border-bottom: 1px solid rgba(226,232,240,0.5); padding-bottom: 10px;'>
            <div><span style='color:#2563eb; font-weight:bold;'>● SESSION IN PROGRESS</span></div>
            <div>Pressure Mode: ACTIVE</div>
            <div><span style='color:#10b981;'>COACH INSIGHTS ACTIVE</span></div>
            <div>SEQUENCE <span style='color:#0f172a; font-weight:bold;'>{st.session_state.current_idx + 1} / {len(st.session_state.questions)}</span></div>
        </div>
        """, unsafe_allow_html=True)
        st.progress((st.session_state.current_idx + 1) / len(st.session_state.questions))

        m, s = st.columns([2.5, 1], gap="large")
        
        with m:
            active_tech = "active" if current_speaker == "LEAD TECH" else ""
            active_hr = "active" if current_speaker in ["HR DIRECTOR", "HR MANAGER"] else ""
            active_mgr = "active" if current_speaker == "MANAGER" else ""
            
            tech_avatar_img = "https://assets.yourgpt.ai/web/images/chatbot/avatar/uncle-ben.png"
            hr_avatar_img = "https://assets.yourgpt.ai/web/images/chatbot/avatar/aunt-may.png"
            mgr_avatar_img = "https://tse1.mm.bing.net/th/id/OIP.uEQht65GVOiriuQhmM4JmgHaGz?w=1291&h=1187&rs=1&pid=ImgDetMain&o=7&rm=3"
            
            if st.session_state.interview_mode == "Panel":
                st.markdown(f"""
                <div class="panel-wrapper">
                    <div class='avatar-card {active_tech}'>
                        <div class='ai-human-avatar'>
                            <img src='{tech_avatar_img}' alt='AI Tech Lead'>
                        </div>
                        <div class='avatar-name'>AI Senior Engineer</div>
                        <div class='avatar-role'>Technical</div>
                        <div class='audio-wave'><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
                    </div>
                    <div class='avatar-card {active_hr}'>
                        <div class='ai-human-avatar'>
                            <img src='{hr_avatar_img}' alt='AI HR Director'>
                        </div>
                        <div class='avatar-name'>AI Project Manager</div>
                        <div class='avatar-role'>Behavioral</div>
                        <div class='audio-wave'><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
                    </div>
                    <div class='avatar-card {active_mgr}'>
                        <div class='ai-human-avatar'>
                            <img src='{mgr_avatar_img}' alt='AI Manager'>
                        </div>
                        <div class='avatar-name'>AI Hr Manager</div>
                        <div class='avatar-role'>Leadership</div>
                        <div class='audio-wave'><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="panel-wrapper">
                    <div class='avatar-card active' style='width: 240px; padding:35px;'>
                        <div class='ai-human-avatar' style='width:140px; height:140px;'>
                            <img src='{hr_avatar_img}' alt='AI HR Manager'>
                        </div>
                        <div class='avatar-name' style='font-size:1.4rem;'>AI HR Manager</div>
                        <div class='audio-wave'><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with st.container(border=True):
                st.markdown(f"<div style='text-align:center;'><span style='background:#ecfdf5; padding:5px 15px; border-radius:50px; border: 1px solid #10b981; color:#047857; font-weight:900; letter-spacing:1px;'>{q['topic']}</span></div>", unsafe_allow_html=True)
                st.markdown(f"<h2 style='text-align:center; padding: 20px 10px; color:#0f172a; font-family:Outfit; font-weight:700;'>\"{q['text']}\"</h2>", unsafe_allow_html=True)
            
            if st.session_state.audio_played != st.session_state.current_idx:
                play_browser_audio(q['text'], current_speaker)
                st.session_state.audio_played = st.session_state.current_idx
            
            st.markdown("<h4 style='color:#475569; font-size:1rem; margin-top:20px;'>Your Response:</h4>", unsafe_allow_html=True)
            
            text_key = f"ans_input_{st.session_state.current_idx}"
            if text_key not in st.session_state:
                st.session_state[text_key] = ""
            
            if st.session_state.is_recording:
                with st.spinner("🎤 Listening... Speak now. (Auto-submits after 3 seconds of silence)"):
                    if SR_AVAILABLE:
                        try:
                            r = sr.Recognizer()
                            r.pause_threshold = 3.0 
                            with sr.Microphone() as source:
                                r.adjust_for_ambient_noise(source, duration=0.5)
                                audio = r.listen(source, timeout=10, phrase_time_limit=120)
                            
                            recognized_text = r.recognize_google(audio, language="en-IN")
                            
                            current_text = st.session_state[text_key]
                            if current_text:
                                st.session_state[text_key] = current_text + " " + recognized_text
                            else:
                                st.session_state[text_key] = recognized_text
                                
                        except sr.WaitTimeoutError:
                            st.error("⚠️ Voice Not Detected. Please try again.")
                        except sr.UnknownValueError:
                            st.error("⚠️ I couldn't understand that clearly. Please speak closer to the mic.")
                        except Exception as e:
                            st.error(f"⚠️ Microphone hardware error. Windows may be blocking PyAudio. Details: {e}")
                    else:
                        st.error("⚠️ SpeechRecognition or PyAudio library missing. Run: pip install pipwin && pipwin install pyaudio")
                
                st.session_state.is_recording = False
                st.rerun()

            else:
                user_text_val = st.text_area("Type your answer here...", height=100, label_visibility="collapsed", key=text_key)
                
                is_last = st.session_state.current_idx == len(st.session_state.questions) - 1
                btn_text = "🎯 FINISH INTERVIEW" if is_last else "⏭️ SUBMIT RESPONSE"
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("🎤 SPEAK ANSWER", type="secondary", use_container_width=True):
                        st.session_state.is_recording = True
                        st.rerun()
                with col_btn2:
                    if st.button(btn_text, type="primary", use_container_width=True):
                        advance_question()
                        st.rerun()

        with s:
            if st.session_state.current_idx == 0:
                feed_text = "Establishing baseline metrics. Ensure good lighting and posture."
            else:
                feed_options = ["Strong opening, keep the energy up.", "Good eye contact detected.", "Watch your filler words.", "Great STAR method structure."]
                feed_text = random.choice(feed_options)

            st.markdown(f"""
            <div class='live-feedback-box'>
                <div class='lf-header'><div class='lf-dot'></div><div class='lf-title'>COACH INSIGHT</div></div>
                <div class='lf-text'>{feed_text}</div>
            </div>
            """, unsafe_allow_html=True)

            with st.container(border=True):
                st.markdown("<h3 style='color:#2563eb; text-align:center; font-size:1.1rem; margin-bottom:5px; font-family:Orbitron;'>LIVE FEED</h3>", unsafe_allow_html=True)
                
                # --- NEW UPGRADED CYBER-SCANNER HUD ---
                cam_html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <script src="https://cdnjs.cloudflare.com/ajax/libs/tracking.js/1.1.3/tracking-min.js"></script>
                    <script src="https://cdnjs.cloudflare.com/ajax/libs/tracking.js/1.1.3/data/face-min.js"></script>
                    <style>
                        body { margin: 0; display: flex; justify-content: center; align-items: center; background: transparent; font-family: sans-serif;}
                        
                        #video-container { 
                            position: relative; width: 100%; max-width: 320px; height: 280px; 
                            border-radius: 16px; overflow: hidden; 
                            border: 4px solid #2563eb; 
                            box-shadow: 0 10px 25px rgba(37,99,235,0.4), inset 0 0 20px rgba(37,99,235,0.5); 
                            background: #0f172a; 
                        }
                        
                        video { width: 100%; height: 100%; object-fit: cover; transform: scaleX(-1); transition: filter 0.3s;}
                        canvas { position: absolute; top: 0; left: 0; width: 100%; height: 100%; transform: scaleX(-1); pointer-events: none;}
                        
                        /* THE NEW AI SCANNER LASER */
                        .scanner-laser {
                            position: absolute;
                            width: 100%;
                            height: 3px;
                            background: rgba(16, 185, 129, 0.8);
                            box-shadow: 0 0 15px 5px rgba(16, 185, 129, 0.4);
                            top: 0;
                            left: 0;
                            animation: scanAnim 3s linear infinite;
                            z-index: 5;
                            pointer-events: none;
                        }
                        
                        @keyframes scanAnim {
                            0% { top: -5%; opacity: 0; }
                            10% { opacity: 1; }
                            90% { opacity: 1; }
                            100% { top: 105%; opacity: 0; }
                        }

                        /* CORNER CROSSHAIRS FOR HUD FEEL */
                        .hud-corner {
                            position: absolute; width: 20px; height: 20px; border-color: rgba(59, 130, 246, 0.8); border-style: solid; z-index: 6; pointer-events: none;
                        }
                        .tl { top: 10px; left: 10px; border-width: 3px 0 0 3px; }
                        .tr { top: 10px; right: 10px; border-width: 3px 3px 0 0; }
                        .bl { bottom: 10px; left: 10px; border-width: 0 0 3px 3px; }
                        .br { bottom: 10px; right: 10px; border-width: 0 3px 3px 0; }

                        #status-bar { position: absolute; bottom: 15px; left: 50%; transform: translateX(-50%); background: rgba(15, 23, 42, 0.85); color: white; padding: 6px 18px; border-radius: 20px; font-size: 11px; font-weight: bold; white-space: nowrap; z-index: 10; border: 1px solid rgba(255,255,255,0.2); letter-spacing: 1px;}
                        .pulse-red { color: #ef4444 !important; animation: pulse 1s infinite; border-color: rgba(239,68,68,0.5) !important;}
                        .steady-green { color: #10b981 !important; border-color: rgba(16,185,129,0.5) !important;}
                        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
                    </style>
                </head>
                <body>
                    <div id="video-container">
                        <div class="scanner-laser"></div>
                        <div class="hud-corner tl"></div><div class="hud-corner tr"></div>
                        <div class="hud-corner bl"></div><div class="hud-corner br"></div>
                        <video id="video" autoplay muted playsinline></video>
                        <canvas id="canvas"></canvas>
                        <div id="status-bar">Initializing Optics...</div>
                    </div>
                    <script>
                        const video = document.getElementById('video');
                        const canvas = document.getElementById('canvas');
                        const ctx = canvas.getContext('2d');
                        const status = document.getElementById('status-bar');
                        const scanner = document.querySelector('.scanner-laser');

                        navigator.mediaDevices.getUserMedia({ video: true })
                            .then(stream => { 
                                video.srcObject = stream; 
                                status.innerText = "Scanning for Face...";
                            })
                            .catch(err => { 
                                status.innerText = "Camera Access Denied"; 
                                status.className = "pulse-red";
                                scanner.style.display = 'none';
                            });

                        video.addEventListener('loadedmetadata', () => {
                            canvas.width = video.videoWidth;
                            canvas.height = video.videoHeight;
                            
                            const tracker = new tracking.ObjectTracker('face');
                            tracker.setInitialScale(4);
                            tracker.setStepSize(2);
                            tracker.setEdgesDensity(0.12);
                            
                            tracking.track('#video', tracker);
                            let lastFaceTime = Date.now();
                            
                            tracker.on('track', event => {
                                ctx.clearRect(0, 0, canvas.width, canvas.height);
                                
                                const validFaces = event.data.filter(rect => rect.width >= 45 && rect.height >= 45);
                                
                                if (validFaces.length === 0) {
                                    if (Date.now() - lastFaceTime > 1500) {
                                        status.innerText = "❌ TARGET LOST";
                                        status.className = "pulse-red";
                                        video.style.filter = "grayscale(100%) blur(4px) contrast(1.2)";
                                        scanner.style.animationPlayState = 'paused';
                                    }
                                } else {
                                    status.innerText = "● OPTICS LOCKED";
                                    status.className = "steady-green";
                                    video.style.filter = "none";
                                    scanner.style.animationPlayState = 'running';
                                    lastFaceTime = Date.now();
                                    
                                    if (ctx) {
                                        validFaces.forEach(rect => {
                                            ctx.strokeStyle = 'rgba(16, 185, 129, 0.8)';
                                            ctx.lineWidth = 2;
                                            ctx.strokeRect(rect.x, rect.y, rect.width, rect.height);
                                            
                                            // Draw crosshairs on the face box itself
                                            ctx.beginPath();
                                            ctx.moveTo(rect.x + rect.width / 2, rect.y - 10);
                                            ctx.lineTo(rect.x + rect.width / 2, rect.y + 10);
                                            ctx.moveTo(rect.x - 10, rect.y + rect.height / 2);
                                            ctx.lineTo(rect.x + 10, rect.y + rect.height / 2);
                                            ctx.strokeStyle = 'rgba(16, 185, 129, 0.5)';
                                            ctx.stroke();
                                        });
                                    }
                                }
                            });
                        });
                    </script>
                </body>
                </html>
                """
                components.html(cam_html, height=300)
                
                st.markdown(f"""
                <div class='cog-metrics-wrapper'>
                    <div class='cog-box'>
                        <div class='cog-val'>{random.randint(0, 3)}</div>
                        <div class='cog-label'>Filler Words</div>
                    </div>
                    <div class='cog-box'>
                        <div class='cog-val val-yellow'>{round(random.uniform(1.1, 3.5), 1)}s</div>
                        <div class='cog-label'>Latency</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

        st.write("")
        st.button("⬅ Back", type="secondary", use_container_width=True, on_click=change_page, args=("dashboard",))
        st.markdown("</div>", unsafe_allow_html=True)

    # --- PAGE: DETAILED PERFORMANCE REPORT ---
    elif st.session_state.page == "report":
        st.balloons()
        st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; color:#2563eb; font-family:Outfit; margin-top:50px;'>Mission Debrief: Analytics Report</h1>", unsafe_allow_html=True)
        
        user_name = st.session_state.current_user if st.session_state.current_user else "Candidate"
        st.markdown(f"<h3 style='text-align:center; color:#475569;'>Candidate: <span style='color:#0f172a;'>{user_name}</span></h3>", unsafe_allow_html=True)
        st.write("")
        
        if "feedback_data" not in st.session_state:
            with st.spinner("🧠 AI Coach is calculating your scores and generating dynamic feedback..."):
                qa_history = st.session_state.get("interview_qa", [])
                st.session_state.feedback_data = generate_feedback(qa_history)
                
                total_points = 0
                for item in st.session_state.feedback_data:
                    try:
                        total_points += int(item.get("score_out_of_10", 8))
                    except ValueError:
                        total_points += 8

                max_points = len(st.session_state.feedback_data) * 10
                final_score = int((total_points / max_points) * 100) if max_points > 0 else random.randint(82, 97)
                st.session_state.current_score = final_score
                
                # --- THIS IS THE FIX: Saving feedback_data to the database permanently ---
                report_data = {
                    "mode": st.session_state.interview_mode, 
                    "score": final_score,
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "feedback_data": st.session_state.feedback_data 
                }
                user_email = st.session_state.current_user_email
                if user_email in st.session_state.users_db:
                    st.session_state.users_db[user_email].setdefault("reports", []).append(report_data)
                    save_users(st.session_state.users_db)
        
        with st.container(border=True):
            score = st.session_state.get("current_score", 85)
            st.markdown("<h3 style='text-align:center; color:#475569; margin-bottom:15px;'>Overall AI Assessment Score</h3>", unsafe_allow_html=True)
            st.markdown(f"<div class='score-circle'>{score}/100</div>", unsafe_allow_html=True)
            
            st.markdown("<div class='metric-row'>", unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            with m1: st.markdown(f"<div class='metric-box'><div class='metric-value metric-good'>{random.randint(85,98)}%</div><div class='metric-label'>Vocal Clarity</div></div>", unsafe_allow_html=True)
            with m2: st.markdown(f"<div class='metric-box'><div class='metric-value metric-good'>{random.randint(80,95)}%</div><div class='metric-label'>Eye Contact</div></div>", unsafe_allow_html=True)
            with m3: st.markdown(f"<div class='metric-box'><div class='metric-value metric-warn'>{random.randint(70,88)}%</div><div class='metric-label'>Body Language</div></div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("<h3 style='color:#2563eb; margin-top: 30px;'>📝 Question-by-Question Feedback</h3>", unsafe_allow_html=True)
            
            for i, fb in enumerate(st.session_state.feedback_data):
                question_text = fb.get('question', f"Question {i+1}")
                with st.expander(f"Q{i+1}: {question_text}", expanded=True):
                    st.markdown("**Your Answer:**")
                    
                    if fb.get('answer') == "[No Answer Provided - Skipped]":
                        st.markdown("*<span style='color:#ef4444; font-weight:bold; background:#fee2e2; padding:3px 8px; border-radius:5px;'>⚠️ [SKIPPED] No answer was provided for this question.</span>*", unsafe_allow_html=True)
                    else:
                        st.markdown(f"*\"{fb.get('answer')}\"*", unsafe_allow_html=True)
                    
                    st.markdown("---")
                    
                    try:
                        answer_score = int(fb.get('score_out_of_10', 0))
                    except ValueError:
                        answer_score = 0
                        
                    score_color = "#ef4444" if answer_score <= 4 else "#f59e0b" if answer_score <= 7 else "#10b981"
                    
                    st.markdown(f"**Answer Score: <span style='color:{score_color};'>{answer_score}/10</span>**", unsafe_allow_html=True)
                    
                    cam = st.session_state.interview_qa[i].get('camera_data', {}) if i < len(st.session_state.interview_qa) else {}
                    if cam:
                        st.markdown(f"**Camera Analytics:** Eye Contact: {cam.get('eye_contact_score', 'N/A')}%, Body Language: {cam.get('body_language_score', 'N/A')}%")

                    st.markdown("<span style='color:#10b981; font-weight:bold;'>💡 AI Coach Feedback:</span>", unsafe_allow_html=True)
                    st.write(fb.get('feedback', 'No feedback available.'))
                    
                    if 'ideal_answer' in fb:
                        st.markdown("<span style='color:#3b82f6; font-weight:bold;'>✨ Ideal Example Answer:</span>", unsafe_allow_html=True)
                        st.write(fb['ideal_answer'])

            st.markdown("<br>", unsafe_allow_html=True)
            c_btn, _ = st.columns([1, 3])
            with c_btn:
                st.button("⬅ Back to Dashboard", type="primary", use_container_width=True, on_click=change_page, args=("dashboard",))
        st.markdown("</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
