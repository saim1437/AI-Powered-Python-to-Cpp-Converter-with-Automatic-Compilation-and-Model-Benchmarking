text = "the quick brown fox jumps over the lazy dog " * 500000
vowels = 0
for ch in text:
    if ch in "aeiou":
        vowels += 1

print(len(text))
print(vowels)
print(text[::-1][:20])
