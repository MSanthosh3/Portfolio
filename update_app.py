import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace('from rapidfuzz import fuzz', 'from groq import Groq')

start_kb = content.find('KNOWLEDGE_BASE = {')
end_kb = content.find('# ─── Routes', start_kb)

if start_kb != -1 and end_kb != -1:
    new_code = '''SYSTEM_PROMPT = """You are Santhosh M's personal portfolio AI assistant. 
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

    try:
        response = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            model="llama-3.3-70b-versatile",
            max_tokens=150,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Groq API Error: {e}")
        return "I'm having trouble connecting to my AI brain right now. Please try again later or contact Santhosh directly!"


'''
    content = content[:start_kb] + new_code + content[end_kb:]
    
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Updated app.py successfully')
else:
    print('Could not find markers')
