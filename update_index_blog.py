with open('templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Desktop Nav
desktop_target = '<a href="/dashboard"\n          class="px-4 py-2 bg-indigo-600'
desktop_replacement = '<a href="/blog" target="_blank" class="hover:text-indigo-400 transition-colors">Blog</a>\n        ' + desktop_target
if desktop_target in content:
    content = content.replace(desktop_target, desktop_replacement)
else:
    print("Could not find desktop target")

# Mobile Nav
mobile_target = '<a href="/dashboard" class="block py-2 text-indigo-400 font-medium">Dashboard</a>'
mobile_replacement = '<a href="/blog" target="_blank" class="block py-2 text-slate-300 hover:text-indigo-400 transition-colors">Blog</a>\n        ' + mobile_target
if mobile_target in content:
    content = content.replace(mobile_target, mobile_replacement)
else:
    print("Could not find mobile target")

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated index.html")
