import os
import json
import datetime
import ollama

MODEL_NAME = "dolphin-llama3"
MAX_CHAR_LIMIT = 15000 

def calculate_total_chars(messages_list):
    """Helper function to calculate the current size of the conversation."""
    return sum(len(str(m['content'])) for m in messages_list)

def run_daily_journal():
    print("=== Daily Journal Initiated (Type 'exit' to close) ===\n")
    
    messages = [
        {
            "role": "system", 
            "content": "You are an empathetic, concise, and insightful journaling companion. Ask 1-2 short, reflective questions at a time to help the user analyze their day. Keep your responses natural and brief."
        },
        {
            "role": "assistant",
            "content": "Hello! How was your day today? What's on your mind?"
        }
    ]
    
    print(f"AI: {messages[1]['content']}")
    limit_exceeded = False
    
    while True:
        current_size = calculate_total_chars(messages)
        if current_size >= MAX_CHAR_LIMIT:
            print("\n⚠️ [SYSTEM]: The conversation has reached the maximum memory limit for today.")
            print("The chat will now close automatically to ensure safe data extraction.")
            print("Please run the script again if you wish to start a new session.\n")
            limit_exceeded = True
            break
            
        user_input = input("You: ")
        if user_input.lower() in ['exit', 'quit', 'done']:
            break
            
        messages.append({"role": "user", "content": user_input})
        
        response = ollama.chat(model=MODEL_NAME, messages=messages)
        ai_reply = response['message']['content']
        
        print(f"\nAI: {ai_reply}\n")
        messages.append({"role": "assistant", "content": ai_reply})

    if limit_exceeded:
        print("=== Forced closure. Initiating background data extraction... ===")
    else:
        print("\n=== Chat concluded. Initiating background data extraction... ===")
    
    extract_metadata(messages)

def extract_metadata(chat_history):
    transcript = "\n".join([f"{m['role']}: {m['content']}" for m in chat_history[1:]])
    
    extraction_prompt = f"""
    Read the following journal transcript.
    Extract the data STRICTLY in JSON format, without any additional text, markdown formatting, or explanations.
    
    CRITICAL RULE: If a specific topic (like philosophy or joy) was NOT discussed in the transcript, return an empty list [] for that field. Do NOT invent data.
    
    The JSON must adhere exactly to this structure:
    {{
        "daily_summary": "A concise 2-sentence summary of the day",
        "mood_score": <number from 1 to 10>,
        "core_topics": ["list", "of", "general", "topics", "discussed"],
        "stress_triggers": ["list", "of", "stress", "factors"],
        "key_achievements": ["list", "of", "wins", "or", "accomplishments"],
        "philosophical_musings": ["list", "of", "deep", "thoughts", "or", "existential", "questions"],
        "sources_of_joy": ["list", "of", "things", "that", "brought", "happiness"],
        "unresolved_questions": ["list", "of", "open", "loops", "or", "things", "to", "figure", "out", "later"]
    }}
    
    Transcript:
    {transcript}
    """
    
    print("Waiting for AI analysis...")
    
    response = ollama.generate(
        model=MODEL_NAME,
        prompt=extraction_prompt,
        format='json'
    )
    
    raw_json_string = response['response']
    
    try:
        structured_data = json.loads(raw_json_string)
        
        final_record = {
            "date": datetime.datetime.now().isoformat(),
            "analysis": structured_data,
            "raw_transcript": chat_history
        }
        
        os.makedirs("data/journals", exist_ok=True)
        today_str = datetime.date.today().isoformat()
        file_path = os.path.join("data/journals", f"{today_str}.json")
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(final_record, f, indent=4, ensure_ascii=False)
            
        print(f"\n✅ Data successfully analyzed and saved to: {file_path}")
        
    except json.JSONDecodeError:
        print("\n❌ Error (JSONDecodeError): The model failed to generate valid JSON.")
        print("Raw model output for debugging:")
        print(raw_json_string)

if __name__ == "__main__":
    run_daily_journal()