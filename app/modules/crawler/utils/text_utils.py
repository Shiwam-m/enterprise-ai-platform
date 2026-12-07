def remove_duplicate_lines(text):
    seen = set()
    output = []

    for line in text.split("\n"):
        line = line.strip()

        if not line:
            continue

        if line in seen:
            continue

        seen.add(line)
        output.append(line)

    return "\n".join(output)
