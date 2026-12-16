def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

total = 0
for i in range(1, 1500):
    for j in range(1, 1500):
        total += gcd(i, j)

print(total)
