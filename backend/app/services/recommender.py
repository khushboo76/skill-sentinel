"""Rule-based recommendations (PRD section 7)."""
import math
import random
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Recommendation, Skill

RISKY = {"At Risk", "Decaying", "Inactive"}
MAX_PENDING = 10
PER_SKILL = 3
LEVEL = {"Easy": 1, "Medium": 2, "Hard": 3}

# (topic, difficulty, title). Topic names follow LeetCode's tags.
PROBLEMS = [
    ("Array", "Easy", "Contains Duplicate"), ("Array", "Easy", "Best Time to Buy and Sell Stock"),
    ("Array", "Medium", "Product of Array Except Self"), ("Array", "Medium", "Merge Intervals"),
    ("String", "Easy", "Valid Anagram"), ("String", "Easy", "Valid Palindrome"),
    ("String", "Medium", "Longest Substring Without Repeating Characters"), ("String", "Medium", "Longest Palindromic Substring"),
    ("Hash Table", "Easy", "Two Sum"), ("Hash Table", "Easy", "Ransom Note"),
    ("Hash Table", "Medium", "Group Anagrams"), ("Hash Table", "Medium", "Top K Frequent Elements"),
    ("Two Pointers", "Easy", "Move Zeroes"), ("Two Pointers", "Easy", "Reverse String"),
    ("Two Pointers", "Medium", "3Sum"), ("Two Pointers", "Medium", "Container With Most Water"),
    ("Sliding Window", "Easy", "Maximum Average Subarray I"), ("Sliding Window", "Medium", "Longest Repeating Character Replacement"),
    ("Sliding Window", "Medium", "Permutation in String"), ("Sliding Window", "Hard", "Minimum Window Substring"),
    ("Stack", "Easy", "Valid Parentheses"), ("Stack", "Easy", "Baseball Game"),
    ("Stack", "Medium", "Daily Temperatures"), ("Stack", "Hard", "Largest Rectangle in Histogram"),
    ("Binary Search", "Easy", "Binary Search"), ("Binary Search", "Easy", "Search Insert Position"),
    ("Binary Search", "Medium", "Search in Rotated Sorted Array"), ("Binary Search", "Medium", "Koko Eating Bananas"),
    ("Linked List", "Easy", "Reverse Linked List"), ("Linked List", "Easy", "Merge Two Sorted Lists"),
    ("Linked List", "Medium", "Remove Nth Node From End of List"), ("Linked List", "Medium", "Reorder List"),
    ("Tree", "Easy", "Invert Binary Tree"), ("Tree", "Easy", "Maximum Depth of Binary Tree"),
    ("Tree", "Medium", "Binary Tree Level Order Traversal"), ("Tree", "Medium", "Validate Binary Search Tree"),
    ("Graph", "Easy", "Find if Path Exists in Graph"), ("Graph", "Medium", "Number of Islands"),
    ("Graph", "Medium", "Clone Graph"), ("Graph", "Medium", "Course Schedule"),
    ("Dynamic Programming", "Easy", "Climbing Stairs"), ("Dynamic Programming", "Easy", "Min Cost Climbing Stairs"),
    ("Dynamic Programming", "Medium", "House Robber"), ("Dynamic Programming", "Medium", "Coin Change"),
    ("Heap", "Easy", "Last Stone Weight"), ("Heap", "Easy", "Kth Largest Element in a Stream"),
    ("Heap", "Medium", "K Closest Points to Origin"), ("Heap", "Medium", "Task Scheduler"),
    ("Backtracking", "Easy", "Binary Watch"), ("Backtracking", "Medium", "Subsets"),
    ("Backtracking", "Medium", "Permutations"), ("Backtracking", "Medium", "Combination Sum"),
    ("Greedy", "Easy", "Assign Cookies"), ("Greedy", "Easy", "Lemonade Change"),
    ("Greedy", "Medium", "Jump Game"), ("Greedy", "Medium", "Gas Station"),
    ("Math", "Easy", "Palindrome Number"), ("Math", "Easy", "Fizz Buzz"),
    ("Math", "Medium", "Pow(x, n)"), ("Math", "Medium", "Multiply Strings"),
]

ALIASES = {
    "heap (priority queue)": "heap", "binary tree": "tree", "binary search tree": "tree",
    "depth-first search": "graph", "breadth-first search": "graph", "dp": "dynamic programming",
}

