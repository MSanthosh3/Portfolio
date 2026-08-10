import os

with open('templates/dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# The blog CMS section HTML
blog_cms_html = """
  <!-- Blog Management -->
  <section class="mb-10">
    <div class="flex items-center justify-between mb-4">
      <h2 class="text-xl font-bold flex items-center gap-2">
        <span class="text-2xl">📝</span> Blog Management
      </h2>
    </div>
    
    <!-- Create Blog Form -->
    <div class="glass rounded-2xl p-6 border border-slate-800 mb-6">
      <h3 class="text-lg font-semibold mb-4 text-indigo-300">Create New Post</h3>
      <form action="/dashboard/blog/create" method="POST" class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-slate-400 mb-1">Post Title</label>
          <input type="text" name="title" required placeholder="e.g. Random Strings"
            class="w-full px-4 py-2 bg-slate-900 border border-slate-700 rounded-lg text-slate-100 placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition-colors">
        </div>
        <div>
          <label class="block text-sm font-medium text-slate-400 mb-1">Content (Basic HTML supported: &lt;b&gt;, &lt;i&gt;, &lt;br&gt;, &lt;p&gt;)</label>
          <textarea name="content" required rows="6" placeholder="Write your blog content here..."
            class="w-full px-4 py-2 bg-slate-900 border border-slate-700 rounded-lg text-slate-100 placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition-colors"></textarea>
        </div>
        <button type="submit" class="px-6 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-white font-medium transition-colors">
          Publish Post 🚀
        </button>
      </form>
    </div>

    <!-- Published Blogs List -->
    <div class="glass rounded-2xl border border-slate-800 overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead class="bg-slate-800/60 text-slate-400 text-xs uppercase tracking-wide">
            <tr>
              <th class="px-5 py-3 text-left">Title</th>
              <th class="px-5 py-3 text-left">URL Slug</th>
              <th class="px-5 py-3 text-left">Published On</th>
              <th class="px-5 py-3 text-left">Action</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800">
            {% for b in blogs %}
            <tr class="hover:bg-slate-800/30 transition-colors">
              <td class="px-5 py-3 font-medium text-slate-200">{{ b.title }}</td>
              <td class="px-5 py-3 text-indigo-300">/blog/{{ b.slug }}</td>
              <td class="px-5 py-3 text-slate-400">{{ b.timestamp[:19].replace('T',' ') }}</td>
              <td class="px-5 py-3 text-slate-400">
                <a href="/blog/{{ b.slug }}" target="_blank" class="text-xs px-3 py-1 bg-slate-700 hover:bg-slate-600 rounded text-white transition-colors">View</a>
              </td>
            </tr>
            {% else %}
            <tr><td colspan="4" class="px-5 py-8 text-center text-slate-500">No blogs published yet.</td></tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>
  </section>

"""

# Insert before Visitors Table
target_str = "<!-- Visitors Table -->"
if target_str in content:
    content = content.replace(target_str, blog_cms_html + target_str)
    with open('templates/dashboard.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Updated dashboard.html")
else:
    print("Target string not found in dashboard.html")
