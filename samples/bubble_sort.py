x = 12345
data = []
for _ in range(3000):
    x = (x * 1103515245 + 12345) % 2147483648
    data.append(x % 100000)

n = len(data)
for i in range(n):
    for j in range(n - i - 1):
        if data[j] > data[j + 1]:
            data[j], data[j + 1] = data[j + 1], data[j]

print(data[:5])
print(sum(data))
