import streamlit as st
import pdfplumber
import google.generativeai as genai
import json

# --- UI Setup ---
st.title("Medical Data JSON Extractor 📄➡️⚙️")
st.write("Upload a lab report to extract Haemoglobin, Vitamin B12, and Vitamin D into a clean JSON format.")

# --- API & Model Setup ---
try:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
    
    # Auto-detect the best available model to avoid version errors
    valid_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
    target_model = valid_models[0] 
    for m in valid_models:
        if "gemini-1.5-flash" in m or "gemini-2.5-flash" in m:
            target_model = m
            break
            
    model = genai.GenerativeModel(target_model)
    
except KeyError:
    st.error("⚠️ API Key not found. Please add GEMINI_API_KEY to your Streamlit Secrets.")
    st.stop()
except Exception as e:
    st.error(f"API Connection Error: {e}")
    st.stop()

# --- App Logic ---
uploaded_file = st.file_uploader("Upload Medical PDF", type="pdf")

if uploaded_file is not None:
    with st.spinner("Extracting data and converting to JSON..."):
        try:
            # 1. Read the PDF
            text = ""
            with pdfplumber.open(uploaded_file) as pdf:
                for page in pdf.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            
            # 2. Command the AI to return STRICT JSON
            prompt = f"""
            You are a data extraction API. Look at the medical report text below. 
            Extract ONLY the following three values: Haemoglobin, Vitamin B12, and Vitamin D.
            
            You MUST return a valid JSON object. 
            Use exactly these keys: "Haemoglobin", "Vitamin_B12", "Vitamin_D".
            Include the units in the value (e.g., "11.9 g/dL").
            If a value is missing, output "Not Found".
            Do NOT include markdown formatting, backticks, or any conversational text. Just the raw JSON.
            
            Text:
            {text}
            """
            
            # 3. Get the AI Response
            response = model.generate_content(prompt)
            
            # 4. Clean and Parse the JSON
            # We strip away any accidental markdown the AI might include (like ```json)
            clean_text = response.text.strip().removeprefix('```json').removesuffix('```').strip()
            data = json.loads(clean_text)
            
            # 5. Display the Results
            st.subheader("Extracted JSON Output:")
            st.json(data) # Displays a nice interactive JSON viewer on the web page
            
            # 6. Create the Download Button
            json_string = json.dumps(data, indent=4)
            st.download_button(
                label="📥 Download JSON File",
                file_name="extracted_medical_data.json",
                mime="application/json",
                data=json_string,
            )
            
        except json.JSONDecodeError:
            st.error("The AI failed to return properly formatted JSON. Please try again.")
            st.code(response.text) # Show what the AI actually outputted for debugging
        except Exception as e:
            st.error(f"An error occurred: {e}")
