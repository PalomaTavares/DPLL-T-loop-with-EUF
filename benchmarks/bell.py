def bell(n):
    """Return Bell number ``B(n)`` using a row of Bell's triangle."""
    row = [1]
    for _ in range(n):
        next_row = [row[-1]]
        for value in row:
            next_row.append(next_row[-1] + value)
        row = next_row
    return row[0]