try:
    from importlib import metadata as _stdlib_metadata
except ImportError:  # pragma: no cover
    _stdlib_metadata = None

try:
    import importlib_metadata as _backport_metadata  # type: ignore
except ImportError:  # pragma: no cover
    _backport_metadata = None

if (
    _stdlib_metadata
    and _backport_metadata
    and not hasattr(_stdlib_metadata, "packages_distributions")
):
    _stdlib_metadata.packages_distributions = (  # type: ignore[attr-defined]
        _backport_metadata.packages_distributions
    )

import streamlit as st
import google.generativeai as genai
import json

# --- Configuration ---

# Set Streamlit page config
st.set_page_config(
    page_title="Duplicate Question Detector",
    page_icon="❓",
    layout="wide"
)

# --- Gemini API Setup ---

# Configure the Gemini API key from Streamlit's secrets
try:
    # This automatically looks for [gemini][api_key] in .streamlit/secrets.toml
    genai.configure(api_key=st.secrets["gemini"]["api_key"])
except (KeyError, TypeError):
    st.error("🚨 Gemini API Key not found!")
    st.error("Please add your API key to a file named `.streamlit/secrets.toml`")
    st.info("The file should look like this:")
    st.code("[gemini]\napi_key = \"YOUR_API_KEY_HERE\"", language="toml")
    st.stop()

# --- Helper Function to Call Gemini ---

def get_gemini_response(q1, q2):
    """
    Calls the Gemini API to determine if two questions are duplicates.

    Uses a structured JSON response for reliable parsing.
    """

    # 1. Define the JSON schema for the model's output
    # This forces the model to give us a boolean and a string
    schema = {
        "type": "OBJECT",
        "properties": {
            "are_duplicates": {"type": "BOOLEAN"},
            "reasoning": {"type": "STRING"}
        },
        "required": ["are_duplicates", "reasoning"]
    }

    # 2. Define the system instruction (persona and task)
    system_prompt = (
        "You are an expert in natural language understanding and semantic analysis. "
        "Your task is to determine if two questions are duplicates, meaning they "
        "are asking for the same information, even if worded differently. "
        "You must respond *only* with a JSON object matching the provided schema."
    )

    # 3. Define the user prompt (the data)
    user_prompt = f"""
    Analyze the following two questions and determine if they are duplicates.
    
    Question 1: {q1}
    Question 2: {q2}
    """

    # 4. Initialize the Generative Model
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash-preview-09-2025",
        system_instruction=system_prompt,
        generation_config={
            "response_mime_type": "application/json",
            "response_schema": schema
        }
    )

    # 5. Make the API call
    try:
        response = model.generate_content(user_prompt)
        # The model's text output *is* the JSON string
        result = json.loads(response.text)
        return result
    except Exception as e:
        st.error(f"An error occurred while calling the Gemini API: {e}")
        return None

# --- Streamlit App UI ---

def main():
    st.title("❓ Duplicate Question Detector")
    st.write(
        "Enter two questions below. The app will use the NLP model to analyze "
        "their semantic meaning and tell you if they're duplicates."
    )

    # Create two columns for the text areas
    col1, col2 = st.columns(2)

    with col1:
        question1 = st.text_area(
            "Question 1",
            height=150,
            placeholder="e.g., How do I reset my password?"
        )

    with col2:
        question2 = st.text_area(
            "Question 2",
            height=150,
            placeholder="e.g., What's the process for changing my login credentials?"
        )

    # Center the button
    st.write("")  # Spacer
    _, col_button, _ = st.columns([1, 1, 1])

    with col_button:
        if st.button("Check for Duplicates", type="primary", use_container_width=True):
            if question1.strip() and question2.strip():
                with st.spinner("🧠 Analyzing questions..."):
                    result = get_gemini_response(question1, question2)

                if result:
                    st.divider()
                    if result.get("are_duplicates"):
                        st.success("✅ **Yes, these questions are duplicates.**")
                    else:
                        st.error("❌ **No, these questions are not duplicates.**")
                    
                    # Display the reasoning from the model
                    st.info(f"**Reasoning:**\n\n{result.get('reasoning', 'No reasoning provided.')}")
            else:
                st.warning("Please enter both questions before checking.")

if __name__ == "__main__":
    main()