PROJECT_IDEAS = {
    "python": [("a command-line habit tracker", "Store habits in a JSON file, add streak counting, and print a weekly summary."),
               ("a tiny REST API", "Build a notes API with FastAPI and SQLite, with tests for each endpoint.")],
    "javascript": [("a markdown note viewer", "Parse markdown in the browser and persist notes to localStorage."),
                   ("a GitHub profile card", "Fetch a user from the public GitHub API and render repos and languages.")],
    "typescript": [("a typed expense tracker", "Model expenses with strict types and render monthly totals."),
                   ("a typed API client", "Wrap a public REST API with generics and runtime response validation.")],
    "java": [("a library management CLI", "Model books and members with classes, interfaces and JUnit tests."),
             ("a URL shortener", "Use Spring Boot with an in-memory store, then swap in a database.")],
    "c++": [("a text-based inventory system", "Practice classes, the STL and file I/O."),
            ("a mini LRU cache", "Implement it with a hash map and a doubly linked list, then benchmark it.")],
    "go": [("a concurrent link checker", "Crawl a page and check its links with goroutines and a worker pool."),
           ("a tiny key-value store over HTTP", "Add persistence to disk and a few tests.")],
    "html": [("a responsive portfolio page", "Semantic HTML only, then style it with plain CSS.")],
    "css": [("a CSS-only dashboard layout", "Use grid and custom properties, with a light and a dark theme.")],
}


def _importance(activity_count: int) -> float:
    return min(1.0, math.log1p(activity_count) / math.log1p(50))


def _topic_key(name: str) -> str:
    key = name.lower().strip()
    return ALIASES.get(key, key)


def _url(title: str) -> str:
    slug = re.sub(r"[^a-z0-9 ]", "", title.lower()).strip().replace(" ", "-")
    return f"https://leetcode.com/problems/{slug}/"


def pick_problems(name: str, score: float, n: int = 4) -> list[tuple]:
    pool = [p for p in PROBLEMS if p[0].lower() == _topic_key(name)]
    if not pool:  # unknown topic: a stable mixed set
        pool = PROBLEMS[:]
        random.Random(name).shuffle(pool)
    target = 1 if score < 0.35 else 2
    return sorted(pool, key=lambda p: abs(LEVEL[p[1]] - target))[:n]


def _learning_plan(name: str) -> str:
    return (f"1. Skim your notes or the official docs for {name} and list what you no longer remember.\n"
            f"2. Do one small exercise in {name} from a blank file, without copying.\n"
            f"3. Write three lines on what was hard and book your next session.")


def _items_for(skill: Skill) -> list[tuple[str, str, str]]:
    name = skill.skill_name
    learning = ("Learning", f"Revise {name} in 3 steps", _learning_plan(name))
    if skill.category == "dsa":
        lines = [f"- {t} ({d}) {_url(t)}" for _, d, t in pick_problems(name, skill.score)]
        return [("DSA", f"Practice {name} problems", "\n".join(lines)), learning][:PER_SKILL]
    if skill.category == "language":
        ideas = PROJECT_IDEAS.get(name.lower()) or [
            (f"a small {name} utility", f"Pick a tool you wish existed and build it end to end in {name}."),
            (f"a {name} version of a past project", f"Rebuild something you finished before, this time in {name}."),
        ]
        projects = [("Project", f"Build {t}", f"{d}") for t, d in ideas[:2]]
        return (projects + [learning])[:PER_SKILL]
    return [learning]


def generate(db: Session, user_id: int, skills: list[Skill]) -> None:
    existing = db.scalars(select(Recommendation).where(Recommendation.user_id == user_id)).all()
    # Accepted and dismissed items are never recreated.
    settled = {(r.skill_target.lower(), r.title) for r in existing if r.status != "pending"}
    for r in existing:
        if r.status == "pending":
            db.delete(r)

    created = 0
    for skill in sorted((s for s in skills if s.risk_category in RISKY), key=lambda s: -s.decay_probability):
        priority = round(skill.decay_probability * (0.5 + 0.5 * _importance(skill.activity_count)), 4)
        for kind, title, content in _items_for(skill):
            if created >= MAX_PENDING:
                return
            if (skill.skill_name.lower(), title) in settled:
                continue
            db.add(Recommendation(user_id=user_id, type=kind, title=title, content=content,
                                  skill_target=skill.skill_name, priority=priority))
            created += 1
