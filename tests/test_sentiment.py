from botv2.services.sentiment import SocialSentimentAnalyzer
from botv2.services.social_scraper import SocialPost, SocialScraper


def test_sentiment_signal_positive():
    scraper = SocialScraper([])
    analyzer = SocialSentimentAnalyzer(scraper)
    analyzer.bootstrap(
        [
            SocialPost(source="twitter", author="a", content="going up to the moon", timestamp=0.0),
            SocialPost(source="reddit", author="b", content="bull run incoming", timestamp=0.0),
        ]
    )
    assert analyzer.sentiment_signal() > 0
