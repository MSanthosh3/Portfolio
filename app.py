"""
Portfolio Website Backend — Santhosh M
Flask app with chatbot, visitor tracking, analytics dashboard, and blog CMS.
Backed by Neon PostgreSQL for persistent storage.
"""

import os
import re
import random
from datetime import datetime, timezone, timedelta

import psycopg2
import psycopg2.extras
from flask import (
    Flask, render_template, request, jsonify,
    session, redirect, url_for, send_from_directory
)
from groq import Groq
from dotenv import load_dotenv

# ─── Configuration ──────────────────────────────────────────────
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-fallback-secret-change-in-production')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')
DATABASE_URL = os.getenv('DATABASE_URL')
MAX_MESSAGE_LENGTH = 500

# IST = UTC+5:30
IST = timezone(timedelta(hours=5, minutes=30))

def now_ist():
    """Return current datetime string in IST."""
    return datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S IST')


# ─── Database Layer ─────────────────────────────────────────────

def get_db():
    """Get a PostgreSQL connection with RealDictCursor (column-name access)."""
    conn = psycopg2.connect(DATABASE_URL)
    return conn


def get_cursor(conn):
    """Return a dict-style cursor so rows work like dicts."""
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def init_db():
    """Initialize database tables if they don't exist."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS visitors (
            id SERIAL PRIMARY KEY,
            ip_address TEXT NOT NULL,
            user_agent TEXT,
            timestamp TEXT NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS blogs (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            views INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    cur.close()
    conn.close()


def get_real_ip():
    """Extract real client IP, accounting for Railway's reverse proxy."""
    forwarded = request.headers.get('X-Forwarded-For', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr or '0.0.0.0'


def parse_user_agent(ua_string):
    """Parse browser and OS from user-agent string."""
    if not ua_string:
        return 'Unknown'

    browser = 'Unknown'
    os_name = 'Unknown'

    # Browser detection (order matters)
    if 'Edg/' in ua_string or 'Edge/' in ua_string:
        browser = 'Edge'
    elif 'OPR/' in ua_string or 'Opera/' in ua_string:
        browser = 'Opera'
    elif 'Chrome/' in ua_string:
        browser = 'Chrome'
    elif 'Firefox/' in ua_string:
        browser = 'Firefox'
    elif 'Safari/' in ua_string:
        browser = 'Safari'
    elif 'bot' in ua_string.lower() or 'crawl' in ua_string.lower():
        browser = 'Bot'

    # OS detection
    if 'Windows' in ua_string:
        os_name = 'Windows'
    elif 'iPhone' in ua_string:
        os_name = 'iOS'
    elif 'iPad' in ua_string:
        os_name = 'iPadOS'
    elif 'Android' in ua_string:
        os_name = 'Android'
    elif 'Macintosh' in ua_string or 'Mac OS' in ua_string:
        os_name = 'macOS'
    elif 'Linux' in ua_string:
        os_name = 'Linux'

    return f'{browser} / {os_name}'


# ─── Chatbot Knowledge Base ────────────────────────────────────
# ── CUSTOMIZE: Update these responses with your own details ────

SYSTEM_PROMPT = """You are Santhosh M's personal portfolio AI assistant. 
Your goal is to answer questions about his skills, projects, and experience in a friendly, concise, and professional tone.
Keep responses short (1-3 sentences) and use emojis occasionally.

Here is Santhosh's information:
- Bio: AI/ML Engineer based in Salem, Tamil Nadu, India. Specializes in production-grade Generative AI, RAG pipelines, LLM fine-tuning, and multi-agent architectures.
- Tech Stack: Python, PHP, SQL, Laravel, PyTorch, LangChain, HuggingFace, FastAPI, Docker, Milvus, Neo4j, ChromaDB, GitHub Actions.
- Notable Projects:
  1. CricBot IPL: Fine-tuned TinyLlama on 17 years of IPL data.
  2. Multi-Source Retrieval Agent: LangChain + Tavily + Claude.
  3. Neo4j QA System: Graph-augmented QA pipeline.
  4. ML Suite: Classification, regression, clustering with a GUI.
- Work Experience: Worked at Lezdo Techmed focusing on RAG systems (reduced hallucinations). Also worked with PHP, Laravel, and React, where his standout task was database migration.
- Education: M.Phil (did a project/publication on groundwater potential zones).
- Hobbies: Cricket, Football, Badminton, and PlayStation gaming (FC 26).
- Availability: Always open to exciting AI/ML opportunities, freelancing, and collaborations.
- Contact: bvmsanthosh@gmail.com or via the contact form on the website.

If someone asks something completely unrelated to Santhosh, politely steer the conversation back to his professional background."""

groq_client = None


def get_blog_context():
    """Fetch recent blog titles and short excerpts from the database for chatbot context."""
    try:
        conn = get_db()
        cur = get_cursor(conn)
        cur.execute('SELECT title, slug, content FROM blogs ORDER BY timestamp DESC LIMIT 5')
        rows = cur.fetchall()
        cur.close()
        conn.close()
        if not rows:
            return "\n- Blog (/blog): No posts published yet."
        lines = ["\n- Blog (/blog) — Recent Posts:"]
        for row in rows:
            snippet = ' '.join(str(row['content'] or '').split())[:180]
            lines.append(f"  * \"{row['title']}\" (/blog/{row['slug']}): {snippet}...")
        return "\n".join(lines)
    except Exception:
        return "\n- Blog (/blog): Available on the website."


def get_chatbot_response(user_message):
    """Generate response using Groq API."""
    global groq_client
    if not groq_client:
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            return "Error: GROQ_API_KEY is not configured. Please contact the administrator."
        groq_client = Groq(api_key=api_key)

    if not user_message or not user_message.strip():
        return "Please ask a question!"

    system_content = SYSTEM_PROMPT + get_blog_context()

    try:
        response = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_message}
            ],
            model="qwen/qwen3.8-27b",
            max_tokens=150,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Groq API Error: {e}")
        return "I'm having trouble connecting to my AI brain right now. Please try again later or contact Santhosh directly!"


