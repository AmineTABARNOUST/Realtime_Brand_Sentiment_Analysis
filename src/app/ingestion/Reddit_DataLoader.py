import requests
import time
import pandas as pd
import json
import os

class RedditDataLoader:
    def __init__(self, Client_ID, Secret_Key, username, password, user_agent):
        self.Client_ID = Client_ID
        self.Secret_Key = Secret_Key
        self.username = username
        self.password = password
        self.user_agent = user_agent
        
        self.headers = {'User-Agent': user_agent}
        self.token = None

        self.checkpoint_file = "reddit_checkpoint.json"   # CHECKPOINT

        self._authenticate()

    #  CHECKPOINT LOGIC
    def save_checkpoint(self, data):
        with open(self.checkpoint_file, "w") as f:
            json.dump(data, f, indent=2)

    def load_checkpoint(self):
        if os.path.exists(self.checkpoint_file):
            with open(self.checkpoint_file, "r") as f:
                return json.load(f)
        return None
    
    #AUTHENTIFICATION
    def _authenticate(self):
        auth = requests.auth.HTTPBasicAuth(self.Client_ID, self.Secret_Key)

        data = {
            'grant_type': 'password',
            'username': self.username,
            'password': self.password
        }

        try:
            res = requests.post(
                'https://www.reddit.com/api/v1/access_token',
                auth=auth,
                data=data,
                headers=self.headers
            )

            res.raise_for_status()

            self.token = res.json()['access_token']
            self.headers['Authorization'] = f'bearer {self.token}'

            print("✅ Authentication successful")

        except Exception as e:
            print(f"Authentication failed: {e}")
            raise

    def _fetch_post_comments(self, subreddit, post_id, limit=5):
        comments = []

        try:
            res = requests.get(
                f'https://oauth.reddit.com/r/{subreddit}/comments/{post_id}',
                headers=self.headers,
                params={'limit': limit}
            )

            if res.status_code == 200:
                comment_data = res.json()[1]['data']['children']

                for comment in comment_data:
                    if comment['kind'] == 't1':
                        c = comment['data']
                        comments.append({
                            'post_id': post_id,
                            'subreddit': subreddit,
                            'comment_id': c.get('id', ''),
                            'body': c.get('body', ''),
                            'score': c.get('score', 0),
                            'created_utc': c.get('created_utc', 0)
                        })

        except Exception as e:
            print(f"Error fetching comments: {e}")

        return comments

    def fetch_subreddits(self, brand_batch, posts_per_sub=30, comments_per_post=5):

        checkpoint = self.load_checkpoint()

        if checkpoint:
            print("Resuming from checkpoint...")
            all_posts = checkpoint["all_posts"]
            all_comments = checkpoint["all_comments"]
            progress = checkpoint["progress"]
        else:
            print("➡️ No checkpoint found, starting fresh")
            all_posts = {brand['name']: [] for brand in brand_batch}
            all_comments = {brand['name']: [] for brand in brand_batch}
            progress = {} 

        for brand in brand_batch:
            brand_name = brand['name']

            for sub in brand['subreddits']:
                print(f"\nFetching from r/{sub}...")

                key = f"{brand_name}_{sub}"
                posts_fetched = progress.get(key, {}).get("posts_fetched", 0)
                after = progress.get(key, {}).get("after", None)

                while posts_fetched < posts_per_sub:
                    try:
                        res = requests.get(
                            f'https://oauth.reddit.com/r/{sub}/new',
                            headers=self.headers,
                            params={'limit': 25, 'after': after}
                        )

                        if res.status_code != 200:
                            print(f"Failed (status {res.status_code})")
                            break

                        data = res.json()['data']
                        posts = data['children']
                        after = data['after']

                        if not posts:
                            print("No more posts")
                            break

                        for post in posts:
                            if posts_fetched >= posts_per_sub:
                                break

                            p = post['data']
                            post_id = p['id']

                            # Save post
                            all_posts[brand_name].append({
                                'brand': brand_name,
                                'subreddit': sub,
                                'post_id': post_id,
                                'title': p.get('title', ''),
                                'selftext': p.get('selftext', ''),
                                'score': p.get('score', 0),
                                'upvote_ratio': p.get('upvote_ratio', 0.0),
                                'num_comments': p.get('num_comments', 0),
                                'created_utc': p.get('created_utc', 0)
                            })

                            posts_fetched += 1

                            comments = self._fetch_post_comments(sub, post_id, comments_per_post)

                            for c in comments:
                                c['brand'] = brand_name

                            all_comments[brand_name].extend(comments)

                            time.sleep(0.5)

                        progress[key] = {
                            "posts_fetched": posts_fetched,
                            "after": after
                        }

                        self.save_checkpoint({
                            "all_posts": all_posts,
                            "all_comments": all_comments,
                            "progress": progress
                        })

                        if not after or posts_fetched >= posts_per_sub:
                            break

                        time.sleep(2)

                    except Exception as e:
                        print(f"Error fetching r/{sub}: {e}")
                        print("Saving checkpoint before exit...")
                        self.save_checkpoint({
                            "all_posts": all_posts,
                            "all_comments": all_comments,
                            "progress": progress
                        })
                        return all_posts, all_comments

                print(f"  ✅ {posts_fetched} posts fetched")

        print("\nDone fetching — removing checkpoint")
        if os.path.exists(self.checkpoint_file):
            os.remove(self.checkpoint_file)

        return all_posts, all_comments
