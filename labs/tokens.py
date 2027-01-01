VOCAB = {"报": 0, "告": 1, "A": 2, "报告": 3}
PAIR = ("报", "告")


def encode(text, merge=True):
    ids = []
    i = 0
    while i < len(text):
        piece = text[i]
        if merge and tuple(text[i:i + 2]) == PAIR:
            piece = "".join(PAIR)
        if piece not in VOCAB:
            raise ValueError("unknown token")
        ids.append(VOCAB[piece])
        i += len(piece)
    return ids


def budget(ids, window=10, overhead=2, reserve=4):
    for number in (window, overhead, reserve):
        if type(number) is not int or number < 0:
            raise ValueError("invalid budget")
    room = window - overhead - len(ids)
    if room < reserve:
        return room, "short"
    return room, "fit"


if __name__ == "__main__":
    prompt = "报告A报告"
    for flag in (False, True):
        tokens = encode(prompt, flag)
        print(tokens, budget(tokens))
