#!/usr/bin/env python3
"""Minimal self-check for vid2skill helpers."""
from vid2skill import choose_interval, detect_platform, pick_title, slugify

assert detect_platform("https://www.youtube.com/watch?v=abc") == "youtube"
assert detect_platform("https://youtu.be/abc") == "youtube"
assert detect_platform("https://youtube.com/shorts/abc") == "youtube"
assert detect_platform("https://www.instagram.com/reel/Cx123/") == "instagram"
assert detect_platform("https://instagr.am/p/Cx123/") == "instagram"
assert detect_platform("https://www.facebook.com/reel/12345") == "facebook"
assert detect_platform("https://fb.watch/xyz/") == "facebook"
assert detect_platform("https://m.facebook.com/watch/?v=123") == "facebook"
assert detect_platform("https://tiktok.com/@u/video/1") is None
assert detect_platform("https://notyoutube.com/watch?v=1") is None

assert pick_title({"title": "Video by alice", "description": "How to build X\n#reels", "uploader": "alice"}, "instagram") == "How to build X"
assert pick_title({"title": "", "uploader": "bob", "id": "99"}, "facebook") == "facebook bob 99"
assert pick_title({"title": "Real Title: Part 1"}, "youtube") == "Real Title: Part 1"

assert choose_interval(None, 45) == 3
assert choose_interval(None, 300) == 10
assert choose_interval(5, 300) == 5
assert slugify("My Video: #1 (2026)!") == "my-video-1-2026"
print("✓ vid2skill self-check passed")
