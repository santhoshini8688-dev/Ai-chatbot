import json
import os
import string
import numpy as np
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Ensure NLTK resources are downloaded
def setup_nltk():
    resources = ['punkt', 'stopwords', 'wordnet', 'omw-1.4', 'punkt_tab']
    for resource in resources:
        try:
            nltk.download(resource, quiet=True)
        except Exception as e:
            print(f"Error downloading {resource}: {e}")

setup_nltk()

class FAQEngine:
    def __init__(self, faqs_path='faqs.json'):
        self.faqs_path = faqs_path
        self.lemmatizer = WordNetLemmatizer()
        
        # Load stopwords safely, fallback to simple list if download fails
        try:
            self.stop_words = set(stopwords.words('english'))
        except Exception:
            self.stop_words = {'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', "you're", "you've", "you'll", "you'd", 'your', 'yours', 'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', "she's", 'her', 'hers', 'herself', 'it', "it's", 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which', 'who', 'whom', 'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', "don't", 'should', "should've", 'now', 'd', 'll', 'm', 'o', 're', 've', 'y', 'ain', 'aren', "aren't", 'couldn', "couldn't", 'didn', "didn't", 'doesn', "doesn't", 'hadn', "hadn't", 'hasn', "hasn't", 'haven', "haven't", 'isn', "isn't", 'ma', 'mightn', "mightn't", 'mustn', "mustn't", 'needn', "needn't", 'shan', "shan't", 'shouldn', "shouldn't", 'wasn', "wasn't", 'weren', "weren't", 'won', "won't", 'wouldn', "wouldn't"}
        
        self.load_faqs()
        self.train_vectorizer()

    def load_faqs(self):
        if not os.path.exists(self.faqs_path):
            raise FileNotFoundError(f"FAQs file not found at {self.faqs_path}")
        with open(self.faqs_path, 'r', encoding='utf-8') as f:
            self.faqs = json.load(f)

    def preprocess(self, text):
        if not text:
            return ""
        # Lowercase
        text = text.lower()
        # Remove punctuation
        text = text.translate(str.maketrans('', '', string.punctuation))
        # Tokenize
        tokens = word_tokenize(text)
        # Lemmatize and remove stopwords
        cleaned_tokens = [
            self.lemmatizer.lemmatize(token)
            for token in tokens
            if token not in self.stop_words
        ]
        return " ".join(cleaned_tokens)

    def train_vectorizer(self):
        # Prepare corpora by combining question, tags, and category for wider matches
        self.corpus = []
        for faq in self.faqs:
            tags_str = " ".join(faq.get('tags', []))
            combined_text = f"{faq['question']} {tags_str} {faq['category']}"
            self.corpus.append(self.preprocess(combined_text))

        # Fit TF-IDF Vectorizer
        self.vectorizer = TfidfVectorizer()
        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus)

    def get_suggestions(self, count=3):
        # Return standard popular FAQs
        return [
            {"question": faq["question"], "category": faq["category"]}
            for faq in self.faqs[:count]
        ]

    def check_conversational(self, query):
        if not query:
            return None
        
        # Remove punctuation and lowercase
        clean_query = query.lower().strip().translate(str.maketrans('', '', string.punctuation))
        words = clean_query.split()
        
        if not words:
            return None
            
        # Greeting keywords
        greetings = {'hi', 'hello', 'hey', 'greetings', 'yo', 'hola', 'dear', 'morning', 'afternoon', 'evening'}
        if any(w in greetings for w in words) or clean_query in ["good morning", "good afternoon", "good evening"]:
            return {
                "match": True,
                "answer": "Hi there! I am your AuraShop virtual assistant. What can I do for you today?",
                "suggestions": self.get_suggestions(),
                "score": 1.0
            }
            
        # Thanks keywords
        thanks = {'thanks', 'thank', 'thankyou', 'appreciate', 'helpful'}
        if any(w in thanks for w in words):
            return {
                "match": True,
                "answer": "You're very welcome! I'm happy to help. Let me know if there's anything else you need.",
                "suggestions": self.get_suggestions(),
                "score": 1.0
            }
            
        # Goodbye keywords
        goodbyes = {'bye', 'goodbye', 'seeya', 'exit', 'quit'}
        if any(w in goodbyes for w in words):
            return {
                "match": True,
                "answer": "Goodbye! Thank you for visiting AuraShop support. Have a wonderful day ahead!",
                "suggestions": [],
                "score": 1.0
            }
            
        return None

    def match_query(self, user_query, threshold=0.20):
        # 1. Check for basic conversational inputs first (greetings, thanks, goodbyes)
        conv_res = self.check_conversational(user_query)
        if conv_res:
            return conv_res

        preprocessed_query = self.preprocess(user_query)
        if not preprocessed_query.strip():
            # Empty query after preprocessing
            return {
                "match": False,
                "answer": "I'm sorry, I didn't quite catch that. Could you please specify your question, or choose from the common topics below?",
                "suggestions": self.get_suggestions(),
                "score": 0.0
            }

        # Vectorize query
        query_vector = self.vectorizer.transform([preprocessed_query])
        
        # Calculate Cosine Similarities
        similarities = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        
        # Find best match
        best_match_idx = np.argmax(similarities)
        best_score = similarities[best_match_idx]

        if best_score >= threshold:
            best_faq = self.faqs[best_match_idx]
            # Return details
            return {
                "match": True,
                "question": best_faq["question"],
                "answer": best_faq["answer"],
                "category": best_faq["category"],
                "score": float(best_score)
            }
        else:
            # Fallback response
            # Find the top 3 closest questions for suggestions if they are above 0.05
            top_indices = np.argsort(similarities)[::-1][:3]
            suggestions = []
            for idx in top_indices:
                if similarities[idx] > 0.02:
                    suggestions.append({
                        "question": self.faqs[idx]["question"],
                        "category": self.faqs[idx]["category"]
                    })
            
            # Fill with default suggestions if not enough matching suggestions
            if len(suggestions) < 3:
                default_faqs = self.get_suggestions(5)
                existing_qs = {s["question"] for s in suggestions}
                for df in default_faqs:
                    if df["question"] not in existing_qs and len(suggestions) < 3:
                        suggestions.append(df)

            return {
                "match": False,
                "answer": "I couldn't find a direct answer to that question. Here are some related topics you might find helpful:",
                "suggestions": suggestions,
                "score": float(best_score)
            }

if __name__ == '__main__':
    # Simple CLI Test script
    engine = FAQEngine()
    print("FAQ NLP Engine Ready!")
    
    test_queries = [
        "hi",
        "Hello there!",
        "How do I track my order?",
        "where is my package",
        "thanks!",
        "blah blah nonsense query"
    ]
    
    for q in test_queries:
        print(f"\nQuery: '{q}'")
        res = engine.match_query(q)
        print(f"Match: {res.get('match')}")
        if res.get('match'):
            print(f"Answer: {res.get('answer')} (Score: {res.get('score'):.4f})")
        else:
            print(f"Fallback Answer: {res.get('answer')}")
            print(f"Suggestions: {[s['question'] for s in res.get('suggestions', [])]}")
