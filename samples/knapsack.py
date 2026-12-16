x = 2024
weights, values = [], []
for _ in range(300):
    x = (x * 1103515245 + 12345) % 2147483648
    weights.append(x % 90 + 10)
    x = (x * 1103515245 + 12345) % 2147483648
    values.append(x % 500 + 50)

capacity = 10000
best = [0] * (capacity + 1)
for w, v in zip(weights, values):
    for c in range(capacity, w - 1, -1):
        if best[c - w] + v > best[c]:
            best[c] = best[c - w] + v

print(best[capacity])
