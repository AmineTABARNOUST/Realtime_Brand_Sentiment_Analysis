import re
import math
from typing import Dict, List, Optional, Tuple

import pandas as pd

# tqdm is optional but recommended for progress
try:
    from tqdm.auto import tqdm
except Exception:
    def tqdm(x, **k):  # fallback noop
        return x

# transformers pipeline import handled lazily in SentimentAnalyzer


class RedditDataPreprocessor:
    """
    - Flatten nested brand->list(dict) inputs into two DataFrames (posts, comments)
    - Merge title + selftext into one column, clean the merged text
    - For comments: clean 'body' into 'clean_text'
    - Optionally keep raw_text for debugging (raw_text=True)
    """

    def __init__(self, all_posts: Dict[str, List[dict]], all_comments: Dict[str, List[dict]]):
        # flatten lists
        self.posts_flat = [p for brand in all_posts.values() for p in brand]
        self.comments_flat = [c for brand in all_comments.values() for c in brand]

    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Conservative cleaning:
        - Lowercase
        - Remove URLs
        - Remove excessive whitespace
        - Keep emojis and common punctuation that can be informative to models
        - Remove control characters
        """
        if text is None:
            return ""

        text = str(text)
        # Normalize whitespace and remove control chars
        text = re.sub(r"[\r\n\t]+", " ", text)
        text = text.strip()

        # Lowercase
        text = text.lower()

        # Remove URLs
        text = re.sub(r"http\S+|www\.\S+", "", text)

        # Remove excessive whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def preprocess(self, keep_raw: bool = False, show_info: bool = False
                  ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Returns (Posts_df, Comments_df)
        Posts_df and Comments_df contain at least:
          - post_id / comment_id (if present)
          - subreddit, brand (if present)
          - clean_text (the merged + cleaned text used for modeling)
        If keep_raw=True, raw_text column is kept for debugging.
        """
        # --- Convert to DataFrames (safe even when lists are empty) ---
        Posts = pd.DataFrame(self.posts_flat) if len(self.posts_flat) else pd.DataFrame()
        Comments = pd.DataFrame(self.comments_flat) if len(self.comments_flat) else pd.DataFrame()

        # Optionally print null counts / info
        if show_info:
            print(">>> Posts shape:", Posts.shape)
            print(Posts.isnull().sum())
            print(">>> Comments shape:", Comments.shape)
            print(Comments.isnull().sum())

        # --- POSTS: Merge title + selftext into merged_text ---
        if not Posts.empty:
            # Ensure columns exist
            title_col = "title" if "title" in Posts.columns else None
            selftext_col = "selftext" if "selftext" in Posts.columns else None

            # Build merged text
            if title_col and selftext_col:
                merged = Posts[title_col].fillna("").astype(str) + " " + Posts[selftext_col].fillna("").astype(str)
            elif title_col:
                merged = Posts[title_col].fillna("").astype(str)
            elif selftext_col:
                merged = Posts[selftext_col].fillna("").astype(str)
            else:
                # fallback: try to use a 'body' or 'text' column, or create an empty column
                if "body" in Posts.columns:
                    merged = Posts["body"].fillna("").astype(str)
                elif "text" in Posts.columns:
                    merged = Posts["text"].fillna("").astype(str)
                else:
                    merged = pd.Series([""] * len(Posts), index=Posts.index)

            # store raw_text if requested
            if keep_raw:
                Posts["raw_text"] = merged

            # clean merged text and store only 'clean_text' for modeling
            Posts["clean_text"] = merged.apply(self.clean_text)

            # drop original text columns for compact CSV (but keep identifiers)
            drop_cols = [c for c in ("title", "selftext", "body", "text") if c in Posts.columns]
            Posts = Posts.drop(columns=drop_cols)

        # --- COMMENTS: normalize to clean_text from 'body' or 'text' ---
        if not Comments.empty:
            if "body" in Comments.columns:
                merged_comments = Comments["body"].fillna("").astype(str)
            elif "text" in Comments.columns:
                merged_comments = Comments["text"].fillna("").astype(str)
            else:
                merged_comments = pd.Series([""] * len(Comments), index=Comments.index)

            if keep_raw:
                Comments["raw_text"] = merged_comments

            Comments["clean_text"] = merged_comments.apply(self.clean_text)

            drop_cols = [c for c in ("body", "text") if c in Comments.columns]
            Comments = Comments.drop(columns=drop_cols)

        # Return copies (to avoid accidental external modification)
        return Posts.copy(), Comments.copy()
    


