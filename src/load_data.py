import requests
import time


class RedditDataLoader:
    def __init__(self, Client_ID, Secret_Key, username, password, user_agent):
        self.Client_ID = Client_ID
        self.Secret_Key = Secret_Key
        self.username = username
        self.password = password
        self.user_agent = user_agent
        
        self.headers = {'User-Agent': user_agent}
        self.token = None

        self._authenticate()

    def _authenticate(self):
        """Authenticate with Reddit"""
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
            print(f"❌ Authentication failed: {e}")
            raise

    def _fetch_post_comments(self, subreddit, post_id, limit=5):
        """Fetch comments for one post"""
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
            print(f"⚠️ Error fetching comments: {e}")

        return comments

    def fetch_subreddits(self, brand_batch, posts_per_sub=30, comments_per_post=5):
        all_posts = {}
        all_comments = {}

        # Prepare storage
        for brand in brand_batch:
            all_posts[brand['name']] = []
            all_comments[brand['name']] = []

        for brand in brand_batch:
            brand_name = brand['name']

            for sub in brand['subreddits']:
                print(f"\n📊 Fetching from r/{sub}...")

                posts_fetched = 0
                after = None

                while posts_fetched < posts_per_sub:
                    try:
                        res = requests.get(
                            f'https://oauth.reddit.com/r/{sub}/new',
                            headers=self.headers,
                            params={'limit': 25, 'after': after}
                        )

                        if res.status_code != 200:
                            print(f"⚠️ Failed (status {res.status_code})")
                            break

                        data = res.json()['data']
                        posts = data['children']
                        after = data['after']

                        if not posts:
                            print("ℹ️ No more posts")
                            break

                        for post in posts:
                            if posts_fetched >= posts_per_sub:
                                break

                            p = post['data']
                            post_id = p['id']

                            # Save post
                            all_posts[brand_name].append({
                                'brand' : brand_name,
                                'subreddit': sub,
                                'post_id': post_id,
                                'title': p.get('title', ''),
                                'selftext': p.get('selftext', ''),
                                'score': p.get('score', 0),
                                'upvote_ratio': p.get('upvote_ratio', 0.0),
                                'num_comments': p.get('num_comments', 0),
                                'created_utc': p.get('created_utc', 0),
                                'url': p.get('permalink', '')
                            })

                            posts_fetched += 1

                            # Fetch comments
                            comments = self._fetch_post_comments(sub, post_id, comments_per_post)

                            for c in comments:
                                c['brand'] = brand_name

                            all_comments[brand_name].extend(comments)

                            time.sleep(0.5)  # rate limit

                        if not after or posts_fetched >= posts_per_sub:
                            break

                        time.sleep(2)

                    except Exception as e:
                        print(f"❌ Error fetching r/{sub}: {e}")
                        break

                print(f"  ✅ {posts_fetched} posts fetched")

        print("\n🎉 Done fetching")
        return all_posts, all_comments


# ========================================
# USAGE EXAMPLE
# ========================================

if __name__ == "__main__":
    # Your credentials
    CLIENT_ID = 'Tf2Y-NpyJa8bnCi6Yt-tvg'
    SECRET_KEY = 'jxRwhxIfJLKTYETYoBqYhAQ44shmAA'
    USERNAME = 'Brave-Librarian7168'
    PASSWORD = 'Tossacoin753'
    USER_AGENT = 'script:sentiment.analyzer:v1.0 (by u/Brave-Librarian7168)'
    
    # Initialize loader
    loader = RedditDataLoader(
        Client_ID=CLIENT_ID,
        Secret_Key=SECRET_KEY,
        username=USERNAME,
        password=PASSWORD,
        user_agent=USER_AGENT
    )
    
    # Fetch data
    batch =[{'subreddits': ['teslamotors', 'electricvehicles', 'cars', 'technology'], 
             'keywords': ['tesla', 'model 3', 'model y'], 
             'category': 'automotive', 
             'name': 'Tesla'}, 
             {'subreddits': ['apple', 'iphone', 'mac', 'technology'],
               'keywords': ['apple', 'iphone', 'macbook'],
                 'category': 'tech', 
                 'name': 'Apple'}]
    
    posts, comments = loader.fetch_subreddits(
        brand_batch=batch,
        posts_per_sub=20,
        comments_per_post=5
    )
    
    print("\n" + "="*60)
    print("SAMPLE POSTS")
    print("="*60)

    all_posts_flat = [p for brand in posts.values() for p in brand]

    for post in all_posts_flat[:3]:
        print(f"\nr/{post['subreddit']}: {post['title'][:60]}...")
        print(f"Score: {post['score']} | Comments: {post['num_comments']}")

    print("\n" + "="*60)
    print("SAMPLE COMMENTS")
    print("="*60)

    all_comments_flat = [c for brand in comments.values() for c in brand]

    for comment in all_comments_flat[:5]:
        print(f"\n{comment['body'][:100]}...")
        print(f"Score: {comment['score']}")
