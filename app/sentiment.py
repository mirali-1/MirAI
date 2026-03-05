from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

def detect_mood(message: str):
    score = analyzer.polarity_scores(message)
    compound = score["compound"]

    if compound >= 0.5:
        return "happy"
    elif compound <= -0.5:
        return "sad"
    else:
        return "neutral"