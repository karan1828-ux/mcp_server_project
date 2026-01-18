import streamlit as st
import requests
import os

st.set_page_config(page_title="MCP SERVER", page_icon="🤖", layout="wide")

# Session state for user name, chat history, uploaded PDF, and chat history toggle
if "user_name" not in st.session_state:
    st.session_state.user_name = ""
if "history" not in st.session_state:
    st.session_state.history = []
if "uploaded_pdf" not in st.session_state:
    st.session_state.uploaded_pdf = None
if "show_history" not in st.session_state:
    st.session_state.show_history = False
if "show_pdf_upload" not in st.session_state:
    st.session_state.show_pdf_upload = False
if "show_weather" not in st.session_state:
    st.session_state.show_weather = False

# Ask for user name on startup
if not st.session_state.user_name:
    st.markdown(
        """
        <div style='display: flex; flex-direction: column; align-items: center; margin-top: 100px;'>
            <div style='font-size: 80px; color: #888;'>&#128100;</div>
            <div style='font-size: 24px; margin-bottom: 20px;'>Enter your name</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    name_col, btn_col = st.columns([3, 1])
    with name_col:
        user_name_input = st.text_input("", "", key="user_name_input", label_visibility="collapsed")
    with btn_col:
        submit = st.button("→", key="submit_name", use_container_width=True)
    if submit and user_name_input.strip():
        st.session_state.user_name = user_name_input.strip()
        st.rerun()
    st.stop()

# Top bar: Greeting at top right
col_greet, col_spacer, col_empty = st.columns([8, 1, 1])
with col_empty:
    st.markdown(f"<div style='text-align:right; font-size:18px;'>Hello, <b>{st.session_state.user_name}</b></div>", unsafe_allow_html=True)

# Centered headline
st.markdown("""
    <h1 style='text-align:center; margin-bottom:0;'>MCP SERVER</h1>
    <hr style='margin-top:0;'>
    """, unsafe_allow_html=True)

# Sidebar for settings and model selection
with st.sidebar:
    st.header("Settings")
    model = st.selectbox("Select Model", ["langchain", "openai"], key="model_select")
    st.markdown(f"**Model:** {model}")
    st.markdown("---")
    tool = None
    if model == "langchain":
        st.write("**LangChain Tools:**")
        tool_cols = st.columns(3)
        with tool_cols[0]:
            if st.button("Calculator", key="tool_calculator", use_container_width=True):
                tool = "calculator"
        with tool_cols[1]:
            if st.button("Get Joke", key="tool_joke", use_container_width=True):
                tool = "get_joke"
        with tool_cols[2]:
            if st.button("Weather", key="tool_weather", use_container_width=True):
                st.session_state.show_weather = not st.session_state.show_weather
        st.markdown("---")
    else:
        st.session_state.uploaded_pdf = None
    st.markdown("---")
    # Toggle for chat history in right panel
    if st.button("Show/Hide Chat History", key="toggle_history"):
        st.session_state.show_history = not st.session_state.show_history

# Main area layout
main_col, right_col = st.columns([3, 1])

with main_col:
    # Model name above prompt
    st.markdown(f"<div style='text-align:center; font-size:20px; margin-bottom:10px;'>Working With <b>{model}</b></div>", unsafe_allow_html=True)
    # Prompt input and icons
    prompt_container = st.container()
    with prompt_container:
        # Prompt input row with icons inside the box
        prompt_row = st.columns([1, 10, 1, 1])
        with prompt_row[0]:
            # PDF upload icon inside prompt box
            if st.button("📄", key="pdf_icon", help="Upload PDF", use_container_width=True):
                st.session_state.show_pdf_upload = not st.session_state.show_pdf_upload
        with prompt_row[1]:
            prompt = st.text_area("", key="prompt_input", height=100, label_visibility="collapsed", placeholder="Ask your personal LLM...",)
        with prompt_row[2]:
            # Voice input icon inside prompt box
            st.button("🎤", key="voice_icon", help="Voice input (coming soon)", use_container_width=True, disabled=True)
        with prompt_row[3]:
            # Send query as posting arrow
            send_query = st.button("➤", key="send_query_btn", use_container_width=True)
        # PDF uploader modal/area
        if st.session_state.show_pdf_upload:
            uploaded_file = st.file_uploader("Upload a PDF for LangChain RAG", type=["pdf"], key="pdf_uploader")
            if uploaded_file is not None:
                temp_path = os.path.join("temp_uploads", uploaded_file.name)
                os.makedirs("temp_uploads", exist_ok=True)
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                st.session_state.uploaded_pdf = temp_path
                st.success(f"Uploaded: {uploaded_file.name}")
                st.session_state.show_pdf_upload = False
        # Weather info box
        if model == "langchain" and st.session_state.show_weather:
            city = st.text_input("Enter city for weather:", key="weather_city")
            if city:
                weather_api_key = "25dda99300c90d0a8879301ae031ac5d"
                weather_info = get_weather(city, weather_api_key)
                st.info(weather_info)
        # Send button logic
        if send_query or tool:
            if tool == "calculator":
                prompt_to_send = "calculate 2+2"  # You can make this dynamic
            elif tool == "get_joke":
                prompt_to_send = "tell me a joke"
            else:
                prompt_to_send = prompt
            if not prompt_to_send.strip():
                st.warning("Please enter a prompt or select a tool.")
            else:
                with st.spinner("Waiting for response..."):
                    try:
                        payload = {"model": model, "prompt": prompt_to_send}
                        if model == "langchain" and st.session_state.uploaded_pdf:
                            payload["pdf_path"] = st.session_state.uploaded_pdf
                        response = requests.post(
                            "http://localhost:8000/query",
                            json=payload,
                            stream=True,
                            timeout=60
                        )
                        if response.status_code == 200:
                            streamed_text = ""
                            response_placeholder = st.empty()
                            for chunk in response.iter_content(chunk_size=16):
                                if chunk:
                                    streamed_text += chunk.decode("utf-8")
                                    response_placeholder.markdown(streamed_text)
                            # Save to history
                            st.session_state.history.append(
                                {"role": "user", "content": prompt_to_send}
                            )
                            st.session_state.history.append(
                                {"role": "assistant", "content": streamed_text}
                            )
                        else:
                            st.error(f"Error: {response.status_code} - {response.text}")
                    except Exception as e:
                        st.error(f"Request failed: {e}")

with right_col:
    if st.session_state.show_history:
        st.markdown("<h3 style='text-align:center;'>Chat History</h3>", unsafe_allow_html=True)
        for entry in st.session_state.history:
            if entry["role"] == "user":
                st.markdown(f"<div style='color:#8ecae6;'><b>You:</b> {entry['content']}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='color:#219ebc;'><b>Assistant:</b> {entry['content']}</div>", unsafe_allow_html=True)

def get_weather(city, api_key):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if resp.status_code == 200:
            desc = data['weather'][0]['description'].capitalize()
            temp = data['main']['temp']
            return f"Weather in {city}: {temp}°C, {desc}"
        else:
            return f"Could not get weather for {city}: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error fetching weather: {e}"
