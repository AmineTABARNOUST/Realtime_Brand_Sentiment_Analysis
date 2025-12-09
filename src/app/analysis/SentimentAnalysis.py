from transformers import pipeline

class SentimentAnalyzer:
    def __init__(self, model_name="cardiffnlp/twitter-roberta-base-sentiment-latest"):
        print("Loading sentiment model...")
        self.model = pipeline("sentiment-analysis",model=model_name)
        print("Model loaded")
    
    def analyze(self, text):
        if not text or len(str(text).strip()) < 10:
            return {'label': 'neutral', 'confidence': 0.5, 'score': 0}
        
        result = self.model(str(text)[:512])[0]
        
        label_map = {'positive': 1, 'neutral': 0, 'negative': -1}
        
        return {
            'label': result['label'].lower(),
            'confidence': result['score'],
            'score': label_map.get(result['label'].lower(), 0)
        }
    #affect a value to selftext if posts, dont if comments
    def analyze_dataframe(self, df,text_column="clean_text"):
        
        sentiments = df[text_column].apply(self.analyze)
    
        # Add sentiment columns
        df['sentiment_label'] = [s['label'] for s in sentiments]
        df['sentiment_confidence'] = [s['confidence'] for s in sentiments]
        df['sentiment_score'] = [s['score'] for s in sentiments]
        
        return df