class SentimentAnalyzer:
    """
    Wrapper around HuggingFace pipeline for batch inference.
    - Loads pipeline lazily
    - Uses device (cuda if available and torch installed)
    - Batch inference to speed up processing
    """

    def __init__(self,
                 model_name: str = "cardiffnlp/twitter-roberta-base-sentiment-latest",
                 batch_size: int = 16,
                 max_length: int = 512,
                 device: Optional[int] = None,
                 verbose: bool = True):
        """
        model_name: HF model identifier or local path
        batch_size: number of texts to process per pipeline call
        max_length: tokenizer truncation length (pipeline handles tokenization)
        device: pipeline device (None -> auto: use cuda if torch available)
        """
        self.model_name = model_name
        self.batch_size = max(1, int(batch_size))
        self.max_length = int(max_length)
        self.verbose = verbose

        # Lazy imports
        try:
            from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
            self._pipeline_cls = pipeline
        except Exception as e:
            raise RuntimeError(
                "Failed to import transformers. Install `transformers` and a backend (torch or tensorflow).\n"
                "pip install transformers torch\n") from e

        # Decide device automatically if not provided
        if device is None:
            # try torch.cuda.is_available() if torch installed
            try:
                import torch
                self.device = 0 if torch.cuda.is_available() else -1
            except Exception:
                # no torch; let pipeline decide (-1 CPU)
                self.device = -1
        else:
            self.device = device

        # create pipeline only when first needed (lazy)
        self._pipe = None

    def _ensure_pipeline(self):
        if self._pipe is not None:
            return

        if self.verbose:
            print(f"Loading sentiment pipeline: {self.model_name} (device={self.device}) ...")

        # create pipeline
        try:
            self._pipe = self._pipeline_cls(
                "sentiment-analysis",
                model=self.model_name,
                truncation=True,
                max_length=self.max_length,
                device=self.device
            )
        except Exception as e:
            # helpful error message
            raise RuntimeError(
                "Failed to create transformers pipeline. Make sure you have a supported backend (torch or tf) "
                "and the correct model name. For CPU-only PyTorch, install `torch` (cpu wheels) and try again."
            ) from e

        if self.verbose:
            print("Pipeline loaded.")

    def analyze(self, texts: List[str]) -> List[dict]:
        """
        Accepts a list of strings and returns a list of dicts:
          {'label': <lowercase_label>, 'score': float}
        Handles batching internally.
        """
        if not isinstance(texts, list):
            raise TypeError("analyze() expects a list of strings")

        # quick normalization
        texts = [("" if t is None else str(t)) for t in texts]

        # short-circuit empty input
        if len(texts) == 0:
            return []

        # ensure pipeline ready
        self._ensure_pipeline()

        results = []
        n_batches = math.ceil(len(texts) / self.batch_size)

        for i in range(n_batches):
            start = i * self.batch_size
            end = min((i + 1) * self.batch_size, len(texts))
            batch = texts[start:end]

            # call HuggingFace pipeline once per batch
            try:
                batch_out = self._pipe(batch)
            except Exception as e:
                # fallback: try one-by-one to identify bad input
                if self.verbose:
                    print("Batch inference failed — falling back to single-item inference to locate the issue.")
                batch_out = []
                for t in batch:
                    batch_out.append(self._pipe(t))

            # pipeline returns list of dicts or list of list(dict) depending on return_all_scores
            # normalize to list of dicts
            for item in batch_out:
                # if pipeline returns nested structure, take first element
                if isinstance(item, list):
                    item = item[0]
                label = str(item.get("label", "")).lower()
                score = float(item.get("score", item.get("confidence", 0.0)))
                results.append({"label": label, "score": score})

            if self.verbose:
                processed = end
                print(f"  Processed {processed}/{len(texts)}")

        return results

    def analyze_dataframe(self, df: pd.DataFrame, text_column: str = "clean_text",
                          keep_raw: bool = False, progress: bool = True) -> pd.DataFrame:
        """
        Run sentiment analysis on the specified text column of df.
        Returns a new DataFrame copy with columns:
          - sentiment_label
          - sentiment_score (float 0..1)
          - sentiment_value (-1, 0, +1) mapped from label
        """

        if text_column not in df.columns:
            raise ValueError(f"Text column '{text_column}' not found in DataFrame")

        df_out = df.copy()
        texts = df_out[text_column].fillna("").astype(str).tolist()

        # batch analyze
        if progress:
            iterable = tqdm(range(0, len(texts), self.batch_size))
        else:
            iterable = range(0, len(texts), self.batch_size)

        all_results = []
        for start in iterable:
            batch_texts = texts[start: start + self.batch_size]
            batch_res = self.analyze(batch_texts)
            all_results.extend(batch_res)

        # Map labels to numeric value (customize as needed)
        label_map = {
            "positive": 1,
            "pos": 1,
            "negative": -1,
            "neg": -1,
            "neutral": 0,
            "label_0": 0  # generic fallback (depends on model)
        }

        labels = [r["label"] for r in all_results]
        scores = [r["score"] for r in all_results]
        values = [label_map.get(lbl, 0) for lbl in labels]

        df_out["sentiment_label"] = labels
        df_out["sentiment_score"] = scores
        df_out["sentiment_value"] = values

        if not keep_raw and "raw_text" in df_out.columns:
            # optionally drop raw_text if user doesn't want it
            df_out = df_out.drop(columns=["raw_text"])

        if self.verbose:
            print("✅ Sentiment analysis complete")

        return df_out
        

# ---------------------------
# Example usage (skeleton)
# ---------------------------
if __name__ == "__main__":
    # assume all_posts and all_comments are dicts from your fetching step
    # all_posts = {...}
    # all_comments = {...}

    # Preprocess
    # pre = RedditDataPreprocessor(all_posts, all_comments)
    # posts_df, comments_df = pre.preprocess(keep_raw=False, show_info=True)

    # Model
    # analyzer = SentimentAnalyzer(model_name="cardiffnlp/twitter-roberta-base-sentiment-latest",
    #                              batch_size=32, device=None, verbose=True)
    # posts_df = analyzer.analyze_dataframe(posts_df, text_column="clean_text", keep_raw=False)
    # comments_df = analyzer.analyze_dataframe(comments_df, text_column="clean_text", keep_raw=False)

    # Save
    # posts_df.to_csv("posts_cleaned_sentiment.csv", index=False)
    # comments_df.to_csv("comments_cleaned_sentiment.csv", index=False)

    pass