# ─── Routes ─────────────────────────────────────────────────────

@app.route('/')
def index():
    """Serve portfolio page and log visitor."""
    try:
        conn = get_db()
        cur = get_cursor(conn)
        cur.execute(
            'INSERT INTO visitors (ip_address, user_agent, timestamp) VALUES (%s, %s, %s)',
            (get_real_ip(), request.user_agent.string, now_ist())
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass  # Don't break the page if DB logging fails
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chatbot messages."""
    data = request.get_json(silent=True)
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400

    message = str(data['message']).strip()
    if not message:
        return jsonify({'error': 'Empty message'}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({'error': f'Message too long (max {MAX_MESSAGE_LENGTH} chars)'}), 400

    response = get_chatbot_response(message)
    return jsonify({'response': response})


@app.route('/api/contact', methods=['POST'])
def contact():
    """Handle contact form submissions."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip()
    message = str(data.get('message', '')).strip()

    # Validation
    if not name or not email or not message:
        return jsonify({'error': 'All fields are required'}), 400
    if len(name) > 100:
        return jsonify({'error': 'Name is too long'}), 400
    if len(email) > 200 or '@' not in email:
        return jsonify({'error': 'Invalid email address'}), 400
    if len(message) > 2000:
        return jsonify({'error': 'Message is too long (max 2000 chars)'}), 400

    try:
        conn = get_db()
        cur = get_cursor(conn)
        cur.execute(
            'INSERT INTO messages (name, email, message, timestamp) VALUES (%s, %s, %s, %s)',
            (name, email, message, now_ist())
        )
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Message sent successfully!'})
    except Exception as e:
        return jsonify({'error': 'Failed to save message. Please try again.'}), 500


@app.route('/resume')
def download_resume():
    """Serve the resume PDF as a download."""
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')
    resume_file = 'Santhosh_M_Resume.pdf'
    resume_path = os.path.join(static_dir, resume_file)
    if not os.path.exists(resume_path):
        return jsonify({'error': 'Resume not found. Please place Santhosh_M_Resume.pdf in the static/ folder.'}), 404
    return send_from_directory(static_dir, resume_file, as_attachment=True,
                               download_name='Santhosh_M_Resume.pdf')


@app.route('/dashboard/login', methods=['GET', 'POST'])
def dashboard_login():
    """Dashboard login page."""
    if session.get('authenticated'):
        return redirect(url_for('dashboard'))

    error = None
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == ADMIN_PASSWORD:
            session['authenticated'] = True
            return redirect(url_for('dashboard'))
        else:
            error = 'Incorrect password. Please try again.'

    return render_template('dashboard.html', show_login=True, error=error)


@app.route('/dashboard')
def dashboard():
    """Analytics dashboard — protected by session auth."""
    if not session.get('authenticated'):
        return redirect(url_for('dashboard_login'))

    conn = get_db()
    cur = get_cursor(conn)
    cur.execute('SELECT * FROM visitors ORDER BY timestamp DESC')
    visitors_raw = cur.fetchall()
    cur.execute('SELECT * FROM messages ORDER BY timestamp DESC')
    messages_list = cur.fetchall()
    cur.execute('SELECT * FROM blogs ORDER BY timestamp DESC')
    blogs_list = cur.fetchall()
    cur.close()
    conn.close()

    # Parse user agents for display
    visitors = []
    for v in visitors_raw:
        visitors.append({
            'id': v['id'],
            'ip_address': v['ip_address'],
            'device': parse_user_agent(v['user_agent']),
            'timestamp': v['timestamp']
        })

    return render_template(
        'dashboard.html',
        show_login=False,
        visitors=visitors,
        messages=messages_list,
        visitor_count=len(visitors),
        message_count=len(messages_list),
        blogs=blogs_list
    )


@app.route('/dashboard/logout')
def dashboard_logout():
    """Clear session and redirect."""
    session.pop('authenticated', None)
    return redirect(url_for('index'))




@app.route('/dashboard/blog/create', methods=['POST'])
def create_blog():
    """Create a new blog post."""
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    title = request.form.get('title')
    content = request.form.get('content')
    
    if not title or not content:
        return redirect(url_for('dashboard'))
        
    # Generate simple slug
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    
    conn = get_db()
    cur = get_cursor(conn)
    try:
        cur.execute(
            'INSERT INTO blogs (title, slug, content, timestamp) VALUES (%s, %s, %s, %s)',
            (title, slug, content, now_ist())
        )
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        # Slug already exists, append a random number
        slug = f"{slug}-{random.randint(1000, 9999)}"
        cur.execute(
            'INSERT INTO blogs (title, slug, content, timestamp) VALUES (%s, %s, %s, %s)',
            (title, slug, content, now_ist())
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()
        
    return redirect(url_for('dashboard'))

@app.route('/blog')
def blog_list():
    """Display all blog posts."""
    conn = get_db()
    cur = get_cursor(conn)
    cur.execute('SELECT * FROM blogs ORDER BY timestamp DESC')
    blogs = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('blog_list.html', blogs=blogs)

@app.route('/blog/<slug>')
def blog_post(slug):
    """Display a single blog post with view tracking."""
    conn = get_db()
    cur = get_cursor(conn)

    # Check if viewed in this session
    session_key = f'viewed_blog_{slug}'
    if not session.get(session_key):
        cur.execute('UPDATE blogs SET views = views + 1 WHERE slug = %s', (slug,))
        conn.commit()
        session[session_key] = True

    cur.execute('SELECT * FROM blogs WHERE slug = %s', (slug,))
    blog = cur.fetchone()
    cur.close()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('blog_post.html', blog=blog)


@app.route('/dashboard/blog/delete/<int:id>', methods=['POST'])
def delete_blog(id):
    """Delete a blog post."""
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM blogs WHERE id = %s', (id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/dashboard/blog/edit/<int:id>', methods=['GET', 'POST'])
def edit_blog(id):
    """Edit an existing blog post."""
    if not session.get('authenticated'):
        return redirect(url_for('dashboard_login'))
        
    conn = get_db()
    cur = get_cursor(conn)

    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        if title and content:
            cur.execute('UPDATE blogs SET title = %s, content = %s WHERE id = %s', (title, content, id))
            conn.commit()
            cur.close()
            conn.close()
            return redirect(url_for('dashboard'))

    cur.execute('SELECT * FROM blogs WHERE id = %s', (id,))
    blog = cur.fetchone()
    cur.close()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('edit_blog.html', blog=blog)

# ─── Health Ping (keeps Render free tier warm) ──────────────────

@app.route('/ping')
def ping():
    """Lightweight health check endpoint for uptime monitors."""
    return 'pong', 200

# ─── App Startup ────────────────────────────────────────────────

init_db()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
