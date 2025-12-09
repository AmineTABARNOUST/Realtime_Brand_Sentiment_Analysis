import pandas as pd
import re

class RedditDataPreprocessor:
    def __init__(self, all_posts, all_comments):
        self.posts_flat = [p for brand in all_posts.values() for p in brand]
        self.comments_flat = [c for brand in all_comments.values() for c in brand]

    def preprocess(self):
        # Build DataFrames
        Posts = pd.DataFrame(self.posts_flat)
        Comments = pd.DataFrame(self.comments_flat)

        # Normalize empty text fields
        Posts["title"] = Posts["title"].fillna("").astype(str)
        Posts["selftext"] = Posts["selftext"].fillna("").astype(str)
        Comments["body"] = Comments["body"].fillna("").astype(str)

        # Clean text
        Posts["clean_text"] = (Posts["title"] + " " + Posts["selftext"]).apply(self.clean_text)
        Comments["clean_text"] = Comments["body"].apply(self.clean_text)

        return Posts, Comments

    @staticmethod
    def clean_text(text):
        text = text.lower()
        text = re.sub(r"http\S+", "", text)
        text = re.sub(r"[^a-z\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
