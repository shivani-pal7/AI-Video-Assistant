
from core.summarizer import (
    generate_title,
    summarize,
    extract_key_points,
    generate_qa
)

transcript = """
Python for loop is used to iterate over a sequence.
The len function returns the number of items in a list.
A list can store multiple values.
Python is a popular programming language.
"""

print("\n--- VIDEO TITLE ---")
print(generate_title(transcript))

print("\n--- VIDEO SUMMARY ---")
print(summarize(transcript))

print("\n--- IMPORTANT POINTS ---")
print(extract_key_points(transcript))

print("\n--- QUESTIONS AND ANSWERS ---")
print(generate_qa(transcript))
