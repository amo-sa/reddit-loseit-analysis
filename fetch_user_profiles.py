"""Reddit User Profile Data Collection via PRAW API
=================================================
Uses the PRAW (Python Reddit API Wrapper) library to query Reddit's API and collect
user profile attributes for a list of usernames extracted from r/loseit submissions.
Collects link karma, comment karma, account age, moderation status, and verification
status. Includes robust error handling for deleted, suspended, or private accounts.

Part of the r/loseit Personality Detection research project.
Indiana University, Bloomington.

Usage:
    Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET as environment variables.
    Update input_file path to point to your username CSV.
    python scrapetest.py

Dependencies:
    praw, pandas, datetime, os
"""

import os
import praw
import pandas as pd
import datetime

client_id = os.environ.get('REDDIT_CLIENT_ID')
client_secret = os.environ.get('REDDIT_CLIENT_SECRET')
user_agent = 'test:myapp'

reddit = praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)

input_file = r"D:\FADS_data\userprofile\loseit_July23_users.csv"
usernames_df = pd.read_csv(input_file)

user_data = {
    "Username": [],
    "Link Karma": [],
    "Comment Karma": [],
    "Total Karma": [],
    "UserBio": [],
    "Cakeday": [],
    "Is Gold": [],
    "Is Mod": [],
    "Has Verified Email": []
}

for _, row in usernames_df.iterrows():
    username = row[0].strip().lstrip('u/')
    user_data["Username"].append(username)
    
    try:
        user = reddit.redditor(username)
        # Force a fetch to trigger errors for suspended/deleted accounts early
        _ = user.id  
    except Exception:
        user_data["Link Karma"].append(None)
        user_data["Comment Karma"].append(None)
        user_data["Total Karma"].append(None)
        user_data["UserBio"].append(None)
        user_data["Cakeday"].append(None)
        user_data["Is Gold"].append(None)
        user_data["Is Mod"].append(None)
        user_data["Has Verified Email"].append(None)
        continue

    try:
        user_data["Link Karma"].append(user.link_karma)
    except Exception:
        user_data["Link Karma"].append(None)

    try:
        user_data["Comment Karma"].append(user.comment_karma)
    except Exception:
        user_data["Comment Karma"].append(None)

    try:
        total_karma = (user.link_karma if user.link_karma is not None else 0) + \
                      (user.comment_karma if user.comment_karma is not None else 0)
        user_data["Total Karma"].append(total_karma)
    except Exception:
        user_data["Total Karma"].append(None)

    try:
        user_data["UserBio"].append(user.subreddit.public_description)
    except Exception:
        user_data["UserBio"].append(None)

    try:
        user_data["Cakeday"].append(datetime.datetime.utcfromtimestamp(user.created_utc).strftime('%Y-%m-%d %H:%M:%S'))
    except Exception:
        user_data["Cakeday"].append(None)

    try:
        user_data["Is Gold"].append(user.is_gold)
    except Exception:
        user_data["Is Gold"].append(None)

    try:
        user_data["Is Mod"].append(user.is_mod)
    except Exception:
        user_data["Is Mod"].append(None)

    try:
        user_data["Has Verified Email"].append(user.has_verified_email)
    except Exception:
        user_data["Has Verified Email"].append(None)

output_df = pd.DataFrame(user_data)
output_file = r'D:\FADS_data\updated\new_user_details_July23.csv' 
output_df.to_csv(output_file, index=False)

print(f"User details saved to {output_file}")