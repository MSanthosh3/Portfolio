with open('templates/dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Update Table Headers
old_header = '''<th class="px-5 py-3 text-left">Published On</th>
              <th class="px-5 py-3 text-left">Action</th>'''
new_header = '''<th class="px-5 py-3 text-left">Published On</th>
              <th class="px-5 py-3 text-left">Views</th>
              <th class="px-5 py-3 text-left">Action</th>'''
content = content.replace(old_header, new_header)

# Update Table Row
old_row = '''<td class="px-5 py-3 text-slate-400">
                <a href="/blog/{{ b.slug }}" target="_blank" class="text-xs px-3 py-1 bg-slate-700 hover:bg-slate-600 rounded text-white transition-colors">View</a>
              </td>'''
new_row = '''<td class="px-5 py-3 text-slate-400 font-medium">{{ b.views }}</td>
              <td class="px-5 py-3 text-slate-400 flex gap-2">
                <a href="/blog/{{ b.slug }}" target="_blank" class="text-xs px-3 py-1 bg-indigo-600/20 text-indigo-400 hover:bg-indigo-600/40 rounded transition-colors">View</a>
                <a href="/dashboard/blog/edit/{{ b.id }}" class="text-xs px-3 py-1 bg-amber-500/20 text-amber-400 hover:bg-amber-500/40 rounded transition-colors">Edit</a>
                <form action="/dashboard/blog/delete/{{ b.id }}" method="POST" onsubmit="return confirm('Are you sure you want to delete this post?');" class="inline">
                  <button type="submit" class="text-xs px-3 py-1 bg-red-500/20 text-red-400 hover:bg-red-500/40 rounded transition-colors">Delete</button>
                </form>
              </td>'''
content = content.replace(old_row, new_row)

# Also update colspan for empty state
content = content.replace('<td colspan="4" class="px-5 py-8 text-center text-slate-500">No blogs published yet.</td>', '<td colspan="5" class="px-5 py-8 text-center text-slate-500">No blogs published yet.</td>')

with open('templates/dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated dashboard.html with Actions and Views")
