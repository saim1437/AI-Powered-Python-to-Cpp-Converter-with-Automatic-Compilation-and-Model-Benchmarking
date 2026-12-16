total = 0.0
sign = 1.0
for k in range(5000000):
    total += sign / (2 * k + 1)
    sign = -sign

print(f"{4 * total:.6f}")
