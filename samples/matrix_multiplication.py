n = 200
a = [[(i + j) % 10 for j in range(n)] for i in range(n)]
b = [[(i * j) % 10 for j in range(n)] for i in range(n)]
c = [[0] * n for _ in range(n)]
for i in range(n):
    for j in range(n):
        s = 0
        for k in range(n):
            s += a[i][k] * b[k][j]
        c[i][j] = s

print(sum(c[i][i] for i in range(n)))
print(sum(sum(row) for row in c))
