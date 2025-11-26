import streamlit as st
import requests
from datetime import datetime

st.set_page_config(page_title="AI Travel Planner", page_icon="plane", layout="wide")

def load_api_keys():
    """Load API keys from Streamlit secrets"""
    try:
        return {
            "groq_key": st.secrets["GROQ_API_KEY"],
            "serp_key": st.secrets["SERP_API_KEY"]
        }
    except Exception as e:
        st.error("API keys not found! Please add them to .streamlit/secrets.toml")
        st.code("""
# Create .streamlit/secrets.toml with:
GROQ_API_KEY = "your-groq-key-here"
SERP_API_KEY = "your-serp-key-here"
        """)
        st.stop()

def call_groq(messages, api_key, model="llama-3.3-70b-versatile"):
    """Call Groq API"""
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.7, "max_tokens": 4096},
            timeout=60
        )
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        st.error(f"API Error: {e}")
        return None

def search_web(query, api_key):
    """Search using SerpAPI"""
    try:
        response = requests.get(
            "https://serpapi.com/search",
            params={"q": query, "api_key": api_key, "engine": "google", "num": 10},
            timeout=10
        )
        results = response.json().get("organic_results", [])
        return [{"title": r.get("title", ""), "snippet": r.get("snippet", "")} for r in results[:5]]
    except:
        return []

def generate_itinerary(destination, days, groq_key, serp_key, model):
    """Research and generate complete itinerary"""
    with st.spinner("Researching..."):
        queries_prompt = f"Generate 3 search queries for planning a {days}-day trip to {destination}. One query per line, no numbering."
        queries = call_groq([{"role": "user", "content": queries_prompt}], groq_key)
        if not queries:
            return None
        
        all_results = []
        for query in queries.split('\n')[:3]:
            if query.strip():
                all_results.extend(search_web(query.strip(), serp_key))
        
        if not all_results:
            st.warning("No search results found")
            return None
    
    with st.spinner("Creating itinerary..."):
        research = "\n".join([f"- {r['title']}: {r['snippet']}" for r in all_results[:10]])
        prompt = f"""Create a detailed {days}-day itinerary for {destination}.

Research:
{research}

Format as:
Day X: [Title]
- Morning: [activities]
- Afternoon: [activities]
- Evening: [activities]

Include specific places, restaurants, tips, and realistic timings."""
        
        return call_groq([{"role": "user", "content": prompt}], groq_key, model)

# Load API keys
api_keys = load_api_keys()
groq_key = api_keys["groq_key"]
serp_key = api_keys["serp_key"]
model = "llama-3.3-70b-versatile"

# UI
st.title("AI Travel Planner")
st.caption("Plan smarter, travel faster. Your personal trip designer powered by AI")

if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None

# Main inputs
col1, col2 = st.columns([2, 1])
with col1:
    destination = st.text_input("Destination", placeholder="e.g., Paris, Tokyo")
with col2:
    days = st.number_input("Days", 1, 30, 7)

start_date = st.date_input("Start Date", datetime.today())

# Generate button
if st.button("Generate Itinerary", type="primary"):
    if not destination:
        st.error("Enter a destination")
    else:
        itinerary = generate_itinerary(destination, days, groq_key, serp_key, model)
        if itinerary:
            st.session_state.itinerary = itinerary
            st.success("Done!")
        else:
            st.error("Failed to generate")

# Display results
if st.session_state.itinerary:
    st.markdown("---")
    st.markdown("## Your Itinerary")
    st.markdown(st.session_state.itinerary)
    
    st.download_button(
        "Download Itinerary",
        st.session_state.itinerary,
        f"{destination.replace(' ', '_')}_itinerary.txt",
        use_container_width=True
    )

st.markdown("---")
st.markdown("<p style='text-align:center;color:#666'>Get API keys: <a href='https://console.groq.com'>Groq</a> | <a href='https://serpapi.com'>SerpAPI</a></p>", unsafe_allow_html=True)