import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update init_db
table_sql = '''
    conn.execute(\'\'\'
        CREATE TABLE IF NOT EXISTS blogs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    \'\'\')
    conn.commit()'''

content = content.replace('conn.commit()', table_sql, 1) # Only replace the first one in init_db

# 2. Add Routes
routes_code = '''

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
    try:
        conn.execute(
            'INSERT INTO blogs (title, slug, content, timestamp) VALUES (?, ?, ?, ?)',
            (title, slug, content, datetime.utcnow().isoformat())
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # Slug already exists, append a random number
        slug = f"{slug}-{random.randint(1000, 9999)}"
        conn.execute(
            'INSERT INTO blogs (title, slug, content, timestamp) VALUES (?, ?, ?, ?)',
            (title, slug, content, datetime.utcnow().isoformat())
        )
        conn.commit()
    finally:
        conn.close()
        
    return redirect(url_for('dashboard'))

@app.route('/blog')
def blog_list():
    """Display all blog posts."""
    conn = get_db()
    blogs = conn.execute('SELECT * FROM blogs ORDER BY timestamp DESC').fetchall()
    conn.close()
    return render_template('blog_list.html', blogs=blogs)

@app.route('/blog/<slug>')
def blog_post(slug):
    """Display a single blog post."""
    conn = get_db()
    blog = conn.execute('SELECT * FROM blogs WHERE slug = ?', (slug,)).fetchone()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('blog_post.html', blog=blog)

# ─── App Startup
'''

content = content.replace('# ─── App Startup', routes_code)

# 3. Update dashboard() route to fetch blogs
dashboard_start = content.find("messages_list = conn.execute")
if dashboard_start != -1:
    fetch_blogs_code = """messages_list = conn.execute(
        'SELECT * FROM messages ORDER BY timestamp DESC'
    ).fetchall()
    blogs_list = conn.execute(
        'SELECT * FROM blogs ORDER BY timestamp DESC'
    ).fetchall()"""
    content = content.replace("messages_list = conn.execute(\n        'SELECT * FROM messages ORDER BY timestamp DESC'\n    ).fetchall()", fetch_blogs_code)
    
    # Add blogs to render_template
    render_start = content.find("message_count=len(messages_list)")
    content = content.replace("message_count=len(messages_list)", "message_count=len(messages_list),\n        blogs=blogs_list")

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated app.py")
