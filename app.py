import os
from flask import Flask, request, jsonify, render_template
from nlp_engine import FAQEngine

app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')

# Initialize NLP Matching Engine
try:
    faq_engine = FAQEngine('faqs.json')
except Exception as e:
    print(f"Error loading FAQ Engine: {e}")
    faq_engine = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    if not faq_engine:
        return jsonify({
            "error": "FAQ engine not initialized."
        }), 500
        
    data = request.get_json() or {}
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return jsonify({
            "answer": "Please enter a message.",
            "match": False,
            "suggestions": faq_engine.get_suggestions()
        })
        
    # Match using NLP engine
    response = faq_engine.match_query(user_message)
    return jsonify(response)

@app.route('/api/faqs', methods=['GET'])
def get_faqs():
    if not faq_engine:
        return jsonify([])
    return jsonify(faq_engine.faqs)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=True)
