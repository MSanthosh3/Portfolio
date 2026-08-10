import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update init_db schema and add ALTER TABLE
create_table_old = '''CREATE TABLE IF NOT EXISTS blogs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )'''
create_table_new = '''CREATE TABLE IF NOT EXISTS blogs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            views INTEGER DEFAULT 0
        )'''
if create_table_old in content:
    content = content.replace(create_table_old, create_table_new)

# Add ALTER TABLE to init_db
alter_table_code = '''
    try:
        conn.execute('ALTER TABLE blogs ADD COLUMN views INTEGER DEFAULT 0')
        conn.commit()
    except sqlite3.OperationalError:
        pass  # Column already exists
'''
if "conn.execute('''\n        CREATE TABLE IF NOT EXISTS blogs" in content:
    # Insert right after the CREATE TABLE blogs execution
    insert_pos = content.find("conn.commit()", content.find("CREATE TABLE IF NOT EXISTS blogs"))
    if insert_pos != -1:
        # We replace the first conn.commit() with our alter table code + commit
        content = content[:insert_pos] + alter_table_code + "    conn.commit()" + content[insert_pos+13:]

# 2. Update view tracking in /blog/<slug>
old_blog_post = '''@app.route('/blog/<slug>')
def blog_post(slug):
    """Display a single blog post."""
    conn = get_db()
    blog = conn.execute('SELECT * FROM blogs WHERE slug = ?', (slug,)).fetchone()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('blog_post.html', blog=blog)'''

new_blog_post = '''@app.route('/blog/<slug>')
def blog_post(slug):
    """Display a single blog post with view tracking."""
    conn = get_db()
    
    # Check if viewed in this session
    session_key = f'viewed_blog_{slug}'
    if not session.get(session_key):
        conn.execute('UPDATE blogs SET views = views + 1 WHERE slug = ?', (slug,))
        conn.commit()
        session[session_key] = True
        
    blog = conn.execute('SELECT * FROM blogs WHERE slug = ?', (slug,)).fetchone()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('blog_post.html', blog=blog)'''

if old_blog_post in content:
    content = content.replace(old_blog_post, new_blog_post)

# 3. Add Edit and Delete Routes
edit_delete_routes = '''
@app.route('/dashboard/blog/delete/<int:id>', methods=['POST'])
def delete_blog(id):
    """Delete a blog post."""
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    conn.execute('DELETE FROM blogs WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/dashboard/blog/edit/<int:id>', methods=['GET', 'POST'])
def edit_blog(id):
    """Edit an existing blog post."""
    if not session.get('authenticated'):
        return redirect(url_for('dashboard_login'))
        
    conn = get_db()
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        if title and content:
            conn.execute('UPDATE blogs SET title = ?, content = ? WHERE id = ?', (title, content, id))
            conn.commit()
            conn.close()
            return redirect(url_for('dashboard'))
            
    blog = conn.execute('SELECT * FROM blogs WHERE id = ?', (id,)).fetchone()
    conn.close()
    
    if not blog:
        return "Blog not found", 404
        
    return render_template('edit_blog.html', blog=blog)

# ─── App Startup'''

content = content.replace('# ─── App Startup', edit_delete_routes)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated app.py with Edit/Delete/Views")